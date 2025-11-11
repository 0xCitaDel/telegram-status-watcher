from fastapi import FastAPI
from .database import engine, Base
from .routers import users

app = FastAPI(title="FastAPI + Alembic minimal")

# Роутер для примера
app.include_router(users.router)

@app.get("/")
def read_root():
    return {"message": "FastAPI is running successfully!"}
