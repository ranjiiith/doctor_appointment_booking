# MediBook — Hospital Appointment Booking System

A full-stack Hospital Appointment Booking & Clinic Management System built with **Python, Django, JavaScript, HTML, CSS, and SQLite/PostgreSQL**, featuring complete **CRUD operations**, real-time slot conflict checking, printable confirmation slips, and Vercel serverless deployment support.

## Features

- **Full CRUD Operations**
  - **Appointments**: Create (book with live slot availability grid), Read (searchable/filterable list + printable slip), Update (reschedule, edit symptoms/notes, instant AJAX status updates), Delete (confirmation modal/page).
  - **Doctors**: Browse & filter by department/availability; Staff can Add, Edit, and Delete doctor records.
  - **Patients**: Staff can Add, View, Search, Edit, and Delete patient records; Patients can edit their own profile.
- **Prevent Double-Booking**: Database `UniqueConstraint` plus live `/api/slots/` endpoint disables already-booked time slots per doctor & date.
- **REST JSON API Endpoints**
  - `GET /api/slots/?doctor=<id>&date=<YYYY-MM-DD>` — Live time-slot availability
  - `GET /api/doctors/?department=<id>&q=<text>` — Filterable doctors JSON list
  - `GET, POST /api/appointments/` — List & create appointments
  - `GET, PATCH, DELETE /api/appointments/<id>/` — Retrieve, update status/date/slot, or delete an appointment
- **Responsive Healthcare UI**: Pure HTML5, CSS3, and Vanilla JavaScript (no front-end build step required), mobile drawer menu, toast notifications, and print-friendly appointment confirmation slip.
- **Vercel-Ready**: Configured with `vercel.json`, WhiteNoise static file serving, automatic `DATABASE_URL` Postgres support, and automatic ephemeral `/tmp/db.sqlite3` migration + demo seeding on cold starts.

## Demo Login Credentials

| Role | Username | Password | Permissions |
| --- | --- | --- | --- |
| Staff / Admin | `admin` | `Admin@123` | Full CRUD for Appointments, Doctors, Patients + Django Admin |
| Patient | `patient` | `Patient@123` | Book, view, reschedule, cancel own appointments + edit profile |

## Local Setup

```bash
python -m venv .venv
.venv\Scripts\activate      # Windows (or source .venv/bin/activate on macOS/Linux)
pip install -r requirements.txt
python manage.py migrate
python manage.py seed_data
python manage.py runserver
```

Open `http://127.0.0.1:8000` in your browser.

## Run Automated Tests

```bash
python manage.py test
```

## Deploying to Vercel

1. Push this repository to GitHub (`ranjiiith/doctor_appointment_booking`).
2. Import the repository at [vercel.com/new](https://vercel.com/new).
3. *(Optional)* Add `DJANGO_SECRET_KEY` and a PostgreSQL `DATABASE_URL` (e.g., Neon or Supabase) in **Project Settings → Environment Variables** for permanent database storage across serverless instances.
   - Without `DATABASE_URL`, the app automatically runs on SQLite in `/tmp/db.sqlite3` and seeds demo data on cold starts so every feature works immediately.
4. Click **Deploy**.
