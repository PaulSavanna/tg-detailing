from datetime import date, timedelta
from aiogram import Router, types
from aiogram.types import InlineKeyboardMarkup, InlineKeyboardButton

from bot.services.database import Database
from bot.models.booking import Service
from bot.config import settings

router = Router()
db = Database(settings.db_path)

user_states: dict[int, dict] = {}


def get_main_menu():
    return InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text="🚗 Записаться", callback_data="book")],
        [InlineKeyboardButton(text="📋 Мои записи", callback_data="my_bookings")],
        [InlineKeyboardButton(text="🔧 Услуги", callback_data="services")],
    ])


def get_back_menu():
    return InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text="◀️ Назад", callback_data="back")]
    ])


@router.callback_query(lambda c: c.data == "back")
async def callback_back(callback: types.CallbackQuery):
    user_states.pop(callback.from_user.id, None)
    await callback.message.edit_text("Выбери действие:", reply_markup=get_main_menu())
    await callback.answer()


@router.callback_query(lambda c: c.data == "book")
async def callback_book(callback: types.CallbackQuery):
    services = await db.get_services()
    if not services:
        await callback.message.edit_text("⚠️ Услуги пока не добавлены.", reply_markup=get_main_menu())
        await callback.answer()
        return

    kb = InlineKeyboardMarkup(inline_keyboard=[])
    for s in services:
        kb.add(InlineKeyboardButton(text=f"🔧 {s.name} — {s.price}₽", callback_data=f"svc_{s.id}"))
    kb.add(InlineKeyboardButton(text="◀️ Назад", callback_data="back"))

    await callback.message.edit_text("Выбери услугу:", reply_markup=kb)
    await callback.answer()


@router.callback_query(lambda c: c.data.startswith("svc_"))
async def callback_service(callback: types.CallbackQuery):
    service_id = int(callback.data.split("_")[1])
    services = await db.get_services()
    service = next((s for s in services if s.id == service_id), None)

    if not service:
        await callback.answer("Услуга не найдена")
        return

    user_states[callback.from_user.id] = {"service_id": service.id, "service_name": service.name}

    await callback.message.edit_text(
        f"🔧 {service.name}\n"
        f"📝 {service.description or 'Описание отсутствует'}\n"
        f"⏱ {service.duration} мин | 💰 {service.price}₽\n\n"
        f"Напиши марку и модель авто:",
        reply_markup=get_back_menu()
    )
    await callback.answer()


@router.callback_query(lambda c: c.data == "my_bookings")
async def callback_my_bookings(callback: types.CallbackQuery):
    bookings = await db.get_user_bookings(callback.from_user.id)

    if not bookings:
        await callback.message.edit_text("📋 У тебя нет записей.", reply_markup=get_main_menu())
        await callback.answer()
        return

    kb = InlineKeyboardMarkup(inline_keyboard=[])
    for b in bookings:
        kb.add(InlineKeyboardButton(
            text=f"❌ {b.service_name} {b.slot_date.strftime('%d.%m')} {b.slot_time.strftime('%H:%M')}",
            callback_data=f"cancel_{b.id}"
        ))
    kb.add(InlineKeyboardButton(text="◀️ Назад", callback_data="back"))

    text = "📋 Твои записи:\n\n"
    for b in bookings:
        text += f"• {b.service_name} — {b.car_info}\n  📅 {b.slot_date.strftime('%d.%m.%Y')} в {b.slot_time.strftime('%H:%M')}\n\n"

    await callback.message.edit_text(text, reply_markup=kb)
    await callback.answer()


@router.callback_query(lambda c: c.data.startswith("cancel_"))
async def callback_cancel(callback: types.CallbackQuery):
    booking_id = int(callback.data.split("_")[1])
    success = await db.cancel_booking(booking_id, callback.from_user.id)

    if success:
        await callback.message.edit_text("✅ Запись отменена!", reply_markup=get_main_menu())
    else:
        await callback.message.edit_text("❌ Запись не найдена.", reply_markup=get_main_menu())
    await callback.answer()


@router.callback_query(lambda c: c.data == "services")
async def callback_services(callback: types.CallbackQuery):
    services = await db.get_services()

    if not services:
        await callback.message.edit_text("🔧 Услуги пока не добавлены.", reply_markup=get_main_menu())
        await callback.answer()
        return

    text = "🔧 Наши услуги:\n\n"
    for s in services:
        text += f"• {s.name} — {s.duration} мин, {s.price}₽\n  {s.description}\n\n"

    await callback.message.edit_text(text, reply_markup=get_main_menu())
    await callback.answer()


@router.callback_query(lambda c: c.data in ["today", "tomorrow", "day3"])
async def callback_date(callback: types.CallbackQuery):
    state = user_states.get(callback.from_user.id)
    if not state:
        await callback.answer("Начни заново: /start")
        return

    today = date.today()
    if callback.data == "today":
        target_date = today
    elif callback.data == "tomorrow":
        target_date = today + timedelta(days=1)
    else:
        target_date = today + timedelta(days=2)

    await db.generate_slots(target_date, settings.work_start, settings.work_end, settings.slot_minutes)
    slots = await db.get_available_slots(target_date)

    if not slots:
        await callback.message.edit_text("😔 Нет свободных слотов.", reply_markup=get_back_menu())
        await callback.answer()
        return

    state["date"] = target_date

    kb = InlineKeyboardMarkup(inline_keyboard=[])
    row = []
    for i, s in enumerate(slots):
        row.append(InlineKeyboardButton(text=f"⏰ {s.slot_time.strftime('%H:%M')}", callback_data=f"slot_{s.id}"))
        if len(row) == 3:
            kb.row(*row)
            row = []
    if row:
        kb.row(*row)
    kb.add(InlineKeyboardButton(text="◀️ К датам", callback_data="pick_date"))

    await callback.message.edit_text(
        f"📅 {target_date.strftime('%d.%m.%Y')} — свободные слоты:",
        reply_markup=kb
    )
    await callback.answer()


@router.callback_query(lambda c: c.data == "pick_date")
async def callback_pick_date(callback: types.CallbackQuery):
    kb = InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text="Сегодня", callback_data="today"),
         InlineKeyboardButton(text="Завтра", callback_data="tomorrow"),
         InlineKeyboardButton(text="Послезавтра", callback_data="day3")],
        [InlineKeyboardButton(text="◀️ Назад", callback_data="back")],
    ])
    await callback.message.edit_text("Выбери дату:", reply_markup=kb)
    await callback.answer()


@router.callback_query(lambda c: c.data.startswith("slot_"))
async def callback_slot(callback: types.CallbackQuery):
    slot_id = int(callback.data.split("_")[1])
    state = user_states.get(callback.from_user.id)

    if not state or "service_id" not in state:
        await callback.answer("Начни заново: /start")
        return

    services = await db.get_services()
    service = next((s for s in services if s.id == state["service_id"]), None)

    if not service:
        await callback.answer("Услуга не найдена")
        return

    booking = await db.book_slot(slot_id, callback.from_user.id, callback.from_user.first_name,
                                  state.get("phone", ""), state.get("car", ""), service)

    if booking:
        await callback.message.edit_text(
            f"✅ Запись создана!\n\n"
            f"🔧 {booking.service_name}\n"
            f"🚗 {booking.car_info}\n"
            f"📅 {booking.slot_date.strftime('%d.%m.%Y')} в {booking.slot_time.strftime('%H:%M')}\n\n"
            f"Напоминание придёт за час!",
            reply_markup=get_main_menu()
        )
        user_states.pop(callback.from_user.id, None)
    else:
        await callback.message.edit_text("😔 Слот уже занят.", reply_markup=get_back_menu())

    await callback.answer()


@router.message()
async def handle_text(message: types.Message):
    user_id = message.from_user.id
    state = user_states.get(user_id, {})

    if "service_id" in state and "car" not in state:
        state["car"] = message.text.strip()
        user_states[user_id] = state

        kb = InlineKeyboardMarkup(inline_keyboard=[
            [InlineKeyboardButton(text="Сегодня", callback_data="today"),
             InlineKeyboardButton(text="Завтра", callback_data="tomorrow"),
             InlineKeyboardButton(text="Послезавтра", callback_data="day3")],
            [InlineKeyboardButton(text="◀️ Назад", callback_data="back")],
        ])
        await message.answer(f"🚗 {message.text.strip()} — выбери дату:", reply_markup=kb)
