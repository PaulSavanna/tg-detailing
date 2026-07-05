import aiosqlite
from datetime import date, time
from bot.models.booking import Service, Slot, Booking


class Database:
    def __init__(self, db_path: str):
        self.db_path = db_path

    async def init(self):
        async with aiosqlite.connect(self.db_path) as db:
            await db.execute("""
                CREATE TABLE IF NOT EXISTS services (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    name TEXT NOT NULL,
                    duration INTEGER DEFAULT 120,
                    price REAL DEFAULT 0,
                    description TEXT DEFAULT ''
                )
            """)
            await db.execute("""
                CREATE TABLE IF NOT EXISTS slots (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    slot_date TEXT NOT NULL,
                    slot_time TEXT NOT NULL,
                    is_available INTEGER DEFAULT 1,
                    UNIQUE(slot_date, slot_time)
                )
            """)
            await db.execute("""
                CREATE TABLE IF NOT EXISTS bookings (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    user_id INTEGER NOT NULL,
                    user_name TEXT NOT NULL,
                    user_phone TEXT DEFAULT '',
                    service_id INTEGER NOT NULL,
                    service_name TEXT NOT NULL,
                    car_info TEXT DEFAULT '',
                    slot_date TEXT NOT NULL,
                    slot_time TEXT NOT NULL,
                    status TEXT DEFAULT 'confirmed',
                    FOREIGN KEY (service_id) REFERENCES services(id)
                )
            """)
            await db.commit()

    async def add_service(self, service: Service) -> int:
        async with aiosqlite.connect(self.db_path) as db:
            cursor = await db.execute(
                "INSERT INTO services (name, duration, price, description) VALUES (?, ?, ?, ?)",
                (service.name, service.duration, service.price, service.description),
            )
            await db.commit()
            return cursor.lastrowid

    async def get_services(self) -> list[Service]:
        async with aiosqlite.connect(self.db_path) as db:
            db.row_factory = aiosqlite.Row
            async with db.execute("SELECT * FROM services") as cursor:
                rows = await cursor.fetchall()
                return [
                    Service(id=row["id"], name=row["name"], duration=row["duration"],
                            price=row["price"], description=row["description"])
                    for row in rows
                ]

    async def generate_slots(self, target_date: date, work_start: str, work_end: str, slot_minutes: int):
        start_h, start_m = map(int, work_start.split(":"))
        end_h, end_m = map(int, work_end.split(":"))
        current = time(start_h, start_m)
        end = time(end_h, end_m)

        async with aiosqlite.connect(self.db_path) as db:
            while current < end:
                await db.execute(
                    "INSERT OR IGNORE INTO slots (slot_date, slot_time, is_available) VALUES (?, ?, 1)",
                    (target_date.isoformat(), current.isoformat()),
                )
                minutes = current.hour * 60 + current.minute + slot_minutes
                current = time(minutes // 60, minutes % 60)
            await db.commit()

    async def get_available_slots(self, target_date: date) -> list[Slot]:
        async with aiosqlite.connect(self.db_path) as db:
            db.row_factory = aiosqlite.Row
            async with db.execute(
                "SELECT * FROM slots WHERE slot_date = ? AND is_available = 1 ORDER BY slot_time",
                (target_date.isoformat(),),
            ) as cursor:
                rows = await cursor.fetchall()
                return [
                    Slot(id=row["id"], slot_date=date.fromisoformat(row["slot_date"]),
                         slot_time=time.fromisoformat(row["slot_time"]), is_available=bool(row["is_available"]))
                    for row in rows
                ]

    async def book_slot(self, slot_id: int, user_id: int, user_name: str,
                        user_phone: str, car_info: str, service: Service) -> Booking | None:
        async with aiosqlite.connect(self.db_path) as db:
            db.row_factory = aiosqlite.Row
            async with db.execute("SELECT * FROM slots WHERE id = ? AND is_available = 1", (slot_id,)) as cursor:
                slot_row = await cursor.fetchone()
                if not slot_row:
                    return None

            await db.execute("UPDATE slots SET is_available = 0 WHERE id = ?", (slot_id,))
            cursor = await db.execute(
                """INSERT INTO bookings (user_id, user_name, user_phone, service_id, service_name, car_info, slot_date, slot_time)
                   VALUES (?, ?, ?, ?, ?, ?, ?, ?)""",
                (user_id, user_name, user_phone, service.id or 0, service.name, car_info,
                 slot_row["slot_date"], slot_row["slot_time"]),
            )
            await db.commit()
            return Booking(
                id=cursor.lastrowid, user_id=user_id, user_name=user_name, user_phone=user_phone,
                service_id=service.id or 0, service_name=service.name, car_info=car_info,
                slot_date=date.fromisoformat(slot_row["slot_date"]),
                slot_time=time.fromisoformat(slot_row["slot_time"]),
            )

    async def cancel_booking(self, booking_id: int, user_id: int) -> bool:
        async with aiosqlite.connect(self.db_path) as db:
            db.row_factory = aiosqlite.Row
            async with db.execute(
                "SELECT * FROM bookings WHERE id = ? AND user_id = ? AND status = 'confirmed'",
                (booking_id, user_id),
            ) as cursor:
                booking = await cursor.fetchone()
                if not booking:
                    return False

            await db.execute("UPDATE bookings SET status = 'cancelled' WHERE id = ?", (booking_id,))
            await db.execute(
                "UPDATE slots SET is_available = 1 WHERE slot_date = ? AND slot_time = ?",
                (booking["slot_date"], booking["slot_time"]),
            )
            await db.commit()
            return True

    async def get_user_bookings(self, user_id: int) -> list[Booking]:
        async with aiosqlite.connect(self.db_path) as db:
            db.row_factory = aiosqlite.Row
            async with db.execute(
                """SELECT * FROM bookings WHERE user_id = ? AND status = 'confirmed'
                   ORDER BY slot_date, slot_time""", (user_id,),
            ) as cursor:
                rows = await cursor.fetchall()
                return [
                    Booking(id=row["id"], user_id=row["user_id"], user_name=row["user_name"],
                            user_phone=row["user_phone"], service_id=row["service_id"],
                            service_name=row["service_name"], car_info=row["car_info"],
                            slot_date=date.fromisoformat(row["slot_date"]),
                            slot_time=time.fromisoformat(row["slot_time"]), status=row["status"])
                    for row in rows
                ]

    async def get_upcoming_bookings(self, before_datetime: str) -> list[Booking]:
        async with aiosqlite.connect(self.db_path) as db:
            db.row_factory = aiosqlite.Row
            async with db.execute(
                """SELECT * FROM bookings WHERE status = 'confirmed'
                   AND slot_date || 'T' || slot_time <= ?""", (before_datetime,),
            ) as cursor:
                rows = await cursor.fetchall()
                return [
                    Booking(id=row["id"], user_id=row["user_id"], user_name=row["user_name"],
                            user_phone=row["user_phone"], service_id=row["service_id"],
                            service_name=row["service_name"], car_info=row["car_info"],
                            slot_date=date.fromisoformat(row["slot_date"]),
                            slot_time=time.fromisoformat(row["slot_time"]), status=row["status"])
                    for row in rows
                ]

    async def mark_reminder_sent(self, booking_id: int):
        async with aiosqlite.connect(self.db_path) as db:
            await db.execute("UPDATE bookings SET status = 'reminded' WHERE id = ?", (booking_id,))
            await db.commit()
