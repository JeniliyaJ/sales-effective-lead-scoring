# FicZon Lead Scoring App (FastAPI + Streamlit)

Scores leads as Hot / Warm / Cold using the HistGradientBoosting model from the Sales Effectiveness project.

## Run
```bash
pip install -r requirements.txt
# terminal 1
cd api && uvicorn main:app --port 8001
# terminal 2 (from project root)
streamlit run app/streamlit_app.py
```
Run both servers, then open http://localhost:8501 . Streamlit shows only the full-screen animated website. The old multi-page Streamlit app is kept as app/streamlit_classic.py. If the API is not on localhost set API_URL (Streamlit server) and BROWSER_API_URL (address your browser uses).
Set `API_URL` if the API runs elsewhere. Use the same scikit-learn version (1.9.1) the model was saved with.

## Endpoints
- GET /health
- GET /metadata
- POST /predict (single lead, JSON)
- POST /predict/csv (raw FicZon CSV upload)
