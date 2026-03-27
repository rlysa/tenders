import asyncio, sys, uvicorn

from apscheduler.schedulers.asyncio import AsyncIOScheduler
from fastapi import FastAPI
from starlette.middleware.cors import CORSMiddleware
from contextlib import asynccontextmanager

from run_pipeline import run_templates
from db.session import init_db
from db.db_load import add_services
from api.routers import auth, templates, users, run_history

@asynccontextmanager
async def lifespan(app: FastAPI):
    init_db()
    add_services()

    scheduler = AsyncIOScheduler()

    # запуск в 12:00
    scheduler.add_job(
        run_templates,
        trigger="cron",
        hour=12,
        minute=00,
    )

    # запуск в 18:00
    scheduler.add_job(
        run_templates,
        trigger="cron",
        hour=18,
        minute=0,
    )

    scheduler.start()

    yield

    scheduler.shutdown()

app = FastAPI(title="Tender Parser API", lifespan=lifespan)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(auth.router)
app.include_router(templates.router)
app.include_router(users.router)
app.include_router(run_history.router)

if __name__ == "__main__":
    uvicorn.run("api.main:app", host="0.0.0.0", port=8000, reload=False)