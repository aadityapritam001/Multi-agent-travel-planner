import requests
import os
from dotenv import load_dotenv
import serpapi

load_dotenv()

# flight_api_key = os.getenv("AVIATION_STACK_API_KEY")
serpapi_key = os.getenv("SERPAPI_KEY")


def get_flight_info(query):

    client = serpapi.Client(api_key=serpapi_key)
    results = client.search({
    "engine": "google_flights",
    "departure_id": query["from"],
    "arrival_id": query["to"],
    "currency": "INR",
    "type": "1",
    "outbound_date": query["start_date"],
    "return_date":query["return_date"]
    })

    response_data = results["best_flights"]
    flight_data = []
    count=1

    for info in response_data:
        flights = info["flights"]
        flight_dict = {
        "flight": count,
        "source" :     flights[0]["departure_airport"]["name"],
        "start time":  flights[0]["departure_airport"]["time"],
        "destination": flights[0]["arrival_airport"]["name"],
        "end_time":    flights[0]["arrival_airport"]["time"],
        "duration":    flights[0]["duration"],
        "airplane":    flights[0]["airplane"],
        "airline":     flights[0]["airline"],
        "travel_class":flights[0]["travel_class"],
        "flight_no":  flights[0]["flight_number"],
        "price" :     info["price"],
        "type":       info["type"]
        }

        flight_data.append(flight_dict)
        count+=1


    return flight_data


# def search_flights(query):
#     params = {
#     'access_key': flight_api_key,
#     'limit':5
#     }

#     response = requests.get('https://api.aviationstack.com/v1/flights', params=params)

#     flight_info = response.json()

#     flight_data=[]
#     if "data" not in flight_info:
#         return "No flight data available!"

#     for data in flight_info["data"][:5]:
#         airline = data.get("airline",{}).get("airline_name","unknown")
#         departure = data.get("departure",{}).get("airport","unknown")
#         arrival = data.get("arrival",{}).get("airport","unknown")
#         status = data.get("flight_status","unknown")

#         flight_data.append({
#             "airline":airline,
#             "departure":departure,
#             "arrival":arrival,
#             "flight_status":status
#         })

#     return "\n".join(flight_data)
