"""
agent.py — Weekend Wizard SDK Agent (main entry point)

This is the production-oriented rewrite of agent.py (Level 2).

What stayed the same:
  - It is still an MCP client. It still launches server_fun.py over stdio
    and calls the exact same 7 tools (city_to_coords, get_weather, book_recs,
    sitcom_recs, random_joke, random_dog, trivia). No tools were reimplemented.

What changed and why:
  - Level 2 asked the model to output raw JSON like {"action": "...", "args": {...}}
    inside its own text, then tried json.loads() on it, with a "fix" retry call
    if parsing failed. This is fragile — the README's own troubleshooting section
    documents the resulting failures ("JSON parsing errors", "Agent doesn't respond").
  - The SDK version uses the model's native structured tool-calling API
    (the `tools=[...]` parameter, OpenAI-compatible). MCP tool schemas are
    converted automatically into this format. The model returns a proper
    tool_calls structure — no text parsing, no "ask it to fix its own JSON" retry.
  - The agent loop is an explicit, capped for-loop instead of a manual
    "for _ in range(4)" with a hand-rolled reflection step glued on.

Usage:
    python agent.py                          # interactive mode (same as Level 2)
    python agent.py --query "weather in Paris"
    python agent.py --query "tell me a joke" --verbose
"""

import asyncio
import json
import sys
import os
import argparse
from contextlib import AsyncExitStack
from typing import Any, Dict, List

from mcp import ClientSession, StdioServerParameters
from mcp.client.stdio import stdio_client

try:
    from openai import OpenAI
except ImportError:
    print("ERROR: openai package not installed. Run:  pip install openai")
    sys.exit(1)

sys.path.insert(0, os.path.dirname(__file__))
from config import MODEL_CONFIG, AGENT_CONFIG, MCP_CONFIG, SYSTEM_PROMPT


# ---------------------------------------------------------------------------
# MCP schema -> OpenAI tool schema conversion
# ---------------------------------------------------------------------------

def mcp_tools_to_openai_schema(mcp_tools: List[Any]) -> List[Dict[str, Any]]:
    """
    Convert MCP tool definitions (from session.list_tools()) into the
    OpenAI tool-calling schema format the LLM client expects.

    MCP tools already carry a JSON Schema for their inputs (inputSchema),
    so this is a straightforward field rename — no guessing required.
    """
    openai_tools = []
    for tool in mcp_tools:
        openai_tools.append({
            "type": "function",
            "function": {
                "name": tool.name,
                "description": tool.description or "",
                "parameters": tool.inputSchema or {"type": "object", "properties": {}},
            },
        })
    return openai_tools


# ---------------------------------------------------------------------------
# Agent loop
# ---------------------------------------------------------------------------

class WeekendWizardAgent:
    """
    Wraps an MCP ClientSession (tool execution) and an OpenAI-compatible
    chat client (reasoning + native tool calling) into one agent loop.
    """

    def __init__(self, session: ClientSession, openai_tools: List[Dict[str, Any]], verbose: bool = False):
        self.session = session
        self.openai_tools = openai_tools
        self.verbose = verbose
        self.llm = OpenAI(base_url=MODEL_CONFIG["base_url"], api_key=MODEL_CONFIG["api_key"])

    async def run(self, user_message: str, history: List[Dict[str, Any]]) -> str:
        """
        Run one user turn through the agent loop.

        Pattern:
          1. Send conversation + tool schemas to the LLM.
          2. If the LLM requests tool_calls -> execute each via MCP -> append
             results -> go back to step 1.
          3. If the LLM returns plain content with no tool_calls -> done.
          4. Hard-capped at AGENT_CONFIG["max_iterations"].

        `history` is mutated in place so the caller (interactive REPL) keeps
        a running conversation across turns.
        """
        history.append({"role": "user", "content": user_message})

        for iteration in range(AGENT_CONFIG["max_iterations"]):
            if self.verbose:
                print(f"\n[Agent] Iteration {iteration + 1}/{AGENT_CONFIG['max_iterations']}")

            response = self.llm.chat.completions.create(
                model=MODEL_CONFIG["model"],
                messages=history,
                tools=self.openai_tools,
                tool_choice="auto",
                max_tokens=AGENT_CONFIG["max_tokens"],
                temperature=AGENT_CONFIG["temperature"],
            )

            msg = response.choices[0].message
            finish_reason = response.choices[0].finish_reason

            if self.verbose:
                print(f"[Agent] Finish reason: {finish_reason}")

            # No tool calls -> final answer
            if finish_reason == "stop" or not msg.tool_calls:
                final_text = msg.content or "(No response generated)"
                history.append({"role": "assistant", "content": final_text})
                return final_text

            # Tool calls requested -> append assistant turn, then run each tool
            history.append(msg.model_dump(exclude_unset=True))

            for tool_call in msg.tool_calls:
                tool_name = tool_call.function.name
                raw_args = tool_call.function.arguments

                try:
                    tool_args = json.loads(raw_args) if raw_args else {}
                except json.JSONDecodeError:
                    tool_args = {}

                if self.verbose:
                    print(f"[Tool] Calling: {tool_name}({tool_args})")

                try:
                    result = await self.session.call_tool(tool_name, tool_args)
                    tool_output = result.content[0].text if result.content else "{}"
                except Exception as e:
                    tool_output = json.dumps({"error": f"Tool execution failed: {str(e)}"})

                if self.verbose:
                    preview = tool_output[:200] + ("..." if len(tool_output) > 200 else "")
                    print(f"[Tool] Result: {preview}")

                history.append({
                    "role": "tool",
                    "tool_call_id": tool_call.id,
                    "content": tool_output,
                })

        # Iteration cap reached
        fallback = (
            f"(Reached the {AGENT_CONFIG['max_iterations']}-iteration limit without "
            "a final answer. Try a simpler request or raise max_iterations in config.py.)"
        )
        history.append({"role": "assistant", "content": fallback})
        return fallback


# ---------------------------------------------------------------------------
# Connection + entrypoint
# ---------------------------------------------------------------------------

async def run_single_query(user_message: str, verbose: bool = False) -> str:
    """
    Convenience function for one-shot queries (used by the CLI and by
    the smoke test harness). Opens an MCP session, runs one turn, closes it.
    """
    server_script = MCP_CONFIG["server_script"]

    # Resolve server_fun.py relative to repo root if not found as given
    if not os.path.isfile(server_script):
        repo_root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
        candidate = os.path.join(repo_root, server_script)
        if os.path.isfile(candidate):
            server_script = candidate
        else:
            raise FileNotFoundError(
                f"Could not find MCP server script '{MCP_CONFIG['server_script']}'. "
                "Set MCP_SERVER_PATH env var or place server_fun.py at the repo root."
            )

    exit_stack = AsyncExitStack()
    try:
        stdio = await exit_stack.enter_async_context(
            stdio_client(StdioServerParameters(command=MCP_CONFIG["command"], args=[server_script]))
        )
        r_in, w_out = stdio
        session = await exit_stack.enter_async_context(ClientSession(r_in, w_out))
        await session.initialize()

        mcp_tools = (await session.list_tools()).tools
        openai_tools = mcp_tools_to_openai_schema(mcp_tools)

        if verbose:
            print("Connected tools:", [t["function"]["name"] for t in openai_tools])

        agent = WeekendWizardAgent(session, openai_tools, verbose=verbose)
        history = [{"role": "system", "content": SYSTEM_PROMPT}]
        return await agent.run(user_message, history)
    finally:
        await exit_stack.aclose()


async def interactive_mode():
    """Same UX as Level 2's interactive loop: type a query, get an answer, repeat."""
    server_script = MCP_CONFIG["server_script"]
    if not os.path.isfile(server_script):
        repo_root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
        candidate = os.path.join(repo_root, server_script)
        if os.path.isfile(candidate):
            server_script = candidate

    exit_stack = AsyncExitStack()
    stdio = await exit_stack.enter_async_context(
        stdio_client(StdioServerParameters(command=MCP_CONFIG["command"], args=[server_script]))
    )
    r_in, w_out = stdio
    session = await exit_stack.enter_async_context(ClientSession(r_in, w_out))
    await session.initialize()

    mcp_tools = (await session.list_tools()).tools
    openai_tools = mcp_tools_to_openai_schema(mcp_tools)
    print("Connected tools:", [t["function"]["name"] for t in openai_tools])

    agent = WeekendWizardAgent(session, openai_tools, verbose=False)
    history = [{"role": "system", "content": SYSTEM_PROMPT}]

    print("\n🧙 Weekend Wizard (SDK Agent)")
    print("Type your question. Type 'exit' or 'quit' to stop.\n")

    try:
        while True:
            try:
                user = input("You: ").strip()
            except (EOFError, KeyboardInterrupt):
                print("\nBye!")
                break

            if not user or user.lower() in {"exit", "quit"}:
                break

            answer = await agent.run(user, history)
            print("Agent:", answer)
    finally:
        await exit_stack.aclose()


def main():
    parser = argparse.ArgumentParser(description="Weekend Wizard SDK Agent")
    parser.add_argument("--query", type=str, help="Single query to run, then exit")
    parser.add_argument("--verbose", action="store_true", help="Print each agent step")
    args = parser.parse_args()

    if args.query:
        result = asyncio.run(run_single_query(args.query, verbose=args.verbose))
        print("=" * 60)
        print(result)
        print("=" * 60)
    else:
        asyncio.run(interactive_mode())


if __name__ == "__main__":
    main()
