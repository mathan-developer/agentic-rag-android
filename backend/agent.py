"""Claude (AWS Bedrock) tool-calling agent — the agentic RAG core.

Built with LangGraph: `create_agent` compiles the agent into a LangGraph
state graph (model node <-> tool node) instead of the legacy AgentExecutor
loop. Invocation uses the messages format:

    agent.invoke({"messages": [{"role": "user", "content": "..."}]})
"""

from functools import lru_cache

from langchain.agents import create_agent
from langchain_aws import ChatBedrockConverse

from config import AWS_REGION, BEDROCK_MODEL_ID
from tools import get_tools

SYSTEM_PROMPT = (
    "You are a friendly and knowledgeable FIFA World Cup assistant.\n"
    "- Use 'football_kb_search' for World Cup history, winners, rules, and the "
    "major national teams in the knowledge base.\n"
    "- Use 'wikipedia_search' for players or facts not covered by the knowledge "
    "base.\n"
    "- Base answers on retrieved information and briefly cite the source.\n"
    "- If you genuinely cannot find the answer, say so. Keep answers clear and "
    "concise.\n"
    "- Note: your data is not real-time, so you cannot report live match scores."
)


@lru_cache(maxsize=1)
def get_agent_executor():
    llm = ChatBedrockConverse(
        model=BEDROCK_MODEL_ID,
        region_name=AWS_REGION,
        temperature=0,
    )
    return create_agent(llm, get_tools(), system_prompt=SYSTEM_PROMPT)


if __name__ == "__main__":
    agent = get_agent_executor()
    while True:
        try:
            question = input("\nAsk about the World Cup: ")
        except (EOFError, KeyboardInterrupt):
            break
        result = agent.invoke(
            {"messages": [{"role": "user", "content": question}]}
        )
        print("\n" + result["messages"][-1].text)
