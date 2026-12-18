"""Local Python backend for the Spending Ledger (standard library only).

Run:  python local_server.py   then open http://localhost:8000
Data persists in expenses.json next to this file.
NOTE: this does not run on Vercel (serverless disks are temporary).
"""

import json
import os
import re
from datetime import datetime
from http.server import BaseHTTPRequestHandler, HTTPServer

BASE = os.path.dirname(os.path.abspath(__file__))
DATA_FILE = os.path.join(BASE, "expenses.json")
CATEGORY_PATTERN = re.compile(r"[a-z0-9 &-]{1,20}")


def load():
    try:
        with open(DATA_FILE, "r", encoding="utf-8") as f:
            data = json.load(f)
        return data if isinstance(data, list) else []
    except FileNotFoundError:
        return []
    except (json.JSONDecodeError, OSError):
        return []


def save(items):
    tmp = DATA_FILE + ".tmp"
    with open(tmp, "w", encoding="utf-8") as f:
        json.dump(items, f, indent=2)
    os.replace(tmp, DATA_FILE)


def clean(payload):
    """Validate and normalise a request body. Returns (record, error)."""
    if not isinstance(payload, dict):
        return None, "Invalid request."
    try:
        amount = round(float(payload.get("amount")), 2)
    except (TypeError, ValueError):
        return None, "Amount must be a number."
    if not (0 < amount <= 1_000_000_000):
        return None, "Amount must be greater than 0."
    category = str(payload.get("category", "")).lower()
    if not CATEGORY_PATTERN.fullmatch(category):
        return None, "Category: 1-20 letters, numbers, spaces, & or -."
    description = str(payload.get("description", "")).strip()
    if not description or len(description) > 60:
        return None, "Description must be 1-60 characters."
    when = str(payload.get("date", ""))
    try:
        datetime.strptime(when, "%Y-%m-%d")
    except ValueError:
        return None, "Date must be a real date (YYYY-MM-DD)."
    return {"amount": amount, "category": category, "description": description, "date": when}, None


class Handler(BaseHTTPRequestHandler):
    def send(self, code, body, ctype="application/json"):
        raw = body if isinstance(body, bytes) else json.dumps(body).encode()
        self.send_response(code)
        self.send_header("Content-Type", ctype)
        self.send_header("Content-Length", str(len(raw)))
        self.end_headers()
        self.wfile.write(raw)

    def body(self):
        try:
            length = int(self.headers.get("Content-Length", 0))
            if length > 10_000:
                return None
            return json.loads(self.rfile.read(length) or b"{}")
        except (ValueError, json.JSONDecodeError):
            return None

    def expense_id(self):
        m = re.fullmatch(r"/api/expenses/(\d+)", self.path)
        return int(m.group(1)) if m else None

    def do_GET(self):
        if self.path == "/api/expenses":
            return self.send(200, load())
        if self.path in ("/", "/index.html"):
            with open(os.path.join(BASE, "index.html"), "rb") as f:
                return self.send(200, f.read(), "text/html; charset=utf-8")
        self.send(404, {"error": "Not found."})

    def do_POST(self):
        if self.path != "/api/expenses":
            return self.send(404, {"error": "Not found."})
        record, err = clean(self.body())
        if err:
            return self.send(400, {"error": err})
        items = load()
        record["id"] = max((e["id"] for e in items), default=0) + 1
        items.append(record)
        save(items)
        self.send(201, record)

    def do_PUT(self):
        eid = self.expense_id()
        if eid is None:
            return self.send(404, {"error": "Not found."})
        record, err = clean(self.body())
        if err:
            return self.send(400, {"error": err})
        items = load()
        for i, e in enumerate(items):
            if e["id"] == eid:
                record["id"] = eid
                items[i] = record
                save(items)
                return self.send(200, record)
        self.send(404, {"error": "No expense with that ID."})

    def do_DELETE(self):
        eid = self.expense_id()
        if eid is None:
            return self.send(404, {"error": "Not found."})
        items = load()
        kept = [e for e in items if e["id"] != eid]
        if len(kept) == len(items):
            return self.send(404, {"error": "No expense with that ID."})
        save(kept)
        self.send(200, {"deleted": eid})


if __name__ == "__main__":
    print("Running at http://localhost:8000  (Ctrl+C to stop)")
    HTTPServer(("127.0.0.1", 8000), Handler).serve_forever()
