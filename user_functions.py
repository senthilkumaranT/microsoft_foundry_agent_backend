import json
import os
from typing import Any, Callable, Set
from firecrawl import Firecrawl

#Create a function to search the web
def web_search(query: str, limit: int = 3) -> str:
     """
     Searches the web for the specified query using Firecrawl and returns the results.
     Use this tool when you need to search the web, lookup information online, find news, or search firecrawl.

     :param query: The search query to look up on the web.
     :param limit: The maximum number of search results to return (default is 3).
     :return: A JSON string containing the search results.
     """
     print(f"\n[LOG] [TOOL CALL] Executing web search for query: '{query}' (limit: {limit})")
     api_key = os.getenv("fire_crawl")
     app = Firecrawl(api_key=api_key)
     try:
          results = app.search(query=query, limit=limit)
          print(f"[LOG] [TOOL SUCCESS] Web search completed successfully.")
          if hasattr(results, "model_dump"):
               return json.dumps(results.model_dump())
          elif hasattr(results, "dict"):
               return json.dumps(results.dict())
          return json.dumps(results)
     except Exception as e:
          print(f"[LOG] [TOOL ERROR] Web search failed: {e}")
          return json.dumps({"error": f"Failed to perform search: {str(e)}"})

#Define a set of callable functions
user_functions: Set[Callable[..., Any]] = {
     web_search
}
