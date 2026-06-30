"""Claude (AWS Bedrock) tool-calling agent — the agentic RAG core."""

from functools import lru_cache

from langchain_classic.agents import AgentExecutor, create_tool_calling_agent
from langchain_aws import ChatBedrockConverse
from langchain_core.prompts import ChatPromptTemplate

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

    prompt = ChatPromptTemplate.from_messages(
        [
            ("system", SYSTEM_PROMPT),
            ("human", "{input}"),
            ("placeholder", "{agent_scratchpad}"),
        ]
    )

    tools = get_tools()
    agent = create_tool_calling_agent(llm, tools, prompt)
    return AgentExecutor(agent=agent, tools=tools, verbose=True)


if __name__ == "__main__":
    executor = get_agent_executor()
    while True:
        try:
            question = input("\nAsk about the World Cup: ")
        except (EOFError, KeyboardInterrupt):
            break
        result = executor.invoke({"input": question})
        print("\n" + result["output"])
