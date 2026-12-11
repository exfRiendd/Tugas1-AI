"""Membuat skema/tabel dan mengisi data cuaca contoh (idempotent)."""

import math
import random
from datetime import datetime

from db import get_connection

STATION = "WS-LOKAL-01"
JUMLAH_JAM = 24
ARAH_ANGIN = ["Utara", "Timur Laut", "Timur", "Tenggara",
              "Selatan", "Barat Daya", "Barat", "Barat Laut"]

DDL = """
CREATE SCHEMA IF NOT EXISTS cuaca;

CREATE TABLE IF NOT EXISTS cuaca.weather_readings (
    id              SERIAL PRIMARY KEY,
    sample_key      TEXT UNIQUE NOT NULL,
    station         TEXT NOT NULL,
    recorded_at     TIMESTAMPTZ NOT NULL,
    temperature_c   NUMERIC(4, 1) NOT NULL,
    humidity_pct    NUMERIC(4, 1) NOT NULL,
    pressure_hpa    NUMERIC(6, 1) NOT NULL,
    wind_speed_kmh  NUMERIC(4, 1) NOT NULL,
    wind_direction  TEXT NOT NULL,
    rainfall_mm     NUMERIC(4, 1) NOT NULL DEFAULT 0
);

CREATE INDEX IF NOT EXISTS idx_weather_recorded_at
    ON cuaca.weather_readings (recorded_at DESC);
"""

UPSERT = """
INSERT INTO cuaca.weather_readings
    (sample_key, station, recorded_at, temperature_c, humidity_pct,
     pressure_hpa, wind_speed_kmh, wind_direction, rainfall_mm)
VALUES
    (%(sample_key)s, %(station)s,
     date_trunc('hour', now()) - make_interval(hours => %(hours_ago)s),
     %(temperature_c)s, %(humidity_pct)s, %(pressure_hpa)s,
     %(wind_speed_kmh)s, %(wind_direction)s, %(rainfall_mm)s)
ON CONFLICT (sample_key) DO UPDATE SET
    station        = EXCLUDED.station,
    recorded_at    = EXCLUDED.recorded_at,
    temperature_c  = EXCLUDED.temperature_c,
    humidity_pct   = EXCLUDED.humidity_pct,
    pressure_hpa   = EXCLUDED.pressure_hpa,
    wind_speed_kmh = EXCLUDED.wind_speed_kmh,
    wind_direction = EXCLUDED.wind_direction,
    rainfall_mm    = EXCLUDED.rainfall_mm;
"""


def build_rows() -> list[dict]:
    """Data dummy deterministik: suhu naik siang hari, hujan sore hari."""
    rng = random.Random(42)
    jam_sekarang = datetime.now().hour
    rows = []
    for hours_ago in range(JUMLAH_JAM - 1, -1, -1):  # paling lama -> terbaru
        jam = (jam_sekarang - hours_ago) % 24
        suhu = 28.5 + 4.5 * \
            math.sin(math.pi * (jam - 8) / 12) + rng.uniform(-0.4, 0.4)
        lembap = 80 - (suhu - 28.5) * 3.5 + rng.uniform(-2, 2)
        tekanan = 1010 + 2 * \
            math.sin(math.pi * (jam - 4) / 12) + rng.uniform(-0.3, 0.3)
        angin = 6 + 8 * \
            max(0.0, math.sin(math.pi * (jam - 9) / 12)) + rng.uniform(0, 3)
        hujan = 0.0
        if jam in (15, 16, 17) and rng.random() < 0.7:
            hujan = round(rng.uniform(0.5, 6.0), 1)
            lembap = min(95.0, lembap + 8)
        rows.append(
            {
                "sample_key": f"sample-{JUMLAH_JAM - 1 - hours_ago:02d}",
                "station": STATION,
                "hours_ago": hours_ago,
                "temperature_c": round(suhu, 1),
                "humidity_pct": round(lembap, 1),
                "pressure_hpa": round(tekanan, 1),
                "wind_speed_kmh": round(angin, 1),
                "wind_direction": ARAH_ANGIN[rng.randrange(len(ARAH_ANGIN))],
                "rainfall_mm": hujan,
            }
        )
    return rows


def main() -> None:
    rows = build_rows()
    with get_connection() as conn:
        conn.execute(DDL)
        with conn.cursor() as cur:
            cur.executemany(UPSERT, rows)
        total = conn.execute(
            "SELECT count(*) AS n FROM cuaca.weather_readings").fetchone()["n"]
    print(f"Seeder selesai. Total baris di cuaca.weather_readings: {total}")


if __name__ == "__main__":
    main()
