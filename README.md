# FedEx Logistics Performance Analysis - Streamlit Dashboard

## Run locally (VS Code)
1. Dataset ko `data/SCMS_Delivery_History_Dataset.csv` naam se rakho.
2. VS Code terminal mein:
   ```bash
   python -m venv venv
   venv\Scripts\activate          # Mac/Linux: source venv/bin/activate
   pip install -r requirements.txt
   streamlit run app.py
   ```
3. Browser mein http://localhost:8501 khulega.

## Deploy (Streamlit Community Cloud)
1. Folder ko GitHub repo mein push karo (dataset `data/` folder ke saath, ~3 MB hai).
2. https://share.streamlit.io -> New app -> repo select karo -> Main file: `app.py` -> Deploy.

## Structure
- `app.py` - poora dashboard (data cleaning, filters, KPI cards, 20+ charts)
- `.streamlit/config.toml` - theme
- `requirements.txt` - dependencies
