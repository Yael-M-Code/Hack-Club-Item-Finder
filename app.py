import sqlite3
from math import ceil
from flask import Flask, render_template, request

app = Flask(__name__)

@app.route("/")
def index():
    q = request.args.get("q", "").strip().lower()
    conn = sqlite3.connect("database.db")
    conn.row_factory = sqlite3.Row

    rows = conn.execute("SELECT * FROM items").fetchall()
    Prows = conn.execute("SELECT * FROM programs").fetchall()
    conn.close()

    rates = {p["namePrograms"]: p["currencyPerhour"] for p in Prows}

    if q:
        rows = [
            r for r in rows
            if q in str(r["name"]).lower() or q in str(r["description"] or "").lower()
        ]

    items = []
    for r in rows:
        item = dict(r)
        rate = rates.get(item.get("program"))
        price = item.get("price")
        if price is not None and rate:
            item["hours"] = ceil(float(price) / float(rate))
        else:
            item["hours"] = None
        items.append(item)

    programs_by_name = {p["namePrograms"]: dict(p) for p in Prows}

    for item in items:
        prog = programs_by_name.get(item.get("program"))
        item["program_data"] = prog

    return render_template("index.html", ceil=ceil, items=items, q=q, programs=Prows)

if __name__ == "__main__":
    app.run(debug=True)
