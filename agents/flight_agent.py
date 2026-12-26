from graph.state import TravelState
from tools.flight_tool import get_flight_info
from langchain_core.messages import AIMessage


# Flight Agent 
def flight_agent(state: TravelState):
    query = state["flight_query"]
    flight_details = get_flight_info(query)
    return {
        "flight_response":flight_details,
        "messages":[
            AIMessage(content=f"Flight details fetched !")
        ],
        "llm_call_counts": state.get("llm_call_counts",0)+1
    }
