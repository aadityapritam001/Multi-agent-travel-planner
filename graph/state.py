from typing import TypedDict, Annotated,List
from langchain_core.messages import AnyMessage
import operator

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

