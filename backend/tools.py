"""Agent tools.

Two tools give the agent a choice the LLM makes at runtime:
  - football_kb_search : retrieves from the pre-built Pinecone knowledge base
  - wikipedia_search   : live Wikipedia lookup for anything not in the KB
"""

from functools import lru_cache

import wikipedia
from langchain_core.tools.retriever import create_retriever_tool
from langchain_aws import BedrockEmbeddings
from langchain_community.tools import WikipediaQueryRun
from langchain_community.utilities import WikipediaAPIWrapper
from langchain_pinecone import PineconeVectorStore

from config import (
    AWS_REGION,
    BEDROCK_EMBED_MODEL_ID,
    PINECONE_INDEX,
    TOP_K,
    WIKIPEDIA_USER_AGENT,
)

wikipedia.set_user_agent(WIKIPEDIA_USER_AGENT)


@lru_cache(maxsize=1)
def get_retriever():
    print("PineconeVectorStore")
    embeddings = BedrockEmbeddings(
        model_id=BEDROCK_EMBED_MODEL_ID, region_name=AWS_REGION
    )
    vectorstore = PineconeVectorStore.from_existing_index(
        index_name=PINECONE_INDEX, embedding=embeddings
    )
    return vectorstore.as_retriever(search_kwargs={"k": TOP_K})


@lru_cache(maxsize=1)
def get_tools():
    kb_tool = create_retriever_tool(
        get_retriever(),
        name="football_kb_search",
        description=(
            "Search the indexed FIFA World Cup knowledge base (history, winners, "
            "rules/Laws of the Game, and major national teams). Use this FIRST for "
            "any World Cup facts, rules, or team history."
        ),
    )

    wiki_tool = WikipediaQueryRun(
        api_wrapper=WikipediaAPIWrapper(top_k_results=2, doc_content_chars_max=2000),
        name="wikipedia_search",
        description=(
            "Look up general football facts on Wikipedia that are not in the "
            "knowledge base, e.g. specific players, recent details, or other teams."
        ),
    )

    return [kb_tool, wiki_tool]
