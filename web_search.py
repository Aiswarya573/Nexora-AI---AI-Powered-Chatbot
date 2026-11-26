
import os

from dotenv import load_dotenv
from tavily import TavilyClient

# Load API key from .env
load_dotenv()

API_KEY = os.getenv("TAVILY_API_KEY")

if not API_KEY:
    raise ValueError(
        "TAVILY_API_KEY is missing. Check your .env file."
    )

# Create Tavily client
tavily = TavilyClient(api_key=API_KEY)


def search_web(query):

    if not query.strip():
        return []

    response = tavily.search(
        query=query,
        search_depth="basic",
        max_results=5
    )

    results = []

    for item in response.get("results", []):

        results.append({
            "title": item.get("title", ""),
            "url": item.get("url", ""),
            "content": item.get("content", "")
        })

    return results


def format_search_results(results):

    if not results:
        return "No useful search results found."

    formatted = []

    for index, item in enumerate(results, start=1):

        formatted.append(
            f"""
Source {index}
Title: {item['title']}
URL: {item['url']}
Content: {item['content']}
"""
        )

    return "\n".join(formatted)
