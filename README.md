# Patient Admission Management App

A responsive patient admission management app built for a full-stack developer intern task.

## Tech stack

- Frontend: React.js, Vite
- Backend: Python, Flask
- Database: SQLite locally; PostgreSQL when `DATABASE_URL` is configured

## Features

- Add, view, edit, filter, search, and delete patients
- Mark admitted patients as discharged
- Delete confirmation
- Frontend and backend validation
- Responsive mobile, tablet, and desktop UI
- Persistent SQLite storage

## Run locally

### Backend

```powershell
cd backend
py -m venv .venv
.venv\Scripts\activate
py -m pip install -r requirements.txt
py app.py
```

The API runs at `http://127.0.0.1:5000`.

The backend uses a local SQLite database by default. For deployment, set `DATABASE_URL` to a PostgreSQL connection string; the database table is created automatically at startup.

### Frontend

In another terminal:

```powershell
npm install
npm run dev
```

Open the Vite URL shown in the terminal.

To connect the frontend to a deployed backend, set `VITE_API_URL` when building:

```powershell
$env:VITE_API_URL="https://your-backend.example.com"
npm run build
```

## API

- `GET /api/patients`
- `GET /api/patients?search=&ward=&department=&doctor=`
- `POST /api/patients`
- `PUT /api/patients/:id`
- `DELETE /api/patients/:id`
- `PATCH /api/patients/:id/discharge`
- `GET /api/health`
- `GET /api/options`
