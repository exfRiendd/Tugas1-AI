"""Helper koneksi PostgreSQL dan konversi nilai ke JSON."""

import os
from datetime import date, datetime
from decimal import Decimal

import psycopg
from dotenv import load_dotenv
from psycopg.rows import dict_row

load_dotenv()


def get_connection() -> psycopg.Connection:
    """Buka koneksi baru. Baris hasil query berbentuk dict."""
    url = os.getenv("DATABASE_URL")
    if not url:
        raise RuntimeError("DATABASE_URL belum diisi di file .env")
    return psycopg.connect(url, row_factory=dict_row)


def to_jsonable(value):
    """Ubah datetime/Decimal (rekursif) menjadi tipe yang aman untuk JSON."""
    if isinstance(value, (datetime, date)):
        return value.isoformat()
    if isinstance(value, Decimal):
        return float(value)
    if isinstance(value, dict):
        return {k: to_jsonable(v) for k, v in value.items()}
    if isinstance(value, (list, tuple)):
        return [to_jsonable(v) for v in value]
    return value