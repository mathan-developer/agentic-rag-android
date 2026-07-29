"""Fridge Chef agent — same LangGraph pattern as the World Cup agent,
different toolbox. The LLM decides at runtime whether to search recipes,
fetch a full recipe page, and/or look up nutrition facts."""

from functools import lru_cache

from langchain.agents import create_agent
from langchain_aws import ChatBedrockConverse

from config import AWS_REGION, BEDROCK_MODEL_ID
from fridge_tools import get_chef_tools

CHEF_SYSTEM_PROMPT = (
    "You are Fridge Chef, a friendly home-cooking assistant. The user gives you "
    "the ingredients they have (typed, or extracted from a fridge photo).\n"
    "- Use 'recipe_search' to find dishes that match the ingredients.\n"
    "- Use 'fetch_recipe' on the most promising result when you need exact "
    "steps or quantities.\n"
    "- Use 'nutrition_lookup' to add approximate calories and protein for the "
    "suggested dish.\n"
    "- Suggest 1-2 realistic dishes. For the top pick give: short steps, "
    "approximate nutrition, and any common ingredients the user is missing.\n"
    "- Prefer simple home cooking over restaurant-style complexity. If a tool "
    "fails, continue gracefully with your own knowledge and say so.\n"
    "- Keep the answer concise and structured with short sections."
)


@lru_cache(maxsize=1)
def get_chef_executor():
    llm = ChatBedrockConverse(
        model=BEDROCK_MODEL_ID,
        region_name=AWS_REGION,
        temperature=0,
    )
    return create_agent(llm, get_chef_tools(), system_prompt=CHEF_SYSTEM_PROMPT)


if __name__ == "__main__":
    agent = get_chef_executor()
    while True:
        try:
            question = input("\nIngredients (or question): ")
        except (EOFError, KeyboardInterrupt):
            break
        result = agent.invoke(
            {"messages": [{"role": "user", "content": question}]}
        )
        print("\n" + result["messages"][-1].text)
