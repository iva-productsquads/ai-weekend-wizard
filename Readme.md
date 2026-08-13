# 🎉 Weekend Wizard

A fun AI agent built with MCP (Model Context Protocol) and Ollama that provides weekend entertainment recommendations, weather info, jokes, and more!

> **This repo now contains two implementations** — the original prototype (below) and a production-oriented SDK rewrite. See [SDK Agent Version](#-sdk-agent-version-new) further down for what changed and how to run it. Full details: [`docs/sdk-migration.md`](docs/sdk-migration.md).

## 📋 Features

- 🌍 **City Geocoding**: Convert city names to coordinates
- ☀️ **Weather Info**: Get current weather for any location
- 📚 **Book Recommendations**: Discover books by topic
- 📺 **Sitcom Suggestions**: Find TV shows to binge-watch
- 🐕 **Random Dog Pictures**: Because who doesn't love dogs?
- 😂 **Jokes**: Get random safe jokes
- 🧠 **Trivia Questions**: Test your knowledge

## 🛠️ Tech Stack

- **MCP Server**: FastMCP for tool management
- **LLM**: Ollama (Mistral 7B or Llama 3.1)
- **APIs Used**:
  - Open-Meteo (Weather & Geocoding) - No key required ✅
  - Open Library (Books) - No key required ✅
  - TVMaze (TV Shows) - No key required ✅
  - JokeAPI - No key required ✅
  - Dog CEO - No key required ✅
  - Open Trivia DB - No key required ✅

## 📦 Installation

### Prerequisites

1. **Python 3.10+**
2. **Ollama** installed ([Download here](https://ollama.com))
3. **Mistral 7B model** pulled in Ollama:
   ```bash
   ollama pull mistral:7b
   ```

### Setup Steps

1. **Clone or create project directory**:
   ```bash
   mkdir weekend-wizard
   cd weekend-wizard
   ```

2. **Create virtual environment**:
   ```bash
   python -m venv .venv
   
   # Windows
   .venv\Scripts\activate
   
   # Mac/Linux
   source .venv/bin/activate
   ```

3. **Install dependencies**:
   ```bash
   pip install mcp ollama requests
   ```

4. **Create the files**:
   - Create `server_fun.py` (MCP server with tools)
   - Create `agent_fun.py` (Agent that uses the tools)

## 📂 Project Structure

```
weekend-wizard/
├── .venv/              # Virtual environment
├── server_fun.py       # MCP server with all tools (shared by both agents)
├── agent_fun.py        # Original Level 2 agent
├── sdk-agent/          # NEW — SDK-pattern agent (see below)
│   ├── agent.py
│   └── config.py
├── tests/
│   └── smoke_test.py   # NEW — smoke tests for the SDK agent
├── docs/
│   └── sdk-migration.md  # NEW — full migration writeup
└── README.md           # This file
```

## 🚀 Usage

### Start the Agent

```bash
python agent_fun.py
```

### Example Queries

```
You: What's the weather in London?
You: Recommend 3 comedy sitcoms
You: Get coordinates for Paris
You: Tell me a joke
You: Give me 5 book recommendations about space
You: Show me a random dog picture
You: Give me a trivia question
```

### Exit the Agent

Type `exit` or `quit` or press `Ctrl+C`

## 🔧 Available Tools

| Tool | Description | Example Query |
|------|-------------|---------------|
| `city_to_coords` | Convert city name to lat/lon | "Get coordinates for Tokyo" |
| `get_weather` | Get current weather for coordinates | "What's the temperature at (51.5, -0.1)?" |
| `book_recs` | Search books by topic | "Recommend science fiction books" |
| `sitcom_recs` | Find TV shows | "Suggest comedy sitcoms" |
| `random_joke` | Get a safe joke | "Tell me a joke" |
| `random_dog` | Get random dog image URL | "Show me a dog picture" |
| `trivia` | Get a trivia question | "Give me a trivia question" |

## 🎯 How It Works

1. **User asks a question** → Agent receives it
2. **LLM decides** → Which tool(s) to use
3. **Tools are called** → Via MCP protocol
4. **Results combined** → Agent responds with answer

### Agent Flow Example

```
User: "What's the weather in Paris?"
  ↓
Agent thinks: "I need coordinates first, then weather"
  ↓
Calls: city_to_coords("Paris") → {lat: 48.85, lon: 2.35}
  ↓
Calls: get_weather(48.85, 2.35) → {temp: 12°C, wind: 15km/h}
  ↓
Agent responds: "The temperature in Paris is 12°C with 15km/h wind"
```

## 🐛 Troubleshooting

### Issue: `Connected tools: []` (No tools loaded)

**Solution**: Make sure `server_fun.py` is in the same directory and contains all tool definitions.

### Issue: JSON parsing errors

**Solution**: Try a better model:
```bash
ollama pull llama3.1:8b
```

Then update `agent_fun.py`:
```python
model="llama3.1:8b"  # Instead of mistral:7b
```

> **Or, skip this entirely** by using the [SDK agent version](#-sdk-agent-version-new) below, which uses native structured tool calling instead of asking the model to output raw JSON — this class of error doesn't occur there.

### Issue: Agent doesn't respond

**Solution**: Check debug output. The agent should show:
```
🤖 LLM Raw Output: ...
✅ Parsed JSON: ...
🔧 Calling tool: ...
```

If not, the LLM might not be following instructions.

### Issue: `ModuleNotFoundError`

**Solution**: Install missing packages:
```bash
pip install mcp ollama requests
```

### Issue: Tool timeout errors

**Solution**: Some APIs might be slow. Increase timeout in `server_fun.py`:
```python
r = requests.get(url, params=params, timeout=30)  # Increased to 30s
```

## 🔄 Customization

### Add More Tools

1. Find a free API (no auth required works best)
2. Add function in `server_fun.py`:
   ```python
   @mcp.tool()
   def my_new_tool(param: str) -> Dict[str, Any]:
       """Tool description"""
       # Your API call here
       return {"result": "data"}
   ```
3. Restart agent - it will auto-discover the new tool!

(Tools added to `server_fun.py` are picked up automatically by **both** `agent_fun.py` and `sdk-agent/agent.py` — no separate registration needed.)

### Change LLM Model

In `agent_fun.py`, replace:
```python
model="mistral:7b"
```

With any Ollama model:
- `llama3.1:8b` (better reasoning)
- `qwen2.5:7b` (good balance)
- `mistral-nemo` (faster)

### Adjust Agent Behavior

Edit the `SYSTEM` prompt in `agent_fun.py` to change how the agent behaves.

## 📊 API Rate Limits

All APIs used are **free and don't require keys**, but have rate limits:

- **Open-Meteo**: 10,000 requests/day
- **TVMaze**: No official limit (be reasonable)
- **Open Library**: No official limit
- **JokeAPI**: No official limit
- **Dog CEO**: No official limit
- **Open Trivia DB**: No official limit

## 🤝 Contributing

Want to add more tools? Here are some ideas:

- 🎬 Movie recommendations (TMDB API - free)
- 🍕 Restaurant suggestions (Yelp API)
- 📰 News headlines (NewsAPI - free tier)
- 🎵 Music recommendations (Last.fm API)
- 🏋️ Workout suggestions (API Ninjas)

## 📝 License

This project is open source. Feel free to use and modify!

## 🙏 Credits

- **MCP**: Model Context Protocol by Anthropic
- **Ollama**: Local LLM runtime
- **APIs**: Thanks to all the free API providers!

## 📞 Support

Having issues? Check:
1. Ollama is running: `ollama list`
2. Model is pulled: `ollama pull mistral:7b`
3. Virtual environment is activated
4. All dependencies installed: `pip list`

---

# 🧙 SDK Agent Version (NEW)

This repo now also includes a production-oriented rewrite of the agent, built around the SDK pattern: a structured toolset, a clear agent loop, and deterministic configuration — instead of a single prompt that tries to do everything.

**It reuses `server_fun.py` exactly as-is.** No tools were reimplemented. The only thing that changed is *how the agent decides to call tools* — the original `agent_fun.py` asks the model to hand-write JSON like `{"action": "...", "args": {...}}` and parses it with `json.loads()`, which is the root cause of the "JSON parsing errors" and "Agent doesn't respond" issues in the Troubleshooting section above. The SDK version uses the model's native structured tool-calling API instead, so that whole class of failure goes away.

Full writeup of what changed, why, tool permissions, context handling, and known limitations: **[`docs/sdk-migration.md`](docs/sdk-migration.md)**

## Quick start — SDK version

### 1. Install

```bash
pip install mcp ollama openai requests
```

### 2. Pull a tool-calling-capable model

```bash
ollama pull qwen2.5:7b
```

> `mistral:7b` has weak native tool-calling support — that's *why* Level 2 needed the manual JSON workaround in the first place. Use `qwen2.5:7b` or `llama3.1:8b` for the SDK version.

### 3. Configure (optional — defaults work with local Ollama)

To point at your company's Qwen API gateway instead of local Ollama:

```bash
export LLM_BASE_URL="https://your-company-llm-gateway.example.com/v1"
export LLM_API_KEY="your-company-api-key"
export LLM_MODEL="qwen-plus"
```

### 4. Run

```bash
# Interactive mode (same UX as agent_fun.py)
python sdk-agent/agent.py

# Single query
python sdk-agent/agent.py --query "What's the weather in London?"

# Verbose — see each tool call
python sdk-agent/agent.py --query "Recommend 3 comedy sitcoms" --verbose
```

### 5. Run smoke tests

```bash
python tests/smoke_test.py
```

Runs 2 real scenarios against the live MCP server: a weather lookup (exercising the `city_to_coords` → `get_weather` chain) and a sitcom recommendation.

## SDK vs Level 2 — repository structure

```
weekend-wizard/
├── README.md                    ← this file
├── agent_fun.py                 ← Level 2 agent (original, untouched)
├── server_fun.py                ← MCP server, shared by BOTH agents
│
├── sdk-agent/                   ← SDK-pattern agent
│   ├── agent.py                 ← MCP client + native tool-calling loop
│   └── config.py                ← model, MCP path, iteration limits
│
├── tests/
│   └── smoke_test.py
│
└── docs/
    └── sdk-migration.md         ← full migration guide
```
