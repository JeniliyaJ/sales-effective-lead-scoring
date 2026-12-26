"""FastAPI backend: scores FicZon leads as Hot / Warm / Cold."""
import io
import re
import json
from datetime import datetime
from pathlib import Path
from typing import Optional

import joblib
import pandas as pd
from fastapi import FastAPI, File, HTTPException, UploadFile
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, Field, field_validator

try:
    from .features import FEATURES, build_row, queue_for
except ImportError:
    from api.features import FEATURES, build_row, queue_for

ROOT = Path(__file__).resolve().parent.parent
ART = joblib.load(ROOT / "model" / "Lead_Classifier_Model.joblib")
PIPE, THR_HOT, THR_WARM = ART["pipeline"], ART["thr_hot"], ART["thr_cold_cutoff"]
OPTIONS = json.loads((ROOT / "model" / "options.json").read_text())
INFO = json.loads((ROOT / "model" / "model_info.json").read_text())

ACTION = {"Hot": "Call first. High chance of a good lead.",
          "Warm": "Follow up after the Hot queue is done.",
          "Cold": "Low priority. Automated nurture or skip."}

app = FastAPI(title="FicZon Lead Scoring API", version="1.0.0")
app.add_middleware(CORSMiddleware, allow_origins=["*"], allow_methods=["*"], allow_headers=["*"])


class Lead(BaseModel):
    product_id: Optional[str] = None
    source: Optional[str] = None
    sales_agent: Optional[str] = None
    location: Optional[str] = None
    delivery_mode: Optional[str] = None
    mobile: Optional[str] = ""
    email: Optional[str] = ""
    hour: int = Field(10, ge=0, le=23)
    is_weekend: bool = False

    @field_validator("mobile")
    @classmethod
    def _check_mobile(cls, v):
        v = (v or "").strip().replace(" ", "")
        if not PHONE_RE.match(v):
            raise ValueError("Enter a valid mobile number: exactly 10 digits starting with 6, 7, 8 or 9 "
                             "(or an international number like +14155550123).")
        return v

    @field_validator("email")
    @classmethod
    def _check_email(cls, v):
        v = (v or "").strip()
        if not EMAIL_RE.match(v):
            raise ValueError("Enter a valid email address, for example name@gmail.com.")
        return v


PHONE_RE = re.compile(r"^(?:[6-9]\d{9}|\+\d{11,15})$")
EMAIL_RE = re.compile(r"^[A-Za-z0-9._%+-]+@[A-Za-z0-9-]+(?:\.[A-Za-z0-9-]+)*\.[A-Za-z]{2,}$")


def _score(rows: list[dict]) -> list[float]:
    X = pd.DataFrame(rows)[FEATURES]
    return PIPE.predict_proba(X)[:, 1].tolist()


def _result(score: float) -> dict:
    q = queue_for(score, THR_HOT, THR_WARM)
    return {"score": round(score, 4), "queue": q, "action": ACTION[q]}


@app.get("/health")
def health():
    return {"status": "ok", "model": INFO["model_name"]}


@app.get("/metadata")
def metadata():
    return {"options": OPTIONS, "info": INFO,
            "thresholds": {"hot": THR_HOT, "warm": THR_WARM}}


@app.post("/predict")
def predict(lead: Lead):
    row = build_row(lead.product_id, lead.source, lead.sales_agent, lead.location,
                    lead.delivery_mode, lead.mobile, lead.email, lead.hour, lead.is_weekend)
    return {**_result(_score([row])[0]), "features_used": row}


@app.post("/predict/csv")
async def predict_csv(file: UploadFile = File(...)):
    """CSV columns: Created, Product_ID, Source, Mobile, EMAIL, Sales_Agent,
    Location, Delivery_Mode (same as the raw FicZon export)."""
    try:
        df = pd.read_csv(io.BytesIO(await file.read()), dtype=str, keep_default_na=False)
    except Exception:
        raise HTTPException(400, "Could not read the file as CSV.")
    need = ["Created", "Product_ID", "Source", "Mobile", "EMAIL",
            "Sales_Agent", "Location", "Delivery_Mode"]
    missing = [c for c in need if c not in df.columns]
    if missing:
        raise HTTPException(400, f"Missing columns: {', '.join(missing)}")
    if len(df) == 0 or len(df) > 20000:
        raise HTTPException(400, "Upload between 1 and 20,000 leads.")
    created = pd.to_datetime(df["Created"], dayfirst=True, errors="coerce")
    rows = []
    for i, r in df.iterrows():
        ts = created.iloc[i]
        hr = 10 if pd.isna(ts) else int(ts.hour)
        wk = False if pd.isna(ts) else ts.dayofweek >= 5
        rows.append(build_row(r["Product_ID"], r["Source"], r["Sales_Agent"], r["Location"],
                              r["Delivery_Mode"], r["Mobile"], r["EMAIL"], hr, wk))
    scores = _score(rows)
    out = df.copy()
    out["Score"] = [round(s, 4) for s in scores]
    out["Queue"] = [queue_for(s, THR_HOT, THR_WARM) for s in scores]
    out = out.sort_values("Score", ascending=False)
    counts = out["Queue"].value_counts().to_dict()
    return {"n": len(out), "counts": {k: int(counts.get(k, 0)) for k in ("Hot", "Warm", "Cold")},
            "rows": out.to_dict(orient="records")}


WEB = ROOT / "web"


@app.get("/", include_in_schema=False)
def home():
    return FileResponse(WEB / "index.html")


@app.get("/sample_leads.csv", include_in_schema=False)
def sample():
    return FileResponse(ROOT / "sample_leads.csv", filename="sample_leads.csv")
