"""Makhzani mobile sync backend.

Tiny read-mostly API: the desktop app pushes a full snapshot of its data
(POST /api/sync) whenever it has internet, and the mobile app reads from
that snapshot (GET endpoints). No two-way editing in this first version —
the desktop's local SQLite database stays the single source of truth.

Each shop is identified by its own API key (generated once in the desktop
app's Settings and entered once in the mobile app) — there is no separate
user/password login, this is meant for one shop owner controlling their own
data remotely, not a multi-tenant SaaS with per-employee accounts.
"""
import json
import sqlite3
from datetime import datetime, timezone
from pathlib import Path
from typing import Optional

from fastapi import FastAPI, Header, HTTPException
from pydantic import BaseModel

DB_PATH = Path(__file__).parent / "sync_store.db"

app = FastAPI(title="Makhzani Sync API")


def get_connection():
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    return conn


def init_db():
    conn = get_connection()
    conn.execute(
        """
        CREATE TABLE IF NOT EXISTS snapshots (
            api_key TEXT PRIMARY KEY,
            snapshot_json TEXT NOT NULL,
            updated_at TEXT NOT NULL
        )
        """
    )
    conn.commit()
    conn.close()


init_db()


def _load_snapshot(api_key: str) -> dict:
    conn = get_connection()
    row = conn.execute(
        "SELECT snapshot_json, updated_at FROM snapshots WHERE api_key=?", (api_key,)
    ).fetchone()
    conn.close()
    if not row:
        raise HTTPException(status_code=404, detail="No data synced yet for this shop.")
    data = json.loads(row["snapshot_json"])
    data["_synced_at"] = row["updated_at"]
    return data


def _require_key(x_api_key: Optional[str]) -> str:
    if not x_api_key:
        raise HTTPException(status_code=401, detail="Missing X-API-Key header.")
    return x_api_key


class SyncPayload(BaseModel):
    company_name: str = ""
    dashboard: dict = {}
    products: list = []
    clients: list = []
    low_stock: list = []
    caisse_today: dict = {}


@app.post("/api/sync")
def push_sync(payload: SyncPayload, x_api_key: Optional[str] = Header(None)):
    api_key = _require_key(x_api_key)
    conn = get_connection()
    snapshot_json = payload.model_dump_json()
    updated_at = datetime.now(timezone.utc).isoformat(timespec="seconds")
    conn.execute(
        "INSERT INTO snapshots (api_key, snapshot_json, updated_at) VALUES (?, ?, ?) "
        "ON CONFLICT(api_key) DO UPDATE SET snapshot_json=excluded.snapshot_json, "
        "updated_at=excluded.updated_at",
        (api_key, snapshot_json, updated_at),
    )
    conn.commit()
    conn.close()
    return {"status": "ok", "synced_at": updated_at}


@app.get("/api/dashboard")
def get_dashboard(x_api_key: Optional[str] = Header(None)):
    api_key = _require_key(x_api_key)
    data = _load_snapshot(api_key)
    return {
        "company_name": data.get("company_name", ""),
        "dashboard": data.get("dashboard", {}),
        "synced_at": data.get("_synced_at"),
    }


@app.get("/api/products")
def get_products(search: str = "", x_api_key: Optional[str] = Header(None)):
    api_key = _require_key(x_api_key)
    data = _load_snapshot(api_key)
    products = data.get("products", [])
    if search:
        needle = search.lower()
        products = [
            p for p in products
            if needle in (p.get("designation", "") or "").lower()
            or needle in (p.get("reference", "") or "").lower()
            or needle in (p.get("barcode", "") or "").lower()
            or needle in (p.get("supplier_name", "") or "").lower()
        ]
    return {"products": products, "synced_at": data.get("_synced_at")}


@app.get("/api/clients")
def get_clients(search: str = "", x_api_key: Optional[str] = Header(None)):
    api_key = _require_key(x_api_key)
    data = _load_snapshot(api_key)
    clients = data.get("clients", [])
    if search:
        needle = search.lower()
        clients = [c for c in clients if needle in (c.get("name", "") or "").lower()]
    return {"clients": clients, "synced_at": data.get("_synced_at")}


@app.get("/api/clients/{client_id}/statement")
def get_client_statement(client_id: int, x_api_key: Optional[str] = Header(None)):
    api_key = _require_key(x_api_key)
    data = _load_snapshot(api_key)
    for client in data.get("clients", []):
        if client.get("id") == client_id:
            return {
                "client": client,
                "statement": client.get("statement", []),
                "synced_at": data.get("_synced_at"),
            }
    raise HTTPException(status_code=404, detail="Client not found in last synced snapshot.")


@app.get("/api/low-stock")
def get_low_stock(x_api_key: Optional[str] = Header(None)):
    api_key = _require_key(x_api_key)
    data = _load_snapshot(api_key)
    return {"low_stock": data.get("low_stock", []), "synced_at": data.get("_synced_at")}


@app.get("/api/caisse-today")
def get_caisse_today(x_api_key: Optional[str] = Header(None)):
    api_key = _require_key(x_api_key)
    data = _load_snapshot(api_key)
    return {"caisse": data.get("caisse_today", {}), "synced_at": data.get("_synced_at")}


@app.get("/")
def health():
    return {"status": "Makhzani Sync API running"}
