from langchain_core.messages import SystemMessage,HumanMessage
from uuid import uuid4
from  dotenv import load_dotenv
from graph.nodes import app
from llm import llm
from utils.utils import (
    extract_flight_search_request,
    extract_hotel_search_fields, 
    is_valid_iata_location,
)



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


    
    
