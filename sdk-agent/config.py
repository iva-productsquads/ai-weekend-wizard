"""
config.py — Centralised configuration for the Weekend Wizard SDK agent.

Change model settings, iteration limits, or the MCP server path here
instead of hunting through agent code.
"""

import os

# ---------------------------------------------------------------------------
# LLM configuration
# ---------------------------------------------------------------------------
# The SDK agent talks to an OpenAI-compatible chat API using native
# structured tool calling (tools=[...] / tool_choice="auto"), instead of
# Level 2's manual "ask the model to output JSON and hope it parses" approach.
#
# This works with either:
#   (a) Ollama's OpenAI-compatible endpoint (http://localhost:11434/v1) — same
#       local models as Level 2 (mistral:7b, llama3.1:8b, qwen2.5:7b, ...), or
#   (b) Your company's Qwen gateway, if you point base_url/api_key at it.
#
# Both are accessed through the same `openai` Python client because both
# implement the OpenAI chat-completions wire format.
# ---------------------------------------------------------------------------

MODEL_CONFIG = {
    # Default: local Ollama. Override to point at your company's Qwen gateway.
    "base_url": os.getenv("LLM_BASE_URL", "http://localhost:11434/v1"),

    # Ollama ignores the api_key field but the OpenAI client requires *something*
    # be passed. For a real company gateway, set LLM_API_KEY.
    "api_key": os.getenv("LLM_API_KEY", "ollama"),

    # Must be a model that supports tool calling.
    # Local Ollama: "qwen2.5:7b" or "llama3.1:8b" support tools well.
    # mistral:7b has weak native tool-calling support — prefer qwen2.5 or llama3.1.
    # Company gateway: "qwen-plus" / "qwen-max" / etc.
    "model": os.getenv("LLM_MODEL", "qwen2.5:7b"),
}

# ---------------------------------------------------------------------------
# Agent loop limits
# ---------------------------------------------------------------------------
AGENT_CONFIG = {
    # Maximum tool-call rounds before the agent gives up and returns
    # whatever it has. Mirrors Level 2's "for _ in range(4)" safety loop,
    # raised slightly since multi-tool requests (e.g. weather: city->coords->weather)
    # need at least 2 rounds.
    "max_iterations": 6,

    "max_tokens": 1024,
    "temperature": 0.3,
}

# ---------------------------------------------------------------------------
# MCP server connection
# ---------------------------------------------------------------------------
# The SDK agent reuses the EXACT SAME MCP server as Level 2 (server_fun.py).
# No tools were reimplemented — same 7 tools, same APIs, same FastMCP server.
MCP_CONFIG = {
    # Path to server_fun.py relative to the repo root.
    "server_script": os.getenv("MCP_SERVER_PATH", "server_fun.py"),
    "command": "python",
}

# ---------------------------------------------------------------------------
# System prompt
# ---------------------------------------------------------------------------
SYSTEM_PROMPT = """You are Weekend Wizard, a cheerful weekend helper.

You have access to tools for weather, books, sitcoms, jokes, dog pictures, and trivia.

Guidelines:
- To get weather for a city, first call city_to_coords to get latitude/longitude,
  then call get_weather with those coordinates. Do this automatically — don't
  ask the user for coordinates.
- Be concise and friendly in your final answers.
- If a tool returns an error, tell the user plainly rather than making up data.
- Only call the tools relevant to what the user asked for.
"""
