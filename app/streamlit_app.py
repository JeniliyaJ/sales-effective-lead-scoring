"""Full-screen animated LeadSort website, hosted in Streamlit.

Needs the FastAPI backend running (see README). The page talks to the API from the browser.
"""
import os

import requests
import streamlit as st
import streamlit.components.v1 as components

API_URL = os.getenv("API_URL", "http://127.0.0.1:8001")                 # used by Streamlit to check the API
BROWSER_API_URL = os.getenv("BROWSER_API_URL", API_URL)                 # used by the browser to call the API

st.set_page_config(page_title="LeadSort | FicZon lead scoring", page_icon="📞",
                   layout="wide", initial_sidebar_state="collapsed")

# Remove every Streamlit chrome element so only the website shows, edge to edge.
st.markdown("""
<style>
header, [data-testid="stHeader"], [data-testid="stToolbar"], [data-testid="stSidebar"],
[data-testid="stSidebarCollapsedControl"], [data-testid="stDecoration"], footer {display:none !important;}
.stApp, [data-testid="stAppViewContainer"] {background:#07131a !important;}
.block-container, [data-testid="stMainBlockContainer"] {padding:0 !important; max-width:100% !important;}
[data-testid="stVerticalBlock"] {gap:0 !important;}
iframe {width:100vw !important; height:100vh !important; border:0 !important; display:block;}
</style>""", unsafe_allow_html=True)

try:
    requests.get(f"{API_URL}/health", timeout=5).raise_for_status()
except Exception:
    st.error(f"Cannot reach the scoring API at {API_URL}. Start it with "
             "`cd api && uvicorn main:app --port 8000`, then refresh this page.")
    st.stop()

html = open(os.path.join(os.path.dirname(__file__), "..", "web", "index.html"), encoding="utf-8").read()
html = html.replace("<head>", f"<head><script>window.API_URL={BROWSER_API_URL!r};</script>", 1)
components.html(html, height=900, scrolling=True)
