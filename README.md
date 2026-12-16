# CURATED4U – Event Management System

A full-stack event planning website based on the supplied Curated 4U frontend.

## Features

- Responsive multi-page website: Home, About, Events, Services, Booking, Enquiry, Contact and Event Planner.
- Event catalogue with search/category filtering and event/package details.
- Booking requests stored in SQLite.
- Enquiries/contact messages stored in SQLite.
- Event plans with selected services, package and estimated budget stored in SQLite.
- Admin dashboard to view records and update booking, plan and enquiry statuses.
- Server-side validation for required fields, email, phone, guest count and event date.

## Technology

- Frontend: HTML5, CSS3, JavaScript
- Backend: Python 3 + Flask REST API
- Database: SQLite (created automatically at `data/curated4u.db`)

## Requirements

- Python 3.9 or newer
- Internet connection for the first installation of Flask (and for externally hosted Google Fonts/Unsplash images)

## Run on Windows

1. Extract `CURATED4U_Event_Management_System.zip`.
2. Open the extracted folder.
3. Double-click `run.bat` (or open Command Prompt in this folder and run `run.bat`).
4. Wait for Flask to install and start.
5. Open **http://127.0.0.1:5000** in your browser.

## Run on macOS / Linux

1. Extract the ZIP and open a terminal in the extracted folder.
2. Run `chmod +x run.sh` once.
3. Run `./run.sh`.
4. Open **http://127.0.0.1:5000**.

## Admin dashboard

- Open **http://127.0.0.1:5000/admin**
- Demo username: `admin`
- Demo password: `Admin@123`

Change these demo credentials before any real deployment. Set environment variables `ADMIN_USERNAME`, `ADMIN_PASSWORD` and `SECRET_KEY`. The app uses demo credentials only for local evaluation.

## Main pages

- `/` – Home
- `/events.html` – Events catalogue
- `/event-details.html?type=Wedding` – Example event details
- `/services.html` – Services
- `/booking.html` – Booking form
- `/curate-event.html` – Event planner
- `/enquiry.html` – Enquiry form
- `/contact.html` – Contact form
- `/admin` – Admin dashboard

## Database

The database is created automatically the first time the app starts. It is stored at `data/curated4u.db`.

Tables:
- `bookings`
- `enquiries`
- `event_plans`

To reset local demo data, stop the server and delete `data/curated4u.db`. It will be recreated on the next run. Back up the file first if you need to keep submissions.

## API endpoints

| Method | Endpoint | Purpose |
|---|---|---|
| GET | `/api/health` | Check API status |
| POST | `/api/bookings` | Save a booking |
| POST | `/api/enquiries` | Save an enquiry/contact message |
| POST | `/api/plans` | Save an event plan |
| POST | `/api/admin/login` | Admin login |
| POST | `/api/admin/logout` | Admin logout |
| GET | `/api/admin/summary` | Admin dashboard counts |
| GET | `/api/admin/bookings` | List bookings |
| GET | `/api/admin/enquiries` | List enquiries |
| GET | `/api/admin/plans` | List event plans |
| PATCH | `/api/admin/<kind>/<id>` | Update a record status |

## Notes

- This is a local development/demo project, not production deployment. Before public hosting, configure a strong secret key and admin password, enable HTTPS, add rate limiting/CSRF protections, and use a production WSGI server.
- Indicative prices are sample estimates and are not vendor quotations.
