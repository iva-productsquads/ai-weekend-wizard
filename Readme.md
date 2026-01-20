# 🎉 Weekend Wizard

A fun AI agent built with MCP (Model Context Protocol) and Ollama that provides weekend entertainment recommendations, weather info, jokes, and more!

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
├── server_fun.py       # MCP server with all tools
├── agent_fun.py        # AI agent that calls tools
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

**Happy weekend planning! 🎉**