from pydantic import BaseModel, Field
from typing import Optional
from datetime import date

# _______________Hotel ____________________________

class HotelSearchModel(BaseModel):
    start_date : Optional[date] = None
    end_date: Optional[date] = None
    location: Optional[str] = None

