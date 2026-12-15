import os
import re
import secrets
import sqlite3
from datetime import datetime, timedelta, timezone
from io import BytesIO
from urllib.parse import urlparse

import qrcode
from flask import Flask, g, jsonify, redirect, render_template, request, url_for, send_file

app = Flask(__name__)
app.config["DATABASE"] = os.environ.get(
    "DATABASE_PATH", os.path.join(app.instance_path, "urls.sqlite3")
)
app.config["BASE_URL"] = os.environ.get("BASE_URL", "").rstrip("/")
CODE_LENGTH = 7
CODE_ALPHABET = "abcdefghijklmnopqrstuvwxyzABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789"
CODE_PATTERN = re.compile(r"^[A-Za-z0-9_-]{4,32}$")


def get_db():
    if "db" not in g:
        os.makedirs(os.path.dirname(app.config["DATABASE"]) or ".", exist_ok=True)
        g.db = sqlite3.connect(app.config["DATABASE"])
        g.db.row_factory = sqlite3.Row
    return g.db


def close_db(error=None):
    db = g.pop("db", None)
    if db is not None:
        db.close()


app.teardown_appcontext(close_db)


def init_db():
    """Create the database and safely add columns to an earlier Task 1 database."""
    with get_db() as db:
        db.execute("""
            CREATE TABLE IF NOT EXISTS urls (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                short_code TEXT NOT NULL UNIQUE,
                original_url TEXT NOT NULL,
                created_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
                clicks INTEGER NOT NULL DEFAULT 0
            )
        """)
        existing = {row["name"] for row in db.execute("PRAGMA table_info(urls)")}
        additions = {
            "title": "TEXT NOT NULL DEFAULT ''",
            "expires_at": "TIMESTAMP",
            "last_clicked_at": "TIMESTAMP",
        }
        for column, definition in additions.items():
            if column not in existing:
                db.execute(f"ALTER TABLE urls ADD COLUMN {column} {definition}")
        db.commit()


def is_valid_url(value):
    if not isinstance(value, str) or not value.strip():
        return False
    value = value.strip()
    parsed = urlparse(value)
    return (
        parsed.scheme in ("http", "https")
        and bool(parsed.netloc)
        and " " not in value
        and len(value) <= 2048
    )


def make_code(length=CODE_LENGTH):
    return "".join(secrets.choice(CODE_ALPHABET) for _ in range(length))


def create_short_code(db):
    for _ in range(30):
        code = make_code()
        if not db.execute("SELECT 1 FROM urls WHERE short_code = ?", (code,)).fetchone():
            return code
    raise RuntimeError("Could not generate a unique short code. Please try again.")


def public_base_url():
    return app.config["BASE_URL"] or request.url_root.rstrip("/")


def is_expired(row):
    if not row["expires_at"]:
        return False
    try:
        expiry = datetime.fromisoformat(row["expires_at"])
        if expiry.tzinfo is None:
            expiry = expiry.replace(tzinfo=timezone.utc)
        return datetime.now(timezone.utc) >= expiry
    except (ValueError, TypeError):
        return False


def row_to_dict(row):
    return {
        "id": row["id"],
        "short_code": row["short_code"],
        "short_url": f"{public_base_url()}/{row['short_code']}",
        "original_url": row["original_url"],
        "title": row["title"] or "",
        "created_at": row["created_at"],
        "expires_at": row["expires_at"],
        "clicks": row["clicks"],
        "last_clicked_at": row["last_clicked_at"],
        "expired": is_expired(row),
    }


@app.get("/")
def home():
    return render_template("index.html")


@app.get("/api/urls")
def list_urls():
    search = request.args.get("q", "").strip()
    with get_db() as db:
        if search:
            rows = db.execute(
                """SELECT * FROM urls
                   WHERE short_code LIKE ? OR original_url LIKE ? OR title LIKE ?
                   ORDER BY datetime(created_at) DESC LIMIT 100""",
                (f"%{search}%", f"%{search}%", f"%{search}%"),
            ).fetchall()
        else:
            rows = db.execute(
                "SELECT * FROM urls ORDER BY datetime(created_at) DESC LIMIT 100"
            ).fetchall()
        total = db.execute("SELECT COUNT(*) AS n FROM urls").fetchone()["n"]
        clicks = db.execute("SELECT COALESCE(SUM(clicks), 0) AS n FROM urls").fetchone()["n"]
        active = sum(not is_expired(row) for row in rows)
    return jsonify({
        "urls": [row_to_dict(row) for row in rows],
        "stats": {"total_links": total, "total_clicks": clicks, "active_links": active},
    })


@app.post("/api/shorten")
def shorten_url():
    data = request.get_json(silent=True) if request.is_json else request.form
    data = data or {}
    original_url = data.get("url", "")
    if not is_valid_url(original_url):
        return jsonify({"error": "Enter a valid URL beginning with http:// or https:// (maximum 2048 characters)."}), 400

    original_url = original_url.strip()
    title = str(data.get("title", "")).strip()[:80]
    custom_code = str(data.get("custom_code", "")).strip()
    expiry_days = str(data.get("expiry_days", "never")).strip().lower()

    if custom_code:
        if not CODE_PATTERN.fullmatch(custom_code):
            return jsonify({"error": "Custom alias must be 4–32 characters and use only letters, numbers, _ or -."}), 400
        code = custom_code
    else:
        code = None

    expiry_options = {"1": 1, "7": 7, "30": 30, "90": 90, "never": None}
    if expiry_days not in expiry_options:
        return jsonify({"error": "Choose a valid expiry option."}), 400
    expires_at = None
    if expiry_options[expiry_days] is not None:
        expires_at = (datetime.now(timezone.utc) + timedelta(days=expiry_options[expiry_days])).isoformat()

    try:
        with get_db() as db:
            if code:
                if db.execute("SELECT 1 FROM urls WHERE short_code = ?", (code,)).fetchone():
                    return jsonify({"error": "That custom alias is already taken. Try another one."}), 409
            else:
                code = create_short_code(db)
            db.execute(
                """INSERT INTO urls (short_code, original_url, title, expires_at)
                   VALUES (?, ?, ?, ?)""",
                (code, original_url, title, expires_at),
            )
            db.commit()
            row = db.execute("SELECT * FROM urls WHERE short_code = ?", (code,)).fetchone()
    except sqlite3.IntegrityError:
        return jsonify({"error": "That alias is already in use. Please try another."}), 409

    result = row_to_dict(row)
    result["message"] = "Your short link is ready."
    return jsonify(result), 201


@app.get("/api/urls/<code>")
def get_url_details(code):
    if not CODE_PATTERN.fullmatch(code):
        return jsonify({"error": "Short code not found."}), 404
    with get_db() as db:
        row = db.execute("SELECT * FROM urls WHERE short_code = ?", (code,)).fetchone()
    if row is None:
        return jsonify({"error": "Short code not found."}), 404
    return jsonify(row_to_dict(row))


@app.delete("/api/urls/<code>")
def delete_url(code):
    if not CODE_PATTERN.fullmatch(code):
        return jsonify({"error": "Short code not found."}), 404
    with get_db() as db:
        cursor = db.execute("DELETE FROM urls WHERE short_code = ?", (code,))
        db.commit()
    if cursor.rowcount == 0:
        return jsonify({"error": "Short link not found."}), 404
    return jsonify({"message": "Short link deleted."})


@app.get("/api/qr/<code>")
def qr_code(code):
    if not CODE_PATTERN.fullmatch(code):
        return jsonify({"error": "Short code not found."}), 404
    with get_db() as db:
        row = db.execute("SELECT short_code FROM urls WHERE short_code = ?", (code,)).fetchone()
    if row is None:
        return jsonify({"error": "Short link not found."}), 404
    image = qrcode.make(f"{public_base_url()}/{code}")
    output = BytesIO()
    image.save(output, format="PNG")
    output.seek(0)
    return send_file(output, mimetype="image/png", download_name=f"quicklink-{code}.png")


@app.get("/<code>")
def follow_short_url(code):
    if not CODE_PATTERN.fullmatch(code):
        return jsonify({"error": "Short URL not found."}), 404
    with get_db() as db:
        row = db.execute("SELECT * FROM urls WHERE short_code = ?", (code,)).fetchone()
        if row is None or is_expired(row):
            return render_template("expired.html", code=code), 410
        db.execute(
            """UPDATE urls SET clicks = clicks + 1, last_clicked_at = CURRENT_TIMESTAMP
               WHERE short_code = ?""", (code,)
        )
        db.commit()
    return redirect(row["original_url"], code=302)


@app.errorhandler(404)
def not_found(_error):
    if request.path.startswith("/api/") or request.path.count("/") == 1:
        return jsonify({"error": "The requested resource was not found."}), 404
    return render_template("index.html"), 404


with app.app_context():
    init_db()


if __name__ == "__main__":
    app.run(host="127.0.0.1", port=int(os.environ.get("PORT", 5000)), debug=False)
