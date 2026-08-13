"""
tests/smoke_test.py — Smoke test for the Weekend Wizard SDK agent.

Runs the SDK agent (which launches server_fun.py over real MCP stdio,
just like Level 2) against 2 representative scenarios and checks the
outputs meet a basic quality bar.

How to run:
    # From the repo root, with Ollama running and a tool-capable model pulled:
    python tests/smoke_test.py
    python tests/smoke_test.py --verbose

Requirements:
    - Ollama running locally (ollama serve) with a tool-calling-capable
      model pulled (e.g. `ollama pull qwen2.5:7b`), OR LLM_BASE_URL /
      LLM_API_KEY pointed at a company gateway.
    - server_fun.py present at the repo root (or MCP_SERVER_PATH set).
    - `pip install mcp openai`

This is a smoke test, not a unit test: it validates the full pipeline
(LLM -> tool call -> MCP server -> real API -> final answer) end-to-end,
not that every line of code is correct in isolation.
"""

import sys
import os
import asyncio
import argparse

REPO_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SDK_AGENT_DIR = os.path.join(REPO_ROOT, "sdk-agent")
sys.path.insert(0, SDK_AGENT_DIR)

from agent import run_single_query  # noqa: E402


# ---------------------------------------------------------------------------
# Test scenarios — mirror real Level 2 example queries from the README
# ---------------------------------------------------------------------------

SCENARIOS = [
    {
        "name": "Scenario 1 — Weather lookup (multi-tool chain: city_to_coords -> get_weather)",
        "input": "What's the weather in London?",
        "must_contain_any": ["temperature", "°c", "wind", "weather"],
        "must_not_contain": ["traceback", "exception"],
    },
    {
        "name": "Scenario 2 — Sitcom recommendation (single-tool: sitcom_recs)",
        "input": "Recommend 3 comedy sitcoms",
        "must_contain_any": ["show", "sitcom", "comedy", "series"],
        "must_not_contain": ["traceback", "exception"],
    },
]


# ---------------------------------------------------------------------------
# Runner
# ---------------------------------------------------------------------------

async def run_scenario(scenario: dict, verbose: bool) -> bool:
    print(f"\n{'='*60}")
    print(f"  {scenario['name']}")
    print(f"{'='*60}")
    print(f"  Input: {scenario['input']}")

    try:
        response = await run_single_query(scenario["input"], verbose=verbose)
    except FileNotFoundError as e:
        print(f"  FAIL — {e}")
        return False
    except Exception as e:
        print(f"  FAIL — unexpected exception: {type(e).__name__}: {e}")
        return False

    if not response or not response.strip():
        print("  FAIL — agent returned an empty response.")
        return False

    response_lower = response.lower()
    passed = True

    must_contain_any = scenario.get("must_contain_any", [])
    if must_contain_any and not any(kw.lower() in response_lower for kw in must_contain_any):
        print(f"  FAIL — expected one of {must_contain_any} in response, none found.")
        passed = False

    for kw in scenario.get("must_not_contain", []):
        if kw.lower() in response_lower:
            print(f"  FAIL — forbidden keyword '{kw}' found in response.")
            passed = False

    if passed:
        print("  PASS ✓")
        preview = response[:300].replace("\n", " ")
        print(f"  Preview: {preview}...")
    else:
        print(f"\n  Full response:\n{response}\n")

    return passed


async def main_async(verbose: bool) -> int:
    print("\n🧙 Weekend Wizard — Smoke Test Suite")
    print(f"Running {len(SCENARIOS)} scenario(s) against the live MCP server...\n")

    results = []
    for scenario in SCENARIOS:
        result = await run_scenario(scenario, verbose)
        results.append(result)

    passed = sum(results)
    total = len(results)

    print(f"\n{'='*60}")
    print(f"Results: {passed}/{total} passed")
    print("=" * 60)

    return 0 if passed == total else 1


def main():
    parser = argparse.ArgumentParser(description="Weekend Wizard smoke tests")
    parser.add_argument("--verbose", action="store_true", help="Show each agent step")
    args = parser.parse_args()

    exit_code = asyncio.run(main_async(args.verbose))
    sys.exit(exit_code)


if __name__ == "__main__":
    main()
