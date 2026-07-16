# TG Detailing Booking Bot

Telegram bot for booking detailing studio appointments.

## Features

- Services with prices and descriptions
- Car brand selection
- Date and time picker
- My bookings + cancel
- Reminder 1 hour before visit

## Setup

```bash
pip install -r requirements.txt
cp .env.example .env
# Fill in BOT_TOKEN and settings
python -m bot.main
```

## Configuration

```env
BOT_TOKEN=bot token
STUDIO_NAME=Detailing Studio
WORK_START=09:00
WORK_END=20:00
SLOT_MINUTES=120
```

## How to book

1. Tap "Book"
2. Select a service
3. Enter your car brand
4. Pick date and time
5. Done! Reminder 1 hour before

## Commands

- `/start` — main menu
- `/help` — help
