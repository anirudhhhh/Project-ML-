# Credit Default Ensemble Forecaster

A full-stack ML inference dashboard that evaluates credit default risk across 10 trained classification models simultaneously.

## Structure

```
deploy/
├── backend/          # FastAPI inference API
│   ├── main.py
│   └── requirements.txt
├── frontend/         # Vite + React dashboard
│   ├── src/
│   ├── index.html
│   ├── package.json
│   └── vite.config.js
├── models/           # Trained .pkl model files
│   ├── RandomForestClassifier_best.pkl
│   ├── XGBClassifier_best.pkl
│   ├── LGBMClassifier_best.pkl
│   └── ... (10 models)
├── nginx/            # Production reverse proxy config
│   └── default.conf
└── render.yaml       # Render.com deployment blueprint
```

## Local Development

```bash
# Backend
cd backend
python -m venv venv && source venv/bin/activate
pip install -r requirements.txt
uvicorn main:app --port 8000 --reload

# Frontend (separate terminal)
cd frontend
npm install
npm run dev
```

## Deploy to Render

1. Push this `deploy/` folder (or the full repo) to GitHub
2. Go to [Render Dashboard](https://dashboard.render.com/blueprints)
3. Click **New Blueprint Instance**
4. Connect your GitHub repo
5. Render reads `render.yaml` and deploys both services automatically

## Models

Trained on the [UCI Default of Credit Card Clients](https://archive.ics.uci.edu/ml/datasets/default+of+credit+card+clients) dataset. Models include:
- Random Forest, XGBoost, LightGBM, AdaBoost
- Logistic Regression, KNN, Gaussian Naive Bayes
- MLP, Decision Tree, LDA

## Security

- JWT authentication (auto-generated secret on Render)
- CORS origin allowlist
- Nginx security headers (HSTS, CSP, X-Frame-Options)
- Backend-for-Frontend proxy pattern
