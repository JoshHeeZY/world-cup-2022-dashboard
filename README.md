# ⚽ World Cup 2022 Shot Dashboard

A Streamlit dashboard for exploring shots in every match of the 2022 FIFA World Cup,
using free [StatsBomb Open Data](https://github.com/statsbomb/open-data).

Pick a match to see:
- a team summary (shots, goals, expected goals)
- a chart comparing shots and xG
- a table of every shot

## Run it locally

```bash
python -m venv .venv
source .venv/bin/activate      # Windows: .venv\Scripts\activate
pip install -r requirements.txt
streamlit run app.py
```

Then open http://localhost:8501.

## Roadmap

- [x] Step 0: Streamlit dashboard
- [ ] Phase 1: Docker (package the app)
- [ ] Phase 2: GitHub Actions (automatic tests and builds)
- [ ] Phase 3: Terraform + AWS (deploy to the cloud)
- [ ] Phase 4: Kubernetes (keep it running, refresh data nightly)

## Data

Data provided by StatsBomb under their open data licence.
