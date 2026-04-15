import os

from dotenv import load_dotenv
from strands import Agent, tool
from bedrock_agentcore.runtime import BedrockAgentCoreApp
from model.load import load_model
import requests

load_dotenv()

app = BedrockAgentCoreApp()


@tool
def web_search(query: str) -> str:
    """Search the web and return latest results."""

    print("TOOL CALLED:", query)

    api_key = os.getenv("SERP_API_KEY")

    url = "https://serpapi.com/search.json"
    params = {
        "q": query,
        "api_key": api_key,
        "num": 3,
    }

    try:
        res = requests.get(url, params=params).json()

        results = []
        for r in res.get("organic_results", [])[:3]:
            results.append(f"{r['title']} - {r['snippet']}")

        return "\n".join(results) if results else "No results found"
    except Exception as e:
        return f"Error: {str(e)}"



SYSTEM_PROMPT = """
You are a web search assistant.

- Always use the web_search tool
- Do not guess answers
- Summarize clearly
"""

_agent = None

def get_or_create_agent():
    global _agent
    if _agent is None:
        _agent = Agent(
            model=load_model(),
            system_prompt=SYSTEM_PROMPT,
            tools=[web_search],
        )
    return _agent


@app.entrypoint
async def invoke(payload, context):
    agent = get_or_create_agent()
    stream = agent.stream_async(payload.get("prompt"))
    
    async for event in stream:
        if "data" in event:
            yield event["data"]
