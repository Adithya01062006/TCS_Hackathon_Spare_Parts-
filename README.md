# AI-Based Spare Parts Demand and Maintenance Prioritization Planner

An industrial spare parts inventory, demand forecasting, and maintenance prioritization web application built with **React.js + Tailwind CSS**, **Python Flask REST API + SQLAlchemy**, **MySQL**, and **Scikit-learn**.

---

## Architecture & Tech Stack

- **Frontend:** React 18, Vite, Tailwind CSS, Axios, Recharts, React Router, Lucide Icons
- **Backend:** Python, Flask REST API, Flask-CORS, SQLAlchemy, PyMySQL, PyJWT, Werkzeug, Gunicorn
- **Database:** MySQL 8.0+ (`spare_parts_ai_planner` schema with 8 normalized tables)
- **AI / Machine Learning:** Pandas, NumPy, Scikit-learn (`RandomForestRegressor` & `Ridge` time-series models with MAE, RMSE, and $R^2$ evaluation; explainable maintenance prioritization engine; rule-and-ML grounded recommendation advisor)

---

## Project Structure

```text
Spare_Parts_AI_Planner/
├── frontend/
│   ├── public/
│   │   └── _redirects
│   ├── src/
│   │   ├── assets/
│   │   ├── components/
│   │   ├── pages/
│   │   ├── services/
│   │   └── styles/
│   ├── .env.example
│   ├── package.json
│   └── vite.config.js
├── backend/
│   ├── ai_models/
│   │   ├── demand_forecaster.py
│   │   ├── maintenance_prioritizer.py
│   │   └── recommendation_engine.py
│   ├── config/
│   │   └── settings.py
│   ├── database/
│   │   ├── db.py
│   │   └── seed.py
│   ├── datasets/
│   ├── models/
│   ├── routes/
│   ├── services/
│   ├── tests/
│   ├── app.py
│   ├── .env.example
│   └── requirements.txt
├── database/
│   ├── schema.sql
│   └── seed_data.sql
├── render.yaml
├── .gitignore
└── README.md
```

---

## Local Setup Guide

### 1. MySQL Database Initialization

Make sure MySQL 8.0+ is running, then initialize the schema:

```bash
mysql -u root -p < database/schema.sql
```

(Optional SQL-only baseline seed):
```bash
mysql -u root -p < database/seed_data.sql
```

> **Recommended:** Use the Python seeder in step 2 (`python database/seed.py`) after configuring `backend/.env` so it populates all 12 machines, 32 spare parts, 120-day demonstration consumption histories, and runs initial Scikit-learn demand forecasts + maintenance prioritization.

### 2. Backend Setup (Python Flask)

```bash
cd backend
python -m venv venv
# Windows PowerShell:
.\venv\Scripts\Activate.ps1
# macOS/Linux:
# source venv/bin/activate

pip install -r requirements.txt
cp .env.example .env
```

Edit `backend/.env` with your MySQL credentials:
```env
FLASK_ENV=development
SECRET_KEY=change-this-to-a-long-random-string
JWT_SECRET_KEY=change-this-to-another-long-random-string
CORS_ORIGINS=http://localhost:5173
DB_HOST=127.0.0.1
DB_PORT=3306
DB_USER=root
DB_PASSWORD=your_mysql_password
DB_NAME=spare_parts_ai_planner
```

Seed the database and run the Flask server:
```bash
python database/seed.py --force
python app.py
```

The API will be available at `http://localhost:5000` with health check at `http://localhost:5000/api/health`.

**Demo Login Credentials (seeded by `seed.py`):**
- Engineer: `engineer@plantai.demo` / `Engineer@123`
- Admin: `admin@plantai.demo` / `Admin@123`
- Inventory Manager: `inventory@plantai.demo` / `Inventory@123`

### 3. Frontend Setup (React)

```bash
cd frontend
cp .env.example .env
npm install
npm run dev
```

Open `http://localhost:5173` in your browser.

---

## AI / ML Module Notes

1. **Demand Prediction (`ai_models/demand_forecaster.py`):**
   - Engineers calendar cyclical features, lag features (`lag_1`, `lag_7`, `lag_14`), rolling averages/volatility, and operational signals (`machine_operating_hours`, `maintenance_events_count`).
   - Evaluates `RandomForestRegressor` and `Ridge` regression on a chronological validation split using MAE, RMSE, and $R^2$, selects the lower-RMSE model, and generates 7, 30, and 90-day forecasts with suggested reorder quantities.
   - Explicitly flags whether forecasts are derived from `demonstration_data` vs. `validated_production_data`.
2. **Maintenance Prioritization (`ai_models/maintenance_prioritizer.py`):**
   - Scores machines (`0-100`) into `Critical`, `High`, `Medium`, or `Low` using service-interval utilization, reported condition, operational state, overdue tasks, and 180-day breakdown records, producing plain-English explanations for every score.
   - Includes a transparent data-sufficiency notice stating that exact mechanical failure prediction requires continuous sensor telemetry and larger failure histories.

---

## Production Deployment (GitHub + Render + Managed MySQL)

### 1. Managed MySQL Database
Provision a managed MySQL 8.0 instance (e.g., **Aiven for MySQL**, **Railway MySQL**, **AWS RDS**, or **DigitalOcean Managed MySQL**) with a publicly accessible host/port and SSL enabled.
- Run `database/schema.sql` against the managed database.
- Set `DATABASE_URL=mysql+pymysql://<user>:<password>@<host>:<port>/spare_parts_ai_planner?charset=utf8mb4` (and `DB_SSL_CA` if your provider requires a CA certificate).
- Optionally run `python backend/database/seed.py` once against the managed DB to load demonstration data.

### 2. Deploy Backend on Render (Web Service)
- Push this repository to GitHub.
- On Render, click **New + -> Web Service** and select your GitHub repository (or use `render.yaml` Blueprint).
- **Root Directory:** `backend`
- **Build Command:** `pip install -r requirements.txt`
- **Start Command:** `gunicorn app:app --bind 0.0.0.0:$PORT --workers 2 --timeout 120`
- **Health Check Path:** `/api/health`
- **Environment Variables:**
  - `FLASK_ENV=production`
  - `SECRET_KEY` (generated secret)
  - `JWT_SECRET_KEY` (generated secret)
  - `DATABASE_URL` (your managed MySQL URI)
  - `CORS_ORIGINS=https://<your-frontend-render-url>.onrender.com`

### 3. Deploy Frontend on Render (Static Site)
- On Render, click **New + -> Static Site** and select the same GitHub repository.
- **Root Directory:** `frontend`
- **Build Command:** `npm install && npm run build`
- **Publish Directory:** `dist`
- **Environment Variables:**
  - `VITE_API_BASE_URL=https://<your-backend-render-url>.onrender.com/api`
- `frontend/public/_redirects` handles SPA client-side routing rewrites (`/* /index.html 200`).
