import asyncio
import json
from aiogram import Bot, Dispatcher, types
from aiogram.fsm.storage.memory import MemoryStorage
from config import BOT_TOKEN
from handlers import other_handlers, user_handlers
from keysboards import *
from google_calendar import calendar_api

storage = MemoryStorage()
bot = Bot(token=BOT_TOKEN)
dp = Dispatcher()

dp["google_calendar"] = calendar_api

dp.include_router(user_handlers.router)
dp.include_router(other_handlers.router)

async def handler(event: dict, context):
    try:

        body = event.get("body", "{}")
        update_data = json.loads(body)
        update = types.Update(**update_data)

        update = types.Update(**update_data)

        await dp.feed_update(bot=bot, update=update)
        
        return {
            "statusCode": 200,
            "body": json.dumps({"ok": True})
        }
    except Exception as e:
        return {
            "statusCode": 500,
            "body": json.dumps({"error": str(e)})
        }

async def main() -> None:
    await dp.start_polling(bot)

if __name__ == '__main__':
    asyncio.run(main())