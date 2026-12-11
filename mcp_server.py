"""Server MCP stasiun cuaca lokal (FastMCP, transport SSE)."""

from db import get_connection, to_jsonable
from fastmcp import FastMCP

mcp = FastMCP("Stasiun Cuaca Lokal")

SCHEMA = "cuaca"
TABLE = "cuaca.weather_readings"
MAKS_JAM = 168  # 7 hari


def _error(message: str) -> dict:
    return {"status": "error", "message": message}


def _arah(delta: float, ambang: float) -> str:
    if delta > ambang:
        return "naik"
    if delta < -ambang:
        return "turun"
    return "stabil"


@mcp.tool()
def list_tables() -> dict:
    """Tampilkan tabel dan kolom data cuaca yang tersedia di database."""
    try:
        with get_connection() as conn:
            rows = conn.execute(
                """
                SELECT table_name, column_name, data_type
                FROM information_schema.columns
                WHERE table_schema = %s
                ORDER BY table_name, ordinal_position
                """,
                (SCHEMA,),
            ).fetchall()
    except Exception as exc:
        return _error(f"Database tidak dapat diakses: {exc}")

    if not rows:
        return {"status": "empty", "message": "Belum ada tabel. Jalankan seed_db.py terlebih dahulu."}

    tables: dict[str, list[str]] = {}
    for r in rows:
        tables.setdefault(r["table_name"], []).append(
            f'{r["column_name"]} ({r["data_type"]})')
    return {"status": "ok", "schema": SCHEMA, "tables": tables}


@mcp.tool()
def get_latest_reading() -> dict:
    """Ambil pembacaan cuaca terbaru: suhu (C), kelembapan (%), tekanan (hPa),
    kecepatan dan arah angin, serta curah hujan (mm)."""
    try:
        with get_connection() as conn:
            row = conn.execute(
                f"SELECT * FROM {TABLE} ORDER BY recorded_at DESC LIMIT 1"
            ).fetchone()
    except Exception as exc:
        return _error(f"Database tidak dapat diakses: {exc}")

    if row is None:
        return {"status": "empty", "message": "Belum ada data cuaca yang tercatat."}
    return {"status": "ok", "reading": to_jsonable(row)}


@mcp.tool()
def get_data_summary(hours: int = 12) -> dict:
    """Ringkas data cuaca untuk N jam terakhir (1-168): rata-rata, minimum,
    maksimum, total hujan, dan tren suhu/kelembapan/tekanan."""
    if not 1 <= hours <= MAKS_JAM:
        return _error(f"Nilai 'hours' harus antara 1 dan {MAKS_JAM}, bukan {hours}.")

    where = "recorded_at >= now() - make_interval(hours => %s)"
    try:
        with get_connection() as conn:
            agg = conn.execute(
                f"""
                SELECT count(*) AS jumlah,
                       min(recorded_at) AS mulai, max(recorded_at) AS selesai,
                       round(avg(temperature_c), 1) AS suhu_rata2,
                       min(temperature_c) AS suhu_min, max(temperature_c) AS suhu_maks,
                       round(avg(humidity_pct), 1) AS lembap_rata2,
                       round(avg(pressure_hpa), 1) AS tekanan_rata2,
                       max(wind_speed_kmh) AS angin_maks_kmh,
                       coalesce(sum(rainfall_mm), 0) AS hujan_total_mm
                FROM {TABLE} WHERE {where}
                """,
                (hours,),
            ).fetchone()

            if agg["jumlah"] == 0:
                return {
                    "status": "empty",
                    "message": f"Tidak ada data cuaca pada {hours} jam terakhir.",
                }

            awal = conn.execute(
                f"SELECT temperature_c, humidity_pct, pressure_hpa FROM {TABLE} "
                f"WHERE {where} ORDER BY recorded_at ASC LIMIT 1",
                (hours,),
            ).fetchone()
            akhir = conn.execute(
                f"SELECT temperature_c, humidity_pct, pressure_hpa FROM {TABLE} "
                f"WHERE {where} ORDER BY recorded_at DESC LIMIT 1",
                (hours,),
            ).fetchone()
    except Exception as exc:
        return _error(f"Database tidak dapat diakses: {exc}")

    d_suhu = float(akhir["temperature_c"]) - float(awal["temperature_c"])
    d_lembap = float(akhir["humidity_pct"]) - float(awal["humidity_pct"])
    d_tekanan = float(akhir["pressure_hpa"]) - float(awal["pressure_hpa"])

    return {
        "status": "ok",
        "window_hours": hours,
        "summary": to_jsonable(agg),
        "trend": {
            "suhu": {"arah": _arah(d_suhu, 0.5), "perubahan_c": round(d_suhu, 1)},
            "kelembapan": {"arah": _arah(d_lembap, 2.0), "perubahan_pct": round(d_lembap, 1)},
            "tekanan": {"arah": _arah(d_tekanan, 0.5), "perubahan_hpa": round(d_tekanan, 1)},
        },
    }


if __name__ == "__main__":
    mcp.run(transport="sse", host="127.0.0.1", port=8000)
