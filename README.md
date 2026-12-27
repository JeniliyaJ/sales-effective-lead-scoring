# FicZon Lead Scoring App (FastAPI + Streamlit)

🚀 **Live App:**  https://sales-effective-lead-scoring-1.onrender.com

Scores sales leads as **Hot / Warm / Cold** using the `HistGradientBoosting` machine learning model built for the **Sales Effectiveness** project.

---

## Project Overview

This project combines a **FastAPI** backend for serving real-time predictions with an interactive **Streamlit** frontend for scoring leads and visualizing results.

- **Model:** HistGradientBoosting Classifier
- **Lead Categories:** Hot / Warm / Cold
- **Backend:** FastAPI + Uvicorn
- **Frontend:** Streamlit (full-screen animated web app + classic multi-page version)

---

## Project Structure

```text
sales-effective-lead-scoring/
├── api/
│   └── main.py                  # FastAPI backend server
├── app/
│   ├── streamlit_app.py         # Main full-screen animated Streamlit app
│   └── streamlit_classic.py     # Classic multi-page Streamlit app
├── sales_effectiveness_raw.csv  # Raw dataset
├── sample_leads.csv             # Sample leads for testing
├── requirements.txt             # Python dependencies
└── README.md
