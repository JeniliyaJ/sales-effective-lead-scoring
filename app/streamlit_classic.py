"""Streamlit front end for the FicZon lead scoring API."""
import os
import re

import pandas as pd
import requests
import streamlit as st

API_URL = os.getenv("API_URL", "http://127.0.0.1:8000")
COLORS = {"Hot": "#C2410C", "Warm": "#B45309", "Cold": "#1D4ED8"}

st.set_page_config(page_title="FicZon Lead Scoring", page_icon="📞", layout="wide")
st.markdown("""
<style>
.block-container {padding-top: 2rem; max-width: 1150px;}
.badge {display:inline-block; padding:.35rem 1rem; border-radius:999px; color:#fff;
        font-weight:700; font-size:1.1rem; letter-spacing:.03em;}
.card {background:#fff; border:1px solid #d5e2de; border-radius:12px; padding:1.1rem 1.3rem;}
.small {color:#4b635d; font-size:.9rem;}
</style>""", unsafe_allow_html=True)


@st.cache_data(ttl=60)
def get_meta():
    r = requests.get(f"{API_URL}/metadata", timeout=10)
    r.raise_for_status()
    return r.json()


try:
    meta = get_meta()
except Exception:
    st.error(f"Cannot reach the scoring API at {API_URL}. Start it with "
             "`uvicorn main:app --port 8000` inside the api folder, then refresh.")
    st.stop()

opt, info, thr = meta["options"], meta["info"], meta["thresholds"]

st.sidebar.title("Lead Scoring")
st.sidebar.caption("FicZon Inc · Sales Effectiveness")
page = st.sidebar.radio("Page", ["Animated website", "Score a lead", "Score a CSV", "About the model"])
st.sidebar.divider()
st.sidebar.caption("API connected ✓")

# ---------------------------------------------------------------- animated site
if page == "Animated website":
    import streamlit.components.v1 as components
    BROWSER_API = os.getenv("BROWSER_API_URL", API_URL)  # URL the browser uses to reach the API
    html = open(os.path.join(os.path.dirname(__file__), "..", "web", "index.html"), encoding="utf-8").read()
    html = html.replace("<head>", f"<head><script>window.API_URL={BROWSER_API!r};</script>", 1)
    components.html(html, height=900, scrolling=True)

# ---------------------------------------------------------------- single lead
elif page == "Score a lead":
    st.title("Score a new lead")
    st.write("Enter the details known when the lead is created. The model puts it in the "
             "Hot, Warm or Cold queue so agents call the best leads first.")
    with st.form("lead"):
        c1, c2, c3 = st.columns(3)
        product = c1.selectbox("Product", opt["Product_ID"])
        source = c2.selectbox("Source", opt["Source"])
        agent = c3.selectbox("Sales agent", opt["Sales_Agent"])
        location = c1.selectbox("Location", opt["Location"])
        mode = c2.selectbox("Delivery mode", opt["Delivery_Mode"])
        hour = c3.slider("Hour lead arrived", 0, 23, 11)
        mobile = c1.text_input("Mobile number", "9841234567")
        email = c2.text_input("Email", "name@gmail.com")
        weekend = c3.checkbox("Arrived on a weekend")
        go = st.form_submit_button("Score this lead", type="primary")
    if go:
        if not re.match(r"^(?:[6-9]\d{9}|\+\d{11,15})$", mobile.strip()):
            st.error("Enter a valid mobile number: 10 digits starting with 6, 7, 8 or 9.")
            st.stop()
        if not re.match(r"^[A-Za-z0-9._%+-]+@[A-Za-z0-9-]+(?:\.[A-Za-z0-9-]+)*\.[A-Za-z]{2,}$", email.strip()):
            st.error("Enter a valid email address, like name@gmail.com.")
            st.stop()
        payload = dict(product_id=product, source=source, sales_agent=agent, location=location,
                       delivery_mode=mode, mobile=mobile, email=email, hour=hour, is_weekend=weekend)
        try:
            res = requests.post(f"{API_URL}/predict", json=payload, timeout=15).json()
        except Exception as e:
            st.error(f"Scoring failed: {e}")
            st.stop()
        q = res["queue"]
        a, b = st.columns([1, 2])
        with a:
            st.markdown(f"<div class='card'><div class='small'>Queue</div>"
                        f"<span class='badge' style='background:{COLORS[q]}'>{q.upper()}</span>"
                        f"<div class='small' style='margin-top:.8rem'>Score</div>"
                        f"<div style='font-size:2rem;font-weight:700'>{res['score']:.0%}</div></div>",
                        unsafe_allow_html=True)
        with b:
            st.markdown(f"<div class='card'><b>What to do:</b> {res['action']}<br><br>"
                        f"<span class='small'>Hot starts at {thr['hot']:.0%} "
                        f"(about {info['tiers']['Hot']['precision']:.0%} of Hot leads turn out good). "
                        f"Warm starts at {thr['warm']:.1%}.</span></div>", unsafe_allow_html=True)
            st.progress(min(res["score"], 1.0))
        with st.expander("Features sent to the model"):
            st.json(res["features_used"])

# ---------------------------------------------------------------- CSV
elif page == "Score a CSV":
    st.title("Score a batch of leads")
    st.write("Upload the raw FicZon export. Required columns: Created, Product_ID, Source, "
             "Mobile, EMAIL, Sales_Agent, Location, Delivery_Mode.")
    try:
        with open(os.path.join(os.path.dirname(__file__), "..", "sample_leads.csv"), "rb") as f:
            st.download_button("Download a sample file", f.read(), "sample_leads.csv", "text/csv")
    except OSError:
        pass
    up = st.file_uploader("CSV file", type="csv")
    if up:
        r = requests.post(f"{API_URL}/predict/csv", files={"file": (up.name, up.getvalue(), "text/csv")}, timeout=120)
        if r.status_code != 200:
            st.error(r.json().get("detail", "Upload failed."))
            st.stop()
        d = r.json()
        m = st.columns(4)
        m[0].metric("Leads scored", f"{d['n']:,}")
        for col, k in zip(m[1:], ("Hot", "Warm", "Cold")):
            col.metric(k, f"{d['counts'][k]:,}", f"{d['counts'][k] / d['n']:.0%} of leads", delta_color="off")
        df = pd.DataFrame(d["rows"])
        st.bar_chart(pd.Series(d["counts"], name="Leads"), color="#0F766E")
        pick = st.multiselect("Show queues", ["Hot", "Warm", "Cold"], default=["Hot", "Warm", "Cold"])
        shown = df[df["Queue"].isin(pick)]
        st.dataframe(shown, use_container_width=True, hide_index=True, height=380)
        st.download_button("Download scored leads", shown.to_csv(index=False).encode(),
                           "scored_leads.csv", "text/csv", type="primary")

# ---------------------------------------------------------------- about
else:
    st.title("About the model")
    st.write(f"**{info['model_name']}** classifier trained on {info['labelled_leads']:,} labelled leads. "
             "A lead is High Potential when it is Converted, Potential or In Progress Positive. "
             "The model is tuned for precision so agents do not waste calls.")
    t = info["tiers"]
    c = st.columns(3)
    c[0].metric("Hot queue precision", f"{t['Hot']['precision']:.0%}", f"{t['Hot']['share_of_leads']:.0%} of leads", delta_color="off")
    c[1].metric("Warm and above recall", f"{t['Warm']['recall']:.0%}", f"{t['Warm']['share_of_leads']:.0%} of leads", delta_color="off")
    c[2].metric("Test ROC-AUC", f"{info['test_roc_auc']:.2f}", f"train-CV gap {info['train_cv_gap']:.3f}", delta_color="off")
    st.subheader("How the queues work")
    st.table(pd.DataFrame({
        "Queue": ["Hot", "Warm", "Cold"],
        "Rule": [f"Score ≥ {thr['hot']:.0%}", f"Score {thr['warm']:.1%} to {thr['hot']:.0%}", f"Score < {thr['warm']:.1%}"],
        "Use": ["Call first", "Follow up next", "Low priority"]}))
    st.subheader("Limitations")
    st.write("- Hot queue finds about 28% of all good leads. It is accurate, not exhaustive.\n"
             "- Sales agent is the strongest feature. If agents are assigned after lead creation, "
             "use the agent-free model (ROC-AUC 0.794).\n"
             "- " + "\n- ".join(info["assumptions"]))
