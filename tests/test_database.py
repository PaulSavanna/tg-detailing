import pytest
from datetime import date, time
from bot.services.database import Database
from bot.models.booking import Service


@pytest.fixture
def db(tmp_path):
    return Database(str(tmp_path / "test.db"))


@pytest.mark.asyncio
async def test_init_db(db):
    await db.init()
    services = await db.get_services()
    assert services == []


@pytest.mark.asyncio
async def test_add_service(db):
    await db.init()
    service = Service(name="Полировка", duration=120, price=5000, description="Кузов")
    await db.add_service(service)
    services = await db.get_services()
    assert len(services) == 1
    assert services[0].name == "Полировка"


@pytest.mark.asyncio
async def test_generate_slots(db):
    await db.init()
    today = date.today()
    await db.generate_slots(today, "09:00", "13:00", 120)
    slots = await db.get_available_slots(today)
    assert len(slots) == 2
    assert slots[0].slot_time == time(9, 0)
    assert slots[1].slot_time == time(11, 0)


@pytest.mark.asyncio
async def test_book_slot(db):
    await db.init()
    service = Service(name="Керамика", duration=180, price=15000)
    service_id = await db.add_service(service)

    today = date.today()
    await db.generate_slots(today, "10:00", "14:00", 120)
    slots = await db.get_available_slots(today)

    booking = await db.book_slot(slots[0].id, 123, "Иван", "+79001234567", "BMW X5", service)
    assert booking is not None
    assert booking.car_info == "BMW X5"

    available = await db.get_available_slots(today)
    assert len(available) == 1


@pytest.mark.asyncio
async def test_cancel_booking(db):
    await db.init()
    service = Service(name="Химчистка", duration=240, price=8000)
    await db.add_service(service)

    today = date.today()
    await db.generate_slots(today, "10:00", "14:00", 120)
    slots = await db.get_available_slots(today)

    booking = await db.book_slot(slots[0].id, 123, "Иван", "", "Audi A6", service)
    success = await db.cancel_booking(booking.id, 123)
    assert success

    available = await db.get_available_slots(today)
    assert len(available) == 2


@pytest.mark.asyncio
async def test_get_user_bookings(db):
    await db.init()
    service = Service(name="Полировка", duration=120, price=5000)
    await db.add_service(service)

    today = date.today()
    await db.generate_slots(today, "10:00", "14:00", 120)
    slots = await db.get_available_slots(today)

    await db.book_slot(slots[0].id, 123, "Иван", "", "Tesla Model 3", service)
    bookings = await db.get_user_bookings(123)
    assert len(bookings) == 1
    assert bookings[0].car_info == "Tesla Model 3"
