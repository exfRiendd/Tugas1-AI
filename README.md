# Asisten Stasiun Cuaca Lokal (MCP + PostgreSQL + Groq)

Proyek akhir Sistem AI (jalur MCP). Aplikasi chat yang menjawab pertanyaan tentang
kondisi cuaca dari stasiun cuaca lokal. Data dibaca dari PostgreSQL melalui tool MCP,
lalu dijelaskan oleh LLM (Groq `openai/gpt-oss-120b`).

## Masalah yang dipilih

Pengguna ingin tahu kondisi cuaca terbaru dan tren sederhananya (suhu, kelembapan,
tekanan, angin, hujan) tanpa membuka database secara manual.

## Arsitektur

Streamlit -> mcp_chat.py (OpenAI SDK + FastMCP Client) -> Groq -> tool MCP
-> mcp_server.py (FastMCP, SSE) -> db.py -> PostgreSQL (`cuaca.weather_readings`)

Tool MCP: `list_tables`, `get_latest_reading`, `get_data_summary(hours)`.

## Prasyarat

Python 3.13, uv, PostgreSQL lokal, psql, API key Groq.

## Setup

1. Clone repo, masuk ke foldernya.
2. `uv sync`
3. Buat role dan database:
   ```sql
   CREATE ROLE cuacademo LOGIN PASSWORD 'cuaca123';
   CREATE DATABASE stasiun_cuaca_demo OWNER cuacademo;
   ```
4. `cp .env.example .env`, lalu isi `LLM_API_KEY` dengan API key Groq.
5. Isi data contoh: `uv run python seed_db.py`

## Menjalankan

Terminal 1: `uv run python mcp_server.py`
Terminal 2: `uv run streamlit run streamlit_app.py`

## Contoh pertanyaan

- Bagaimana kondisi cuaca terbaru?
- Rangkum data cuaca 12 jam terakhir.
- Apakah suhu 6 jam terakhir naik atau turun?
- (tidak tersedia) Berapa kadar PM2.5 hari ini?
- (di luar topik) Berikan resep nasi goreng.

## Skenario demo

1. Pertanyaan normal + bukti tool MCP (expander di UI).
2. Informasi tidak tersedia (data kosong / kolom tidak ada) -> AI mengakui, tidak mengarang.
3. Out-of-scope / input tidak valid -> AI menolak dengan sopan.

## Catatan keamanan

`.env` tidak di-commit. Kredensial database di `.env.example` hanya untuk latihan lokal.
