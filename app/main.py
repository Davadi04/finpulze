import os
import secrets
from contextlib import asynccontextmanager
from decimal import Decimal
from typing import Literal

import psycopg
from fastapi import FastAPI, Header, HTTPException
from fastapi.responses import HTMLResponse
from pydantic import BaseModel, Field

DATABASE_URL = os.environ["DATABASE_URL"]
GATEWAY_SECRET = os.environ["PAYMENT_GATEWAY_SECRET"]


@asynccontextmanager
async def lifespan(_: FastAPI):
    with psycopg.connect(DATABASE_URL, connect_timeout=5) as conn:
        conn.execute(
            """CREATE TABLE IF NOT EXISTS transactions (
                   id BIGINT GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
                   merchant TEXT NOT NULL,
                   currency CHAR(3) NOT NULL,
                   amount NUMERIC(14, 2) NOT NULL CHECK (amount > 0),
                   created_at TIMESTAMPTZ NOT NULL DEFAULT now())"""
        )
    yield


app = FastAPI(title="FinPulze API", lifespan=lifespan)


class Transaction(BaseModel):
    merchant: str = Field(min_length=1, max_length=100)
    currency: Literal["USD", "CAD", "GHS", "NGN"]
    amount: Decimal = Field(gt=0, max_digits=14, decimal_places=2)


@app.get("/", response_class=HTMLResponse)
def dashboard():
    return "<h1>FinPulze Dashboard</h1><p>Payments platform is running.</p>"


@app.get("/healthz")
def healthz():
    try:
        with psycopg.connect(DATABASE_URL, connect_timeout=3) as conn:
            conn.execute("SELECT 1")
    except psycopg.Error:
        raise HTTPException(503, "database unavailable")
    return {"status": "ok"}


@app.post("/api/transactions", status_code=201)
def create_transaction(tx: Transaction, x_api_key: str = Header()):
    if not secrets.compare_digest(x_api_key.encode(), GATEWAY_SECRET.encode()):
        raise HTTPException(401, "invalid API key")
    with psycopg.connect(DATABASE_URL, connect_timeout=5) as conn:
        row = conn.execute(
            "INSERT INTO transactions (merchant, currency, amount) VALUES (%s, %s, %s) RETURNING id",
            (tx.merchant, tx.currency, tx.amount),
        ).fetchone()
    return {"id": row[0], "status": "accepted"}
