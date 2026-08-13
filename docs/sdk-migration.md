# SDK Migration Guide — Weekend Wizard

## Why this file exists

Level 2 Weekend Wizard is a real working MCP client/server pair: `server_fun.py` exposes 7 tools over MCP (FastMCP), and `agent_fun.py` connects to it over stdio, asks Ollama to reason, and decides what to do next.

The one fragile part is **how `agent_fun.py` gets the model to call tools**. It asks Mistral to output raw JSON inside its own text response — `{"action": "city_to_coords", "args": {"city": "Paris"}}` — then runs `json.loads()` on it. When the model drifts (adds a sentence before the JSON, uses single quotes, forgets a brace), parsing fails. The README's own troubleshooting section documents this: *"JSON parsing errors"*, *"Agent doesn't respond"*. There's even a manual fallback that asks the model to "fix" its own broken JSON, which is itself unreliable.

The SDK version fixes exactly this one problem — and nothing else. It does not reimplement your tools or change your APIs. It is the same MCP architecture, with the tool-calling mechanism swapped from "hope the model writes valid JSON" to the model provider's native structured tool-calling API.

---

## What changed and why

| Area | Level 2 (`agent_fun.py`) | SDK version (`sdk-agent/agent.py`) |
|---|---|---|
| Tool source | `server_fun.py` via MCP stdio | **Same `server_fun.py`, same MCP stdio connection** — unchanged |
| Tool calling mechanism | Model asked to output `{"action":..,"args":..}` as raw text, parsed with `json.loads()`, with a manual "fix the JSON" retry call | Model's native `tools=[...]` / `tool_choice="auto"` API — MCP tool schemas are converted to OpenAI-style schemas automatically, the model returns structured `tool_calls`, no text parsing |
| Reasoning model | `mistral:7b` (weak native tool-calling support, which is *why* Level 2 needed the manual JSON workaround) | Any tool-calling-capable model — `qwen2.5:7b` / `llama3.1:8b` locally via Ollama, or your company's Qwen gateway |
| Agent loop | `for _ in range(4)` with an ad hoc reflection call glued onto the final answer | Explicit `for` loop in `WeekendWizardAgent.run()`, capped via `config.py`, no reflection step (native tool calling doesn't need the same self-correction crutch) |
| Configuration | Hard-coded `model="mistral:7b"` strings inside `agent.py` and `llm_json()` | Centralised `sdk-agent/config.py` — model, base_url, iteration cap, temperature in one place |
| Connecting to a company LLM gateway | Not supported — Ollama only | Supported out of the box — set `LLM_BASE_URL` / `LLM_API_KEY` / `LLM_MODEL` env vars, since both Ollama and a Qwen gateway speak the OpenAI-compatible wire format |
| Tests | None | `tests/smoke_test.py` — 2 scenarios run against the live MCP server |

**What did not change:** `server_fun.py` is untouched, byte-for-byte the same file used by both agents. All 7 tools, all 6 free APIs, all behaviour is identical. This is intentional — the assignment asks for an SDK-pattern *agent*, not a tool reimplementation, and your tool layer was already solid.

---

## Repository layout

```
weekend-wizard/
├── README.md
├── agent_fun.py              ← Level 2 agent (original, untouched)
├── server_fun.py             ← MCP server, shared by BOTH agents
│
├── sdk-agent/                ← NEW — SDK-pattern implementation
│   ├── agent.py              ← MCP client + native tool-calling agent loop
│   └── config.py             ← model, MCP server path, iteration limits
│
├── tests/
│   └── smoke_test.py         ← 2 scenarios run against the live MCP server
│
└── docs/
    └── sdk-migration.md      ← this file
```

Both agents launch `server_fun.py` as a subprocess over stdio — that part of the architecture (and all 7 tools) is identical between versions.

---

## Setup

### 1. Install dependencies

```bash
pip install mcp ollama openai requests
```

`mcp` and `requests` are needed by `server_fun.py` (shared). `ollama` is needed by Level 2's `agent_fun.py`. `openai` is needed by the SDK agent — it's the client library used to call any OpenAI-compatible chat API, which both local Ollama and a company Qwen gateway implement.

### 2. Pull a tool-calling-capable model (for local Ollama use)

```bash
ollama pull qwen2.5:7b
```

`mistral:7b` (Level 2's default) has weak native tool-calling support — that's precisely why Level 2 needed the manual JSON-parsing workaround. `qwen2.5:7b` and `llama3.1:8b` both support native tool calling reliably.

### 3. Configure the SDK agent

Defaults work with local Ollama out of the box (`http://localhost:11434/v1`). To use your company's Qwen gateway instead:

```bash
export LLM_BASE_URL="https://your-company-llm-gateway.example.com/v1"
export LLM_API_KEY="your-company-api-key"
export LLM_MODEL="qwen-plus"
```

---

## How to run

### Level 2 (original)

```bash
ollama pull mistral:7b
python agent_fun.py
```

### SDK version

```bash
ollama serve                    # if not already running
ollama pull qwen2.5:7b          # one-time

# Interactive mode (same UX as Level 2)
python sdk-agent/agent.py

# Single query
python sdk-agent/agent.py --query "What's the weather in Tokyo?"

# Verbose — see each tool call
python sdk-agent/agent.py --query "Recommend 3 comedy sitcoms" --verbose
```

---

## Running the smoke tests

```bash
python tests/smoke_test.py
python tests/smoke_test.py --verbose
```

Runs 2 scenarios against the real MCP server and real free APIs (Open-Meteo, TVMaze):

1. **Weather lookup** — exercises the two-tool chain `city_to_coords` → `get_weather`, the exact sequence Level 2's README calls out as an example agent flow.
2. **Sitcom recommendation** — exercises a single-tool call (`sitcom_recs`).

Each scenario checks the response is non-empty, contains expected keywords, and contains no error/traceback text.

---

## Tool permissions / assumptions

The SDK agent does not add a permission layer beyond what `server_fun.py` already enforces — every tool exposed by the MCP server is available to the model. This matches Level 2's behaviour exactly.

Assumptions carried over from Level 2:
- All 6 underlying APIs (Open-Meteo, Open Library, TVMaze, JokeAPI, Dog CEO, Open Trivia DB) are free, keyless, and have the rate limits documented in the main README.
- `server_fun.py` is launched fresh as a subprocess per agent run (stdio transport) — there is no persistent server process to manage or authenticate against.

---

## How context is managed

| What | Persisted or discarded? |
|---|---|
| System prompt | Sent on every LLM call within a session — set once in `config.py` |
| Conversation `history` list | Held in memory for the duration of the Python process (interactive mode) or a single call (CLI `--query` mode) |
| Tool call results | Appended to `history` as `role: "tool"` messages, so the model can reference earlier tool outputs in the same session |
| MCP session / subprocess | Opened once at startup, kept alive for the session, closed via `AsyncExitStack` on exit |
| Anything between separate process runs | **Discarded.** Closing the agent (interactive `exit`/`quit`, or a `--query` one-shot call) drops the entire conversation. There is no disk persistence. |

This mirrors Level 2's behaviour exactly — `agent_fun.py` also keeps `history` in memory only, with no persistence across runs.

---

## Known limitations

1. **Model dependency for tool calling.** The SDK version requires a model with genuine native tool-calling support. `mistral:7b` (Level 2's model) does not reliably support this — use `qwen2.5:7b`, `llama3.1:8b`, or a Qwen gateway model instead. This is a meaningful behavioural difference to flag: you cannot drop in `mistral:7b` and expect the SDK version to work as well as Level 2 does with its JSON-parsing workaround.

2. **No reflection/self-correction step.** Level 2 has a manual "check your answer" reflection call after producing a final answer. The SDK version omits this — native tool calling is reliable enough that the self-correction crutch isn't needed for the same failure modes, but this means answer *quality* (not just tool-call reliability) hasn't been explicitly cross-checked by a second LLM pass.

3. **No persistent memory across runs.** Same limitation as Level 2 — see "How context is managed" above. If you need cross-session memory, it has to be added at the application layer (e.g. writing `history` to disk).

4. **stdio subprocess startup cost.** Each agent launch spawns a fresh `server_fun.py` subprocess and re-initializes the MCP session. For the smoke test's 2 scenarios, this happens twice (once per scenario) since `run_single_query()` opens and closes its own session per call.

5. **Live API dependency in tests.** The smoke test hits real external APIs (Open-Meteo, TVMaze) with no mocking. A network outage or upstream API downtime will cause test failures unrelated to the agent code itself.

---

## Adding a new tool

Tools live entirely in `server_fun.py` and are shared by both agents — no separate tool registration is needed in `sdk-agent/`.

1. Add a new `@mcp.tool()` function to `server_fun.py`, following the existing pattern (type-hinted args, docstring, `Dict[str, Any]` return).
2. Restart either agent — `session.list_tools()` (Level 2) and `mcp_tools_to_openai_schema()` (SDK version) both auto-discover it.
3. Optionally add a smoke test scenario to `tests/smoke_test.py` if the tool changes visible output you want to guard against regressions.
