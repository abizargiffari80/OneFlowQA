"""Aplikasi contoh OneFlow QA (API + SQLite + web) — data dummy, lokal saja.

Jalankan:
    .venv\\Scripts\\python.exe -m uvicorn examples.app.main:app --host 127.0.0.1 --port 8765

Endpoint:
    GET  /health                  -> liveness
    POST /auth/login              -> {email, password, mode?: "jwt"|"opaque"}
                                     -> {"succeeded": true, "data": {"token": ...}}
    POST /orders                  (Bearer) -> 201 buat order
    GET  /orders/{id}             -> detail order (JSON, publik)
    GET  /orders/{id}/page        -> halaman HTML status order (publik)
    POST /test/reset              (Bearer) -> HAPUS semua order (cleanup data uji)
    GET  /debug/echo?q=...        -> echo query (khusus uji redaksi)

Token JWT dibuat dengan stdlib (HMAC-SHA256) — cukup untuk demo, BUKAN
implementasi produksi. Mode opaque menyimpan token di tabel tokens.
"""
from __future__ import annotations

import base64
import hashlib
import hmac
import json
import os
import secrets
import sqlite3
import time
import uuid
from pathlib import Path

from fastapi import FastAPI, Header, HTTPException, Query
from pydantic import BaseModel

DB_PATH = Path(__file__).resolve().parents[1] / "appdata" / "demo.db"
JWT_SECRET = os.environ.get("EXAMPLES_JWT_SECRET", "oneflow-demo-jwt-secret-2026")
DEMO_EMAIL = os.environ.get("EXAMPLES_DEMO_EMAIL", "demo@oneflow.local")
DEMO_PASSWORD = os.environ.get("EXAMPLES_DEMO_PASSWORD", "demo-pass-123")

app = FastAPI(title="OneFlow QA Demo App")


def db() -> sqlite3.Connection:
    DB_PATH.parent.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    return conn


def init_db() -> None:
    with db() as conn:
        conn.executescript(
            """
            CREATE TABLE IF NOT EXISTS users (
                email TEXT PRIMARY KEY,
                password_hash TEXT NOT NULL,
                salt TEXT NOT NULL
            );
            CREATE TABLE IF NOT EXISTS orders (
                id TEXT PRIMARY KEY,
                email TEXT NOT NULL,
                product TEXT NOT NULL,
                quantity INTEGER NOT NULL,
                status TEXT NOT NULL,
                created_at TEXT NOT NULL
            );
            CREATE TABLE IF NOT EXISTS tokens (
                token TEXT PRIMARY KEY,
                email TEXT NOT NULL,
                created_at TEXT NOT NULL
            );
            """
        )
        salt = secrets.token_hex(8)
        digest = hashlib.sha256((salt + DEMO_PASSWORD).encode()).hexdigest()
        conn.execute(
            "INSERT OR IGNORE INTO users (email, password_hash, salt) VALUES (?, ?, ?)",
            (DEMO_EMAIL, digest, salt),
        )


def make_jwt(email: str) -> str:
    header = {"alg": "HS256", "typ": "JWT"}
    now = int(time.time())
    payload = {"sub": email, "iat": now, "exp": now + 4 * 3600, "iss": "OneFlow.Demo"}
    b64 = lambda obj: base64.urlsafe_b64encode(
        json.dumps(obj, separators=(",", ":")).encode()
    ).rstrip(b"=").decode()
    signing_input = f"{b64(header)}.{b64(payload)}"
    sig = (
        base64.urlsafe_b64encode(
            hmac.new(JWT_SECRET.encode(), signing_input.encode(), hashlib.sha256).digest()
        )
        .rstrip(b"=")
        .decode()
    )
    return f"{signing_input}.{sig}"


def verify_token(token: str) -> str:
    """Kembalikan email pemilik token, atau raise 401."""
    if token.count(".") == 2:
        head, body, sig = token.split(".")
        expected = (
            base64.urlsafe_b64encode(
                hmac.new(
                    JWT_SECRET.encode(), f"{head}.{body}".encode(), hashlib.sha256
                ).digest()
            )
            .rstrip(b"=")
            .decode()
        )
        if not hmac.compare_digest(sig, expected):
            raise HTTPException(status_code=401, detail="Token tidak valid")
        payload = json.loads(base64.urlsafe_b64decode(body + "=" * (-len(body) % 4)))
        if payload.get("exp", 0) < time.time():
            raise HTTPException(status_code=401, detail="Token kedaluwarsa")
        return str(payload["sub"])
    with db() as conn:
        row = conn.execute(
            "SELECT email FROM tokens WHERE token = ?", (token,)
        ).fetchone()
    if row is None:
        raise HTTPException(status_code=401, detail="Token tidak dikenal")
    return str(row["email"])


class LoginBody(BaseModel):
    email: str
    password: str
    mode: str = "jwt"


class LoginAltBody(BaseModel):
    email: str
    password: str


class PatchOrderBody(BaseModel):
    status: str


class OrderBody(BaseModel):
    product: str
    quantity: int = 1


@app.on_event("startup")
def _seed() -> None:
    init_db()


@app.get("/health")
def health() -> dict:
    return {"status": "ok"}


@app.post("/auth/login")
def login(body: LoginBody) -> dict:
    with db() as conn:
        user = conn.execute(
            "SELECT * FROM users WHERE email = ?", (body.email,)
        ).fetchone()
    if user is None:
        raise HTTPException(status_code=401, detail="User tidak dikenal")
    digest = hashlib.sha256((user["salt"] + body.password).encode()).hexdigest()
    if not hmac.compare_digest(digest, user["password_hash"]):
        raise HTTPException(status_code=401, detail="Password salah")
    token = make_jwt(body.email) if body.mode == "jwt" else uuid.uuid4().hex
    if body.mode != "jwt":
        with db() as conn:
            conn.execute(
                "INSERT INTO tokens (token, email, created_at) VALUES (?, ?, datetime('now'))",
                (token, body.email),
            )
    return {"succeeded": True, "data": {"token": token, "mode": body.mode}}


def _email_from_request(authorization: str, x_auth_token: str = "", token_query: str = "") -> str:
    """Terima token dari tiga jalur (untuk uji jenis auth generik):
    Authorization: Bearer <token>, header X-Auth-Token, atau query ?token=."""
    token = ""
    if authorization.startswith("Bearer "):
        token = authorization.removeprefix("Bearer ").strip()
    elif x_auth_token:
        token = x_auth_token.strip()
    elif token_query:
        token = token_query.strip()
    if not token:
        raise HTTPException(status_code=401, detail="Token wajib (Bearer/X-Auth-Token/query)")
    return verify_token(token)


@app.post("/auth/login-alt")
def login_alt(body: LoginAltBody) -> dict:
    """Login dengan BENTUK RESPONS berbeda (result.token) — untuk uji
    konfigurasi lokasi token pada keyword generik."""
    with db() as conn:
        user = conn.execute(
            "SELECT * FROM users WHERE email = ?", (body.email,)
        ).fetchone()
    if user is None:
        raise HTTPException(status_code=401, detail="User tidak dikenal")
    digest = hashlib.sha256((user["salt"] + body.password).encode()).hexdigest()
    if not hmac.compare_digest(digest, user["password_hash"]):
        raise HTTPException(status_code=401, detail="Password salah")
    return {"succeeded": True, "result": {"token": make_jwt(body.email)}}


@app.post("/orders", status_code=201)
def create_order(
    body: OrderBody,
    authorization: str = Header(default=""),
    x_auth_token: str = Header(default="", alias="X-Auth-Token"),
    q_token: str = Query(default="", alias="token"),
) -> dict:
    email = _email_from_request(authorization, x_auth_token, q_token)
    order_id = f"ORD-{uuid.uuid4().hex[:10].upper()}"
    with db() as conn:
        conn.execute(
            "INSERT INTO orders (id, email, product, quantity, status, created_at) "
            "VALUES (?, ?, ?, ?, 'CREATED', datetime('now'))",
            (order_id, email, body.product, body.quantity),
        )
    return {"succeeded": True, "data": {"id": order_id, "status": "CREATED"}}


@app.patch("/orders/{order_id}")
def patch_order(
    order_id: str,
    body: PatchOrderBody,
    authorization: str = Header(default=""),
    x_auth_token: str = Header(default="", alias="X-Auth-Token"),
    q_token: str = Query(default="", alias="token"),
) -> dict:
    _email_from_request(authorization, x_auth_token, q_token)
    with db() as conn:
        row = conn.execute("SELECT id FROM orders WHERE id = ?", (order_id,)).fetchone()
        if row is None:
            raise HTTPException(status_code=404, detail="Order tidak ditemukan")
        conn.execute(
            "UPDATE orders SET status = ? WHERE id = ?", (body.status, order_id)
        )
    return {"succeeded": True, "data": {"id": order_id, "status": body.status}}


@app.get("/orders/{order_id}")
def get_order(order_id: str) -> dict:
    with db() as conn:
        row = conn.execute("SELECT * FROM orders WHERE id = ?", (order_id,)).fetchone()
    if row is None:
        raise HTTPException(status_code=404, detail="Order tidak ditemukan")
    return {
        "succeeded": True,
        "data": {
            "id": row["id"],
            "product": row["product"],
            "quantity": row["quantity"],
            "status": row["status"],
        },
    }


@app.get("/orders/{order_id}/page", response_class=None)
def order_page(order_id: str):
    from fastapi.responses import HTMLResponse

    with db() as conn:
        row = conn.execute("SELECT * FROM orders WHERE id = ?", (order_id,)).fetchone()
    if row is None:
        raise HTTPException(status_code=404, detail="Order tidak ditemukan")
    html = f"""<!doctype html><html><head><title>Order {row['id']}</title></head>
<body><h1>Status Order</h1>
<p>Order ID: <span data-testid="order-id">{row['id']}</span></p>
<p>Produk: <span data-testid="order-product">{row['product']}</span></p>
<p>Status: <span data-testid="order-status">{row['status']}</span></p>
</body></html>"""
    return HTMLResponse(content=html)


@app.post("/test/reset")
def reset(
    authorization: str = Header(default=""),
    x_auth_token: str = Header(default="", alias="X-Auth-Token"),
    q_token: str = "",
) -> dict:
    _email_from_request(authorization, x_auth_token, q_token)
    with db() as conn:
        deleted = conn.execute("DELETE FROM orders").rowcount
    return {"reset": True, "deleted": deleted}


@app.get("/debug/echo")
def echo(q: str = "") -> dict:
    """Echo query — hanya untuk menguji redaksi nilai URL-encoded."""
    return {"query": q}
