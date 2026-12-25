from datetime import date
from typing import List, TypedDict, Any, Annotated, Optional
import json
from langgraph.graph import StateGraph, START, END
from langgraph.checkpoint.postgres import PostgresSaver
from langchain_core.messages import AnyMessage,SystemMessage,AIMessage,HumanMessage
from pydantic import BaseModel, Field
import operator
from langchain_groq import ChatGroq
import psycopg
from uuid import uuid4

import os
from  dotenv import load_dotenv
from tools.flight_tool import get_flight_info
from tools.hotels_tool import search_hotels

load_dotenv()

database_url = os.getenv("DATABASE_URI")


############################### LLM  #########################################
llm = ChatGroq(model="openai/gpt-oss-20b", temperature=0.2)



###############################################################################
# State
class TravelState(TypedDict):
    messages : Annotated[List[AnyMessage],operator.add]
    user_query : str
    flight_query: dict[str, str]
    hotel_query: dict[str, str]
    flight_response: str
    hotel_response: str
    itinerary: str
    llm_call_counts: int



################# Flight & Hotel Search Schema/Model ###############################

# _____________FLIGHT _________________________________

class FlightSearchRequest(BaseModel):
    departure_id: Optional[str] = Field(
        default=None,
        description="Three-letter IATA airport or city code for the departure location",
    )
    arrival_id: Optional[str] = Field(
        default=None,
        description="Three-letter IATA airport or city code for the arrival location",
    )
    outbound_date: Optional[date] = Field(
        default=None,
        description="Departure date in YYYY-MM-DD format",
    )
    return_date: Optional[date] = Field(
        default=None,
        description="Returning flight date in YYYY-MM-DD format"
    )


def extract_flight_search_request(user_query: str) -> FlightSearchRequest:
    extractor = llm.with_structured_output(FlightSearchRequest)
    return extractor.invoke([
        SystemMessage(content=(
            "Extract the departure location, arrival location, outbound date and return date needed "
            f"for a flight search. Today's date is {date.today().isoformat()}. "
            "Resolve locations to three-letter IATA airport or city codes only when "
            "unambiguous. Convert relative dates to YYYY-MM-DD. Return null for missing "
            "or ambiguous values; do not guess."
        )),
        HumanMessage(content=user_query),
    ])


def is_valid_iata_location(value: Optional[str]) -> bool:
    code = value.strip() if value else ""
    return len(code) == 3 and code.isascii() and code.isalpha()


# _______________Hotel ____________________________

class HotelSearchModel(BaseModel):
    start_date : Optional[date] = None
    end_date: Optional[date] = None
    location: Optional[str] = None

def extract_hotel_search_fields(user_query: str) -> HotelSearchModel:
    extractor =  llm.with_structured_output(HotelSearchModel)
    return extractor.invoke([
        SystemMessage(content="Extract the start_date, end_date and location or place needed"
                      f"for a hotel search. Today's date is {date.today().isoformat()}. "
                      "Convert relative dates to YYYY-MM-DD. Return null for missing"),
        HumanMessage(content=user_query)
    ])



########################### AGENTS #############################################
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


# Itinerary Agent
def summarize_flight_results(flights: list[dict[str, Any]]) -> list[dict[str, Any]]:
    fields = (
        "flight",
        "source",
        "start time",
        "destination",
        "end_time",
        "duration",
        "airline",
        "flight_no",
        "price",
        "type",
    )
    return [
        {field: flight[field] for field in fields if field in flight}
        for flight in flights[:5]
    ]


def summarize_hotel_results(hotels: list[dict[str, Any]]) -> list[dict[str, Any]]:
    fields = (
        "name",
        "hotel_class",
        "overall_rating",
        "reviews",
        "rate_per_night",
        "total_rate",
        "check_in_time",
        "check_out_time",
        "description",
        "amenities",
    )
    summaries = []
    for hotel in hotels[:5]:
        summary = {field: hotel[field] for field in fields if field in hotel}
        if isinstance(summary.get("description"), str):
            summary["description"] = summary["description"][:80]
        if isinstance(summary.get("amenities"), list):
            summary["amenities"] = summary["amenities"][:5]
        summaries.append(summary)
    return summaries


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


################################# GRAPH ###############################################
graph = StateGraph(TravelState)
graph.add_node("flight_agent",flight_agent)
graph.add_node("hotel_agent",hotel_agent),
graph.add_node("itinerary_agent",itinerary_agent)

graph.add_edge(START,"flight_agent")
graph.add_edge("flight_agent","hotel_agent")
graph.add_edge("hotel_agent","itinerary_agent")
graph.add_edge("itinerary_agent",END)



################################ DATABASE CONNECTION ##################################
# DB Connection 
_conn = psycopg.connect(database_url,autocommit=True)
checkpointer = PostgresSaver(_conn)
checkpointer.setup()

app=graph.compile(checkpointer=checkpointer)



################################# MAIN FUNC CALL #####################################
if __name__=="__main__":

    config = {
        "configurable":{
            "thread_id": str(uuid4())
            # "thread_id": "user_aaditya"
        }
    }

    user_query = input("How can we assist you with a good travel plan :\t")

    # ========== flight ============#
    while True:
        flight_request = extract_flight_search_request(user_query)
        departure_id = (flight_request.departure_id or "").strip().upper()
        arrival_id = (flight_request.arrival_id or "").strip().upper()
        missing_fields = [
            label
            for label, value in (
                ("departure airport or city", departure_id),
                ("arrival airport or city", arrival_id),
                ("outbound date", flight_request.outbound_date),
                ("return date", flight_request.return_date),
            )
            if value is None
        ]
        for label, value in (
            ("departure airport or city IATA code", departure_id),
            ("arrival airport or city IATA code", arrival_id),
        ):
            if not is_valid_iata_location(value):
                missing_fields.append(label)
        if not missing_fields:
            break

        clarification = input(
            f"Please provide the missing or unclear {', '.join(missing_fields)}: "
        )
        if not clarification.strip():
            raise SystemExit("Flight search needs a departure, destination, and date.")
        user_query = f"{user_query}\n{clarification}"

    flight_query = {
        "from": departure_id,
        "to": arrival_id,
        "start_date": flight_request.outbound_date.isoformat(),
        "return_date": flight_request.return_date.isoformat(),
    }

    #============== Hotel =================#
    while True:
        hotel_request = extract_hotel_search_fields(user_query)
        location = (hotel_request.location or "").strip()
        missing_fields = [
            label
            for label, value in (
                # ("booking start date", hotel_request.start_date),
                # ("booking end date", hotel_request.end_date),
                ("location or place", location),
            )
            if value is None
        ]
        for label, value in (
            ("hotel start date", hotel_request.start_date),
            ("hotel booking end date", hotel_request.end_date),
            ("location or place", location),
        ):
            if location is None: 
                missing_fields.append(label)

        if not missing_fields:
            break

        clarification = input(
            f"Please provide the missing or unclear {', '.join(missing_fields)}: "
        )
        if not clarification.strip():
            raise SystemExit("Hotel search needs a start date, end date, and location.")
        user_query = f"{user_query}\n{clarification}"

    hotel_query = {
        "start_date": hotel_request.start_date.isoformat(),
        "end_date": hotel_request.end_date.isoformat(),
        "location": hotel_request.location,
    }
    

    #============ APP  =================#

    result = app.invoke(
        {
            "messages": [ 
                HumanMessage(content=user_query) 
            ],
            "user_query": user_query,
            "flight_query": flight_query,
            "hotel_query": hotel_query,
            "flight_response":"",
            "hotel_response":"",
            "itinerary":"",
            "llm_call_counts":0
        },
        config=config
    )

    print("###########. Final Response. ###################")
    for msg in result["messages"]:
        print(msg.content)


    
    
