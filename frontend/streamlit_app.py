from __future__ import annotations

import os

import requests
import streamlit as st

API_URL = os.getenv("DOCUQA_API_URL", "http://localhost:3000")
FALLBACK = "I could not find this in the document"

st.set_page_config(page_title="DocuQA // Archive Signal", page_icon="◈", layout="wide")
st.markdown("""
<style>
@import url('https://fonts.googleapis.com/css2?family=Space+Grotesk:wght@400;500;600;700&family=IBM+Plex+Mono:wght@400;500&display=swap');
:root { --ink:#101820; --panel:#17242e; --teal:#00A6A6; --amber:#F2B84B; --muted:#9db0bb; }
.stApp { background:var(--ink); color:#edf4f5; font-family:'Space Grotesk',sans-serif; }
.block-container { max-width:1200px; padding-top:3rem; }
.signal { color:var(--teal); font-family:'IBM Plex Mono',monospace; letter-spacing:.12em; font-size:.75rem; }
.hero h1 { font-size:3.2rem; line-height:1; margin:.35rem 0 .75rem; }
.hero p { color:var(--muted); max-width:670px; font-size:1.05rem; }
section[data-testid='stSidebar'] { background:#0c141a; border-right:1px solid #263743; }
.stButton>button { background:var(--teal); color:#071113; border:0; font-weight:700; }
.trace { color:var(--amber); font-family:'IBM Plex Mono',monospace; font-size:.72rem; text-transform:uppercase; letter-spacing:.08em; }
.evidence { background:var(--panel); border:1px solid #29424d; border-left:3px solid var(--teal); padding:1rem; margin:.6rem 0; border-radius:4px; }
.cite { color:var(--amber); font-family:'IBM Plex Mono',monospace; font-size:.8rem; }
</style>
""", unsafe_allow_html=True)

st.sidebar.markdown('<div class="signal">DOCUQA // ARCHIVE SIGNAL</div>', unsafe_allow_html=True)
st.sidebar.caption("Grounded answers. Visible provenance.")
try:
    health = requests.get(f"{API_URL}/health", timeout=4).json()
    st.sidebar.success(f"API online · {health.get('vector_store', 'ready')}")
except requests.RequestException:
    st.sidebar.error("API offline")

st.markdown('<div class="hero"><div class="signal">RESEARCH CONSOLE / PDF RAG</div><h1>Ask the archive.</h1><p>Upload source material, ask a precise question, and inspect the exact pages that shaped the answer.</p></div>', unsafe_allow_html=True)

left, right = st.columns([1, 1.35], gap="large")
with left:
    st.markdown('<div class="trace">01 / ingest source material</div>', unsafe_allow_html=True)
    files = st.file_uploader("PDF documents", type=["pdf"], accept_multiple_files=True, help="PDF only · 20 MB per file")
    if st.button("Index selected PDFs", use_container_width=True, disabled=not files):
        payload = [("files", (file.name, file.getvalue(), "application/pdf")) for file in files]
        with st.spinner("Extracting pages and building the index..."):
            response = requests.post(f"{API_URL}/documents", files=payload, timeout=120)
        if response.ok:
            data = response.json()
            st.success(f"Indexed {data['pages_read']} pages / {data['chunks_added']} chunks")
        else:
            st.error(response.json().get("detail", "Indexing failed"))
    try:
        docs = requests.get(f"{API_URL}/documents", timeout=4).json()
        st.markdown('<div class="trace">indexed documents</div>', unsafe_allow_html=True)
        for item in docs.get("documents", []):
            st.markdown(f"**{item['document']}**  ·  {item['pages']} pages  ·  {item['chunks']} chunks")
    except requests.RequestException:
        st.caption("Index status unavailable")

with right:
    st.markdown('<div class="trace">02 / interrogate the archive</div>', unsafe_allow_html=True)
    question = st.text_area("Question", placeholder="What is the main conclusion on page 4?", height=120, label_visibility="collapsed")
    ask = st.button("Retrieve evidence and answer", type="primary", use_container_width=True, disabled=len(question.strip()) < 3)
    if ask:
        with st.spinner("Retrieving evidence..."):
            response = requests.post(f"{API_URL}/query", json={"question": question}, timeout=120)
        if response.ok:
            result = response.json()
            st.markdown('<div class="trace">answer / grounded response</div>', unsafe_allow_html=True)
            if result["answer"] == FALLBACK:
                st.warning(FALLBACK)
            else:
                st.markdown(f"### {result['answer']}")
                st.caption(f"Answer provider: {result['provider']}")
                if result["citations"]:
                    st.markdown(" ".join(f"`{item['document']} · p.{item['page']}`" for item in result["citations"]))
            st.markdown('<div class="trace">retrieval trace / inspector</div>', unsafe_allow_html=True)
            for index, chunk in enumerate(result["retrieved_chunks"], start=1):
                with st.expander(f"#{index}  {chunk['document']} · page {chunk['page']} · relevance {chunk['score']:.2f}"):
                    st.markdown(f'<div class="evidence"><div class="cite">{chunk["document"]} / PAGE {chunk["page"]} / SCORE {chunk["score"]:.2f}</div><p>{chunk["text"]}</p></div>', unsafe_allow_html=True)
        else:
            st.error(response.json().get("detail", "Query failed"))
