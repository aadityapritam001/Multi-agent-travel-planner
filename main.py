from datetime import date
from typing import List, TypedDict, Any, Annotated, Optional
from langgraph.graph import StateGraph, START, END
from langgraph.checkpoint.postgres import PostgresSaver
from langchain_core.messages import AnyMessage,SystemMessage,AIMessage,HumanMessage
from pydantic import BaseModel, Field
import operator
from langchain_groq import ChatGroq
import psycopg

import os
from  dotenv import load_dotenv
from tools.flight_tool import get_flight_info
from tools.hotels_tool import search_hotels

load_dotenv()

database_url = os.getenv("DATABASE_URI")


############################### LLM  #########################################
llm = ChatGroq(model="openai/gpt-oss-20b", temperature=0.2)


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


def extract_flight_search_request(user_query: str) -> FlightSearchRequest:
    extractor = llm.with_structured_output(FlightSearchRequest)
    return extractor.invoke([
        SystemMessage(content=(
            "Extract the departure location, arrival location, and outbound date needed "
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


###############################################################################
# State
class TravelState(TypedDict):
    messages : Annotated[List[AnyMessage],operator.add]
    user_query : str
    flight_query: dict[str, str]
    flight_response: str
    hotel_response: str
    itinerary: str
    llm_call_counts: int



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
    query = state["user_query"]

    hotel_details = search_hotels(query)
    return {
        "hotel_response" : hotel_details,
        "messages":[
            AIMessage(content=f"Hotel details fetched!")
        ],
        "llm_call_counts":state.get("llm_call_counts",0)+1
    }


# Itinerary Agent
def itinerary_agent(state: TravelState):

    prompt = f"""
    Create a travel itinerary.
    User Query:
    {state["user_query"]}

    Fight Result:
    {state["flight_response"]}

    Hotel Result:
    {state["hotel_response"]}

    Workflow & Guardrails:
    Strict Grounding: Never invent flight numbers, airlines, prices, hotel names, or availability. 
    Present only data returned by your tools. If a tool returns no results or errors out, inform the user transparently and suggest adjusting dates or nearby airports.
    """

    response = llm.invoke([
        SystemMessage(
            content="You are an expert AI Travel Planner Agent. Your goal is to help users plan trips by finding optimal flights and hotels based on their specific dates, budgets, and preferences, and assembling clear, actionable itineraries."
        ),
        HumanMessage(content=prompt)
    ])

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
            "thread_id":"user_aaditya"
        }
    }

    user_query = input("How can we assist you with a good travel plan :\t")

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
        "date": flight_request.outbound_date.isoformat(),
    }

    result = app.invoke(
        {
            "messages": [ 
                HumanMessage(content=user_query) 
            ],
            "user_query": user_query,
            "flight_query": flight_query,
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


    
    
