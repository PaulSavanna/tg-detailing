from aiogram import Router, types
from aiogram.filters import CommandStart, Command
from aiogram.types import InlineKeyboardMarkup, InlineKeyboardButton

router = Router()


def get_main_menu():
    return InlineKeyboardMarkup(inline_keyboard=[
        [InlineKeyboardButton(text="🚗 Записаться", callback_data="book")],
        [InlineKeyboardButton(text="📋 Мои записи", callback_data="my_bookings")],
        [InlineKeyboardButton(text="🔧 Услуги", callback_data="services")],
        [InlineKeyboardButton(text="❓ Помощь", callback_data="help")],
    ])


@router.message(CommandStart())
async def cmd_start(message: types.Message):
    from bot.config import settings
    await message.answer(
        f"🚗 {settings.studio_name}\n\n"
        "Запишись на детейлинг!",
        reply_markup=get_main_menu()
    )


@router.message(Command("help"))
async def cmd_help(message: types.Message):
    await message.answer(
        "📝 Как записаться:\n\n"
        "1. Нажми «Записаться»\n"
        "2. Выбери услугу\n"
        "3. Укажи марку авто\n"
        "4. Выбери дату и время\n\n"
        "Напоминание приходит за час до визита!",
        reply_markup=get_main_menu()
    )


@router.callback_query(lambda c: c.data == "help")
async def callback_help(callback: types.CallbackQuery):
    await callback.message.edit_text(
        "📝 Нажми «Записаться» чтобы выбрать услугу и записаться.",
        reply_markup=get_main_menu()
    )
    await callback.answer()
