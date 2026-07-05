from dataclasses import dataclass
from datetime import date, time


@dataclass
class Service:
    id: int | None = None
    name: str = ""
    duration: int = 120
    price: float = 0
    description: str = ""


@dataclass
class Slot:
    id: int | None = None
    slot_date: date | None = None
    slot_time: time | None = None
    is_available: bool = True


@dataclass
class Booking:
    id: int | None = None
    user_id: int = 0
    user_name: str = ""
    user_phone: str = ""
    service_id: int = 0
    service_name: str = ""
    car_info: str = ""
    slot_date: date | None = None
    slot_time: time | None = None
    status: str = "confirmed"
