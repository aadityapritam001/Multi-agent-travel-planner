import os 
from dotenv import load_dotenv
from tavily import TavilyClient

load_dotenv()

tavily_api_key = os.getenv("TAVILY_API_KEY")


def search_hotels(user_query):    
    client = TavilyClient(tavily_api_key)
    response = client.search(
        query=user_query,
        max_results=5
        # search_depth="advanced",
        # include_favicon=True,
        # include_usage=True
    )

    return response

