# Smart Hospital Queue Management System

Full-stack hospital queue platform built with FastAPI, PostgreSQL, SQLAlchemy, JWT auth, WebSockets, and a React + Vite frontend.

## Included

- Patient registration/login with JWT
- Appointment booking with hospital, department, doctor, token number, QR check-in, and emergency priority
- Doctor queue dashboard with next, skip, delay, complete, and patient history
- Admin panel for hospitals, departments, doctors, live queues, and daily analytics
- Real-time queue updates over WebSockets
- Notification persistence with email/SMS hooks
- Dockerized deployment setup for PostgreSQL + backend + frontend
- Pytest coverage for auth and emergency-priority queue ordering

## Single Command Run

From the project root, run:

`python run.py`

This command:

- builds the React frontend
- starts FastAPI on `http://localhost:8000`
- serves the frontend and API from the same app

Open `http://localhost:8000` after the script starts and keep the terminal window open. Do not use `http://0.0.0.0:8000` in the browser.

## Separate Local Run

### Backend

1. `cd backend`
2. Create `.env` from `.env.example`
3. Install dependencies: `pip install -r requirements.txt`
4. Start API: `uvicorn app.main:app --reload`

### Frontend

1. `cd frontend`
2. Create `.env` from `.env.example`
3. Install dependencies: `npm install`
4. Start app: `npm run dev`

Frontend runs on `http://localhost:5173` and backend on `http://localhost:8000` in split development mode.

## Docker Run

1. From repo root: `docker compose up --build`
2. Frontend: `http://localhost:3000`
3. Backend docs: `http://localhost:8000/docs`

## Demo Credentials

- Demo hospital seeded in DB: `CityCare Demo Hospital`
- Admin: `admin@citycare.health` / `Admin@12345`
- Doctor: `dr.arya@citycare.health` / `Doctor@123`
- Doctor: `dr.mehta@citycare.health` / `Doctor@123`

## Tests

From `backend/` run:

`pytest`

## Deployment Targets

- Backend: Render, Railway, AWS ECS/App Runner, or any Docker-capable platform
- Frontend: Vercel, Netlify, or Docker/Nginx
- Database: PostgreSQL (managed or self-hosted)

## Architecture Notes

- Multi-hospital aware data model
- RBAC enforced with patient/doctor/admin roles
- ETA prediction uses recent consultation durations plus emergency load weighting
- Queue updates fan out to hospital, department, and doctor websocket channels
- Notification service stores in-app alerts and can optionally forward email/SMS when configured

## Render Deploy

This repo now includes `render.yaml` plus a root `Dockerfile` so Render can deploy the full app as one web service with a managed PostgreSQL database. The Blueprint is set to Render's `free` plan for both the web service and database.

1. Push this repo to GitHub or GitLab.
2. In Render, choose `New +` -> `Blueprint`.
3. Select this repository and keep `render.yaml` at the repo root.
4. Let Render create:
   - the `smart-hospital-queue` web service
   - the `smart-hospital-queue-db` PostgreSQL database
5. Open the generated Render URL after the first deploy finishes.

Notes:

- FastAPI serves the built React frontend, so Render only needs one web service.
- The app now auto-normalizes Render database URLs like `postgresql://...` into SQLAlchemy's `postgresql+psycopg://...` format.
- Render health checks use `/healthz`.
- Demo seed data stays enabled by default so you can log in right away after deploy.

Demo credentials after Render deploy:

- Admin: `admin@citycare.health` / `Admin@12345`
- Doctor: `dr.arya@citycare.health` / `Doctor@123`
- Doctor: `dr.mehta@citycare.health` / `Doctor@123`
