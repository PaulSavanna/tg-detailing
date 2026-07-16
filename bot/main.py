import asyncio
import logging
from datetime import datetime, timedelta
from aiogram import Bot, Dispatcher

from bot.config import settings
from bot.services.database import Database
from bot.handlers import setup_handlers

logger = logging.getLogger(__name__)


async def check_reminders(bot: Bot, db: Database):
    while True:
        try:
            now = datetime.now()
            reminder_time = (now + timedelta(hours=1)).strftime("%Y-%m-%dT%H:%M")
            bookings = await db.get_upcoming_bookings(reminder_time)

            for booking in bookings:
                if booking.slot_date and booking.slot_time:
                    booking_dt = datetime.combine(booking.slot_date, booking.slot_time)
                    if now < booking_dt <= now + timedelta(hours=1):
                        try:
                            await bot.send_message(
                                booking.user_id,
                                f"⏰ Напоминание!\n\n"
                                f"Через час у тебя запись:\n"
                                f"🔧 {booking.service_name}\n"
                                f"🚗 {booking.car_info}\n"
                                f"📅 {booking.slot_date.strftime('%d.%m.%Y')} в {booking.slot_time.strftime('%H:%M')}\n\n"
                                f"Ждём тебя!"
                            )
                            await db.mark_reminder_sent(booking.id)
                        except Exception:
                            logger.exception("Failed to send reminder to user %s", booking.user_id)
        except Exception:
            logger.exception("Error in reminder check loop")

        await asyncio.sleep(60)


async def main():
    bot = Bot(token=settings.bot_token)
    dp = Dispatcher()

    db = Database(settings.db_path)
    await db.init()

    setup_handlers(dp)

    asyncio.create_task(check_reminders(bot, db))

    print("🚗 Detailing Booking Bot started!")
    await dp.start_polling(bot)


if __name__ == "__main__":
    asyncio.run(main())
