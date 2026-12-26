"""Feature engineering for the lead scoring model.

Identical to the notebook so that training and serving never drift apart.
"""
import pandas as pd

FEATURES = ["Product_ID", "Source_Group", "Sales_Agent", "Location",
            "Delivery_Mode", "Mobile_Group", "Email_Group", "Hour_Band", "Is_Weekend"]


def source_group(s: str) -> str:
    s_low = s.lower()
    if s == "Unknown": return "Unknown"
    if s == "Call": return "Call"
    if s == "Website": return "Website"
    if s == "US Website": return "US Website"
    if s == "Live Chat-Direct": return "Live Chat - Direct"
    if any(k in s_low for k in ["ppc", "cpc", "google ads", "adwords"]): return "Live Chat - Paid ads"
    if "justdial" in s_low.replace(" ", ""): return "Just Dial"
    if s.startswith("Live Chat"): return "Live Chat - Organic/Other"
    if s in ["Customer Referral", "Existing Client", "Existing Customer",
             "By Recommendation", "Personal Contact"]: return "Referral / Existing customer"
    if "campaign" in s_low or "e-mail" in s_low: return "Campaigns / E-mail"
    return "Other"


def mobile_group(m: str) -> str:
    if m == "": return "Not provided"
    if m == "XXXXXXX": return "Short / masked"
    first = m[0]
    if first == "+": return "International (+)"
    if first == "0": return "Starts with 0"
    return f"Starts with {first}" if first in "6789" else "Other pattern"


def email_group(e: str) -> str:
    if "#VALUE" in e or "@" not in e: return "Not provided"
    d = e.split("@")[-1].lower()
    if "gmail" in d: return "Gmail"
    if "ahoo" in d or "ymail" in d: return "Yahoo"
    if any(k in d for k in ["otmail", "outlook", "live"]): return "Microsoft"
    return "Other provider"


def hour_band(hour: int) -> str:
    if hour <= 5: return "Night (0-5)"
    if hour <= 11: return "Morning (6-11)"
    if hour <= 17: return "Afternoon (12-17)"
    return "Evening (18-23)"


def build_row(product_id, source, sales_agent, location, delivery_mode,
              mobile, email, hour, is_weekend) -> dict:
    """Raw lead fields -> the 9 model features."""
    clean = lambda v: (str(v).strip() if v not in (None, "") else "Unknown")
    return {
        "Product_ID": clean(product_id),
        "Source_Group": source_group(clean(source)),
        "Sales_Agent": clean(sales_agent),
        "Location": clean(location),
        "Delivery_Mode": clean(delivery_mode),
        "Mobile_Group": mobile_group((mobile or "").strip()),
        "Email_Group": email_group((email or "").strip()),
        "Hour_Band": hour_band(int(hour)),
        "Is_Weekend": int(bool(is_weekend)),
    }


def queue_for(score: float, thr_hot: float, thr_warm: float) -> str:
    if score >= thr_hot: return "Hot"
    if score >= thr_warm: return "Warm"
    return "Cold"
