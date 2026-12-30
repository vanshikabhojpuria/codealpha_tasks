# TableFlow — Restaurant Management System (CodeAlpha Task 3)

Django + SQLite restaurant operations dashboard and JSON APIs. Local learning project.

## Features
- Menu and table display, order placement and table reservations from the dashboard.
- Orders calculate prices on the server and deduct inventory on placement. Each menu item consumes a configured quantity of one inventory item (e.g. portions). Insufficient stock rejects the whole order.
- Reservations check capacity and overlapping time intervals; adjacent bookings are allowed.
- Staff can manage menu, stock, tables and reservations in Django Admin. Order status changes use the staff API. Cancelled orders do not restore stock automatically; staff can adjust inventory.
- Staff daily completed-sales and low-stock report API.

## Windows setup (Python 3.10+)
Open this folder in VS Code and use PowerShell in the project folder (where manage.py is).

```powershell
py -m venv venv
.\venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
python manage.py migrate
python manage.py seed_demo
python manage.py createsuperuser
python manage.py runserver
```
Open http://127.0.0.1:8000/ . Admin: http://127.0.0.1:8000/admin/ . The demo seed command is repeatable and does not reset existing stock. Use a future date/time for reservations. If PowerShell blocks activation, run `venv\Scripts\python.exe` instead of `python` for each command (and install via `venv\Scripts\python.exe -m pip`).

## APIs
- GET /api/menu/ — available menu items
- GET /api/tables/available/?start=ISO_DATETIME&end=ISO_DATETIME — timezone-aware times required
- POST /api/orders/ — JSON: {"table_id":1,"items":[{"menu_item_id":1,"quantity":2}]}
- POST /api/reservations/ — JSON: {"table_id":1,"guest":"Guest","guests":2,"start":"2030-01-01T12:00:00+05:30","end":"2030-01-01T13:00:00+05:30"}
- GET /api/inventory/ — staff only
- PATCH /api/inventory/<id>/ — staff only, JSON {"quantity":20}
- POST /api/orders/<id>/status/ — staff only, JSON {"status":"preparing"}; then completed or cancelled
- GET /api/reports/daily/ — staff only, completed orders created today and low stock

Write requests use Django CSRF protection. Browser dashboard supplies the token. For staff APIs, sign in via admin in the same browser session and send the CSRF token with the request (X-CSRFToken header). Public order/reservation endpoints are intended for local demonstration; add authentication, rate limiting and production settings before deployment. SQLite is for local use; use PostgreSQL with proper locking and constraints for concurrent production bookings.

## Tests
```powershell
python manage.py test
```
Tests cover menu, stock deduction, insufficient stock, overlapping bookings, capacity, availability and staff inventory permissions.

## Project layout
- restaurant/ — Django configuration
- operations/ — models, services, views, admin, tests, migrations
- operations/templates/ and static/ — dashboard UI
- operations/management/commands/seed_demo.py — sample data

Do not upload venv, db.sqlite3 or secret credentials to GitHub. For deployment set a strong DJANGO_SECRET_KEY, disable DEBUG, configure allowed hosts and HTTPS. This project is a local demo, not production-hardened.
