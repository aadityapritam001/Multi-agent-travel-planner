from pydantic import BaseModel, Field
from typing import Optional
from datetime import date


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
