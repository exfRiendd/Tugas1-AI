"""UI chat Streamlit untuk Asisten Stasiun Cuaca Lokal."""

import asyncio
import json

import streamlit as st

from mcp_chat import DEFAULT_MCP_URL, ask

st.set_page_config(page_title="Asisten Stasiun Cuaca Lokal", page_icon="🌦️")
st.title("🌦️ Asisten Stasiun Cuaca Lokal")
st.caption("Tanya kondisi cuaca terbaru dan tren sederhana. Data diambil lewat tool MCP dari PostgreSQL.")

with st.sidebar:
    st.header("Pengaturan")
    mcp_url = st.text_input("Endpoint MCP (SSE)", value=DEFAULT_MCP_URL)
    if st.button("Hapus riwayat chat"):
        st.session_state.messages = []
        st.rerun()
    st.markdown("**Contoh pertanyaan**")
    st.markdown(
        "- Tabel apa saja yang tersedia?\n"
        "- Bagaimana kondisi cuaca terbaru?\n"
        "- Rangkum data cuaca 12 jam terakhir.\n"
        "- Apakah suhu 6 jam terakhir naik atau turun?"
    )

if "messages" not in st.session_state:
    st.session_state.messages = []


def render_tools(tools: list[dict]) -> None:
    with st.expander(f"Bukti: tool MCP yang dipanggil ({len(tools)})"):
        for t in tools:
            st.markdown(f"**`{t['tool']}`**")
            st.json(t["arguments"])
            try:
                st.json(json.loads(t["result"]))
            except (json.JSONDecodeError, TypeError):
                st.code(t["result"])


for m in st.session_state.messages:
    with st.chat_message(m["role"]):
        st.markdown(m["content"])
        if m.get("tools"):
            render_tools(m["tools"])

prompt = st.chat_input("Tanyakan sesuatu tentang cuaca...")

if prompt and prompt.strip():
    history = [{"role": m["role"], "content": m["content"]}
               for m in st.session_state.messages]
    st.session_state.messages.append({"role": "user", "content": prompt})
    with st.chat_message("user"):
        st.markdown(prompt)

    with st.chat_message("assistant"):
        with st.spinner("Mengambil data..."):
            try:
                answer, tools = asyncio.run(ask(prompt, history, mcp_url))
            except Exception as exc:
                answer, tools = (
                    f"Terjadi kesalahan: `{exc}`\n\n"
                    "Periksa: (1) `LLM_API_KEY` di `.env`, (2) server MCP sudah berjalan, "
                    "(3) endpoint MCP di sidebar, (4) koneksi PostgreSQL.",
                    [],
                )
        st.markdown(answer)
        if tools:
            render_tools(tools)

    st.session_state.messages.append(
        {"role": "assistant", "content": answer, "tools": tools})
