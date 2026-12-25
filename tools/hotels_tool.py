import os 
from dotenv import load_dotenv
from tavily import TavilyClient
import serpapi

load_dotenv()

# tavily_api_key = os.getenv("TAVILY_API_KEY")
serpapi_key = os.getenv("SERPAPI_KEY")


def search_hotels(hotel_query):    
    client = serpapi.Client(api_key=serpapi_key)
    results = client.search({
    "engine": "google_hotels",
    "q": hotel_query["location"],
    "check_in_date": hotel_query["start_date"],
    "check_out_date": hotel_query["end_date"],
    "currency":"INR",
    })
    properties = results["properties"]
    return properties[0:5]

