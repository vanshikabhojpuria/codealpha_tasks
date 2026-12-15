# QuickLink Pro — Smart URL Shortener

An upgraded Flask + SQLite URL shortener with custom aliases, expiry dates, click analytics, QR codes, search and link management.

## Features
- Create short links from valid HTTP/HTTPS URLs.
- Choose a custom alias (4–32 letters, numbers, `_` or `-`) or let the app generate one.
- Optional link name and expiry (1, 7, 30 or 90 days).
- Track total clicks and the last-clicked timestamp.
- Dashboard with total links, total clicks and active-link counts.
- Search links by name, short code or destination.
- Download/open a QR code for each short link.
- Delete links from the dashboard.
- Existing Task 1 SQLite databases are upgraded automatically when the app starts.

## Run on Windows (PowerShell)
Open PowerShell in the folder containing `app.py`, then run:

```powershell
python -m venv venv
Set-ExecutionPolicy -Scope Process -ExecutionPolicy Bypass
venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
python app.py
```

If PowerShell activation is blocked, use Command Prompt and run `venv\Scripts\activate.bat`, or install dependencies with `python -m pip install -r requirements.txt`.

Open **http://127.0.0.1:5000** in your browser.

## How to use
1. Paste a destination URL beginning with `https://` or `http://`.
2. Optionally add a link name and custom alias.
3. Choose when the link should expire, or leave it set to Never expires.
4. Click **Create short link** and copy the result.
5. Scan/open the QR code if needed.
6. Use the dashboard to search links, check clicks, refresh or delete a link.

A short link with an expiry date returns an expired-link page after its expiry time. Expired links remain in the dashboard so their history is not silently lost.

## API endpoints
| Method | Endpoint | Purpose |
|---|---|---|
| GET | `/` | Web dashboard |
| POST | `/api/shorten` | Create a short link |
| GET | `/api/urls` | List/search links and summary stats |
| GET | `/api/urls/<code>` | Get one link's details |
| DELETE | `/api/urls/<code>` | Delete a link |
| GET | `/api/qr/<code>` | Generate a PNG QR code |
| GET | `/<code>` | Redirect to destination and record a click |

Example JSON for `POST /api/shorten`:

```json
{
  "url": "https://example.com/a/very/long/page",
  "title": "Example page",
  "custom_code": "example1",
  "expiry_days": "30"
}
```

`custom_code` may be empty. `expiry_days` accepts `never`, `1`, `7`, `30` or `90`.

## Notes
- The default database is created at `instance/urls.sqlite3`.
- This is a local development project. Short links work while the Flask server is running and are accessible only from the local computer by default.
- To deploy publicly, host the app on a public server and set the `BASE_URL` environment variable to its public HTTPS address. Add authentication, rate limiting and abuse protection before public production use.
- Do not use Flask's development server as a production server.
