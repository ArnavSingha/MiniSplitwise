from contextlib import asynccontextmanager
from typing import Annotated

from fastapi import Depends, FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel

from .db import close_client, get_database, initialize_database
from .service import AppError, add_expense, create_group, get_balances, get_group, get_settlements


class GroupCreate(BaseModel):
    name: str
    members: list[str]


class ExpensePayerCreate(BaseModel):
    member_id: int
    amount: str


class ExpenseCreate(BaseModel):
    description: str
    amount: str
    payers: list[ExpensePayerCreate]
    participant_ids: list[int]


@asynccontextmanager
async def lifespan(app: FastAPI):
    initialize_database(get_database())
    yield
    close_client()


app = FastAPI(title="Mini Splitwise", lifespan=lifespan)
app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:5173", "http://127.0.0.1:5173"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


def get_connection():
    return get_database()


Connection = Annotated[object, Depends(get_connection)]


@app.get("/health")
def health() -> dict[str, str]:
    return {"status": "ok"}


@app.post("/groups", status_code=201)
def create_group_endpoint(payload: GroupCreate, conn: Connection) -> dict:
    return _handle_app_error(lambda: create_group(conn, payload.name, payload.members))


@app.get("/groups/{group_id}")
def get_group_endpoint(group_id: int, conn: Connection) -> dict:
    return _handle_app_error(lambda: get_group(conn, group_id))


@app.post("/groups/{group_id}/expenses", status_code=201)
def add_expense_endpoint(group_id: int, payload: ExpenseCreate, conn: Connection) -> dict:
    payer_payload = [payer.model_dump() for payer in payload.payers]
    return _handle_app_error(
        lambda: add_expense(
            conn,
            group_id,
            payload.description,
            payload.amount,
            payer_payload,
            payload.participant_ids,
        )
    )


@app.get("/groups/{group_id}/balances")
def get_balances_endpoint(group_id: int, conn: Connection) -> list[dict]:
    return _handle_app_error(lambda: get_balances(conn, group_id))


@app.get("/groups/{group_id}/settlements")
def get_settlements_endpoint(group_id: int, conn: Connection) -> list[dict]:
    return _handle_app_error(lambda: get_settlements(conn, group_id))


def _handle_app_error(callback):
    try:
        return callback()
    except AppError as exc:
        raise HTTPException(status_code=exc.status_code, detail=exc.message) from exc
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
