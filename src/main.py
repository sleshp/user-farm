from fastapi import FastAPI, HTTPException
from sqlalchemy import text

from src.api.user_api import user_router
from src.database import async_session

app = FastAPI()


app.include_router(user_router)


@app.get("/health/startup")
async def startup_probe():
    return {"status": "ok"}


@app.get("/health/live")
async def liveness_probe():
    return {"status": "ok"}


@app.get("/health/ready")
async def readiness_probe():
    try:
        async with async_session() as session:
            await session.execute(text("SELECT 1"))
    except Exception:
        raise HTTPException(status_code=503, detail="DB not ready")
    return {"status": "ok"}
