"""Fridge Chef tools.

Three stateless tools the chef agent picks from at runtime:
  - recipe_search    : web search for recipes matching the ingredients (Tavily)
  - fetch_recipe     : fetch one recipe URL and return its readable text
  - nutrition_lookup : calories/macros for a dish or ingredient (USDA FDC)

Each tool is a plain function with typed inputs and a JSON-string output, so
converting them into an MCP server later is just wrapping the same functions
with FastMCP decorators. Errors are returned as readable strings the agent can
recover from (e.g. suggest the user add an API key) instead of raising.
"""

import json
import re

import requests
from langchain_core.tools import tool

from config import TAVILY_API_KEY, USDA_API_KEY

TAVILY_SEARCH_URL = "https://api.tavily.com/search"
USDA_SEARCH_URL = "https://api.nal.usda.gov/fdc/v1/foods/search"

REQUEST_TIMEOUT = 15
MAX_PAGE_CHARS = 4000

# USDA nutrient names -> friendly labels (values are per 100 g).
_NUTRIENTS = {
    "Energy": "calories_kcal",
    "Protein": "protein_g",
    "Total lipid (fat)": "fat_g",
    "Carbohydrate, by difference": "carbs_g",
    "Fiber, total dietary": "fiber_g",
}


@tool
def recipe_search(query: str, max_results: int = 5) -> str:
    """Search the web for recipes. Pass the available ingredients plus the word
    'recipe' (e.g. 'paneer spinach curd recipe'). Returns a JSON list of
    {title, url, snippet} results to choose from."""
    if not TAVILY_API_KEY:
        return "Error: TAVILY_API_KEY is not set. Add it to backend/.env."
    try:
        resp = requests.post(
            TAVILY_SEARCH_URL,
            headers={"Authorization": f"Bearer {TAVILY_API_KEY}"},
            json={"query": query, "max_results": max_results, "search_depth": "basic"},
            timeout=REQUEST_TIMEOUT,
        )
        resp.raise_for_status()
        results = [
            {
                "title": r.get("title", ""),
                "url": r.get("url", ""),
                "snippet": (r.get("content") or "")[:300],
            }
            for r in resp.json().get("results", [])
        ]
        if not results:
            return "No recipes found. Try fewer or more common ingredients."
        return json.dumps(results, ensure_ascii=False)
    except requests.RequestException as exc:
        return f"Error: recipe search failed ({exc}). Try again or answer from general knowledge."


@tool
def fetch_recipe(url: str) -> str:
    """Fetch a recipe page and return its readable text (ingredients, steps,
    quantities). Use after recipe_search to get exact instructions from the
    most promising result."""
    try:
        resp = requests.get(
            url,
            headers={"User-Agent": "Mozilla/5.0 (fridge-chef-agent)"},
            timeout=REQUEST_TIMEOUT,
        )
        resp.raise_for_status()
    except requests.RequestException as exc:
        return f"Error: could not fetch the page ({exc}). Try another result from recipe_search."

    from bs4 import BeautifulSoup

    soup = BeautifulSoup(resp.text, "html.parser")
    for tag in soup(["script", "style", "nav", "header", "footer", "aside", "form"]):
        tag.decompose()
    text = re.sub(r"\n{3,}", "\n\n", soup.get_text(separator="\n"))
    text = "\n".join(line.strip() for line in text.splitlines() if line.strip())

    if not text:
        return "Error: the page had no readable text. Try another result."
    return text[:MAX_PAGE_CHARS]


@tool
def nutrition_lookup(food: str) -> str:
    """Look up nutrition facts (per 100 g) for a food or dish, e.g. 'paneer'
    or 'palak paneer'. Returns JSON with calories and macros from the USDA
    FoodData Central database."""
    try:
        resp = requests.get(
            USDA_SEARCH_URL,
            params={
                "api_key": USDA_API_KEY,
                "query": food,
                "pageSize": 1,
            },
            timeout=REQUEST_TIMEOUT,
        )
        resp.raise_for_status()
        foods = resp.json().get("foods", [])
    except requests.RequestException as exc:
        return f"Error: nutrition lookup failed ({exc}). Skip nutrition info for this dish."

    if not foods:
        return f"No nutrition data found for '{food}'. Try a simpler name (e.g. 'spinach')."

    top = foods[0]
    facts = {"food": top.get("description", food), "per": "100 g"}
    for nutrient in top.get("foodNutrients", []):
        label = _NUTRIENTS.get(nutrient.get("nutrientName"))
        if label and label not in facts:
            facts[label] = nutrient.get("value")
    return json.dumps(facts, ensure_ascii=False)


def get_chef_tools():
    return [recipe_search, fetch_recipe, nutrition_lookup]
