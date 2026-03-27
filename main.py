import asyncio
from aiogram import Bot, Dispatcher
from datetime import datetime, timedelta, timezone

from aiogram.client.session.aiohttp import AiohttpSession

from config import BOT_TOKEN
from bot.__routers import routers
from run_pipeline import run_for_template
from db.db_extract import *
from db.session import init_db
from db.db_load import add_services


session = AiohttpSession()
session._connector_init = {'ssl': False}
bot = Bot(token=BOT_TOKEN, session=session)
TIMER_INTERVAL = 60 * 60 * 1  # 1 час
_timer_running = False
_timer_task = None


async def timer_scenario_task():
    global _timer_running
    _timer_running = True

    try:
        while _timer_running:
            now = datetime.now(timezone(timedelta(hours=3)))
            current_hour = now.hour

            if current_hour == 12 or current_hour == 18:
                try:
                    for user in get_users():
                        await bot.send_message(user, f'Запуск сценариев в {now.strftime("%H:%M")}')
                    # await run_for_template(1)  # пока фиксировано 1
                except Exception as e:
                    for admin in get_admins():
                        await bot.send_message(admin, 'Ошибка в таймере')

            wait_seconds = 60 * 60
            while wait_seconds > 0 and _timer_running:
                chunk = min(60, wait_seconds)
                await asyncio.sleep(chunk)
                wait_seconds -= chunk

    except asyncio.CancelledError:
        raise
    except Exception as e:
        for admin in get_admins():
            await bot.send_message(admin, f'Ошибка таймера: {str(e)[:4000]}')
    finally:
        _timer_running = False


async def on_startup():
    global _timer_task
    _timer_task = asyncio.create_task(timer_scenario_task())


async def on_shutdown():
    global _timer_running, _timer_task
    _timer_running = False

    if _timer_task and not _timer_task.done():
        _timer_task.cancel()
        try:
            await _timer_task
        except asyncio.CancelledError:
            pass

    await bot.session.close()


async def main():
    try:
        init_db()
        add_services()
        dp = Dispatcher(bot=bot)
        dp.startup.register(on_startup)
        dp.shutdown.register(on_shutdown)
        for router in routers:
            dp.include_router(router)
        await dp.start_polling(bot, allowed_updates=dp.resolve_used_update_types())

    except Exception as e:
        raise
    finally:
        await on_shutdown()


if __name__ == '__main__':
    asyncio.run(main())