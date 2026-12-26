from typing import List,Any
from schemas.flight_schema import FlightSearchRequest
from schemas.hotel_schema import HotelSearchModel
from langchain_core.messages import SystemMessage,HumanMessage
from typing import Optional
from datetime import date
from llm import llm


#------------ Func to extract info from user query for tools params -------------
#====== Flight ===========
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



#============= Hotel ==============
def extract_hotel_search_fields(user_query: str) -> HotelSearchModel:
    extractor =  llm.with_structured_output(HotelSearchModel)
    return extractor.invoke([
        SystemMessage(content="Extract the start_date, end_date and location or place needed"
                      f"for a hotel search. Today's date is {date.today().isoformat()}. "
                      "Convert relative dates to YYYY-MM-DD. Return null for missing"),
        HumanMessage(content=user_query)
    ])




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


