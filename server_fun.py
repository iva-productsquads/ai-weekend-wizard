# server_fun.py
from mcp.server.fastmcp import FastMCP
from typing import Optional, Dict, Any, List
import requests, html



mcp = FastMCP("FunTools")

# ---- NEW: City to Coordinates (Open-Meteo Geocoding) ----
@mcp.tool()
def city_to_coords(city: str) -> Dict[str, Any]:
    """
    Convert city name to coordinates using Open-Meteo geocoding API.
    
    Args:
        city: City name (e.g., "London", "New York", "Tokyo")
    
    Returns:
        Dictionary with latitude, longitude, and location details
    """
    url = "https://geocoding-api.open-meteo.com/v1/search"
    params = {
        "name": city,
        "count": 1,  # Get top result
        "language": "en",
        "format": "json"
    }
    
    try:
        r = requests.get(url, params=params, timeout=20)
        r.raise_for_status()
        data = r.json()
        
        results = data.get("results", [])
        if not results:
            return {"error": f"City '{city}' not found"}
        
        location = results[0]
        return {
            "city": location.get("name"),
            "country": location.get("country"),
            "latitude": location.get("latitude"),
            "longitude": location.get("longitude"),
            "timezone": location.get("timezone"),
            "population": location.get("population"),
        }
    
    except Exception as e:
        return {"error": str(e)}

# ---- Weather (Open-Meteo) ----
@mcp.tool()
def get_weather(latitude: float, longitude: float) -> Dict[str, Any]:
    """Current weather at coordinates via Open-Meteo."""
    url = "https://api.open-meteo.com/v1/forecast"
    params = {
        "latitude": latitude,
        "longitude": longitude,
        "current": "temperature_2m,weather_code,wind_speed_10m",
        "timezone": "auto",
    }
    r = requests.get(url, params=params, timeout=20)
    r.raise_for_status()
    return r.json().get("current", {})

# ---- Book recs (Open Library) ----
@mcp.tool()
def book_recs(topic: str, limit: int = 5) -> Dict[str, Any]:
    """Simple book suggestions for a topic via Open Library search."""
    r = requests.get("https://openlibrary.org/search.json",
                     params={"q": topic, "limit": limit}, timeout=20)
    r.raise_for_status()
    docs = r.json().get("docs", [])
    picks: List[Dict[str, Any]] = []
    for d in docs:
        picks.append({
            "title": d.get("title"),
            "author": (d.get("author_name") or ["Unknown"])[0],
            "year": d.get("first_publish_year"),
            "work": d.get("key"),
        })
    return {"topic": topic, "results": picks}

# ---- Jokes (JokeAPI) ----
@mcp.tool()
def random_joke() -> Dict[str, Any]:
    """Return a safe, single-line joke."""
    r = requests.get("https://v2.jokeapi.dev/joke/Any?type=single&safe-mode", timeout=20)
    r.raise_for_status()
    data = r.json()
    return {"joke": data.get("joke", "No joke found")}

# ---- Dog pic (Dog CEO) ----
@mcp.tool()
def random_dog() -> Dict[str, Any]:
    """Return a random dog image URL."""
    r = requests.get("https://dog.ceo/api/breeds/image/random", timeout=20)
    r.raise_for_status()
    return r.json()

# ---- (Optional) Trivia (Open Trivia DB) ----
@mcp.tool()
def trivia() -> Dict[str, Any]:
    """Return one multiple-choice trivia question."""
    r = requests.get("https://opentdb.com/api.php?amount=1&type=multiple", timeout=20)
    r.raise_for_status()
    data = r.json().get("results", [])
    if not data: return {"error": "no trivia"}
    q = data[0]
    q["question"] = html.unescape(q["question"])
    q["correct_answer"] = html.unescape(q["correct_answer"])
    q["incorrect_answers"] = [html.unescape(x) for x in q["incorrect_answers"]]
    return q

# ---- Sitcom recs (TVMaze) ----
@mcp.tool()
def sitcom_recs(query: str = "sitcom", limit: int = 5) -> Dict[str, Any]:
    """
    Search for TV shows/sitcoms using TVMaze API.
    
    Args:
        query: Search term (e.g., "sitcom", "comedy", "office", "friends")
        limit: Number of recommendations (1-10)
    """
    try:
        r = requests.get(f"https://api.tvmaze.com/search/shows",
                        params={"q": query},
                        timeout=20)
        r.raise_for_status()
        data = r.json()[:limit]
        
        recommendations: List[Dict[str, Any]] = []
        for item in data:
            show = item.get("show", {})
            recommendations.append({
                "title": show.get("name"),
                "year": show.get("premiered", "")[:4] if show.get("premiered") else "N/A",
                "rating": show.get("rating", {}).get("average", "N/A"),
                "genres": show.get("genres", []),
                "summary": (show.get("summary", "")
                           .replace("<p>", "")
                           .replace("</p>", "")
                           .replace("<b>", "")
                           .replace("</b>", "")[:150] + "..."),
                "status": show.get("status"),
            })
        
        return {
            "query": query,
            "count": len(recommendations),
            "shows": recommendations
        }
    
    except Exception as e:
        return {"error": str(e)}

if __name__ == "__main__":
    mcp.run()  # stdio server