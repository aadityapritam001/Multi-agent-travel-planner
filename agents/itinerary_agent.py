from graph.state import TravelState
from langchain_core.messages import SystemMessage,HumanMessage
from utils.utils import summarize_flight_results,summarize_hotel_results
from llm import llm


def itinerary_agent(state: TravelState):
    flight_results = summarize_flight_results(state["flight_response"])
    hotel_results = summarize_hotel_results(state["hotel_response"])
    prompt = f"""Prepare a clear, concise travel search summary for:
    {state["user_query"]}

    Fight Result:
    {flight_results}

    Hotel Result:
    {hotel_results}

    Workflow & Guardrails:
    Strict Grounding: Never invent flight numbers, airlines, prices, hotel names, or availability. 
    Present only data returned by your tools. If a tool returns no results or errors out, inform the user transparently and suggest adjusting dates or nearby airports.
    """

    response = llm.invoke([
        SystemMessage(
            content="You are an expert AI Travel planner expert. Your goal is to help users make plan trips by finding flights and hotels based on their specific dates, budgets, and preferences, and assembling clear, actionable itineraries."
        ),
        HumanMessage(content=prompt)
    ]) #max_tokens=1200)

    return {
        "itinerary":response.content,
        "messages":[response],
        "llm_call_counts":state.get("llm_call_counts",0)+1
    }