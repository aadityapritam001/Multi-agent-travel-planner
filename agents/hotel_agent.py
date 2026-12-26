from graph.state import TravelState
from tools.hotels_tool import search_hotels
from langchain_core.messages import AIMessage



# Hotel Agent
def hotel_agent(state: TravelState):
    query = state["hotel_query"]

    hotel_details = search_hotels(query)
    return {
        "hotel_response" : hotel_details,
        "messages":[
            AIMessage(content=f"Hotel details fetched!")
        ],
        "llm_call_counts":state.get("llm_call_counts",0)+1
    }
