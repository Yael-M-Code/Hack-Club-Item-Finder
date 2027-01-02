from math import ceil
import sqlite3
from flask import Flask, abort, redirect, render_template, request, url_for

app = Flask(__name__)

ALLOWED_SORTS = {"default", "name_asc", "name_desc", "price_asc", "price_desc", "hours_asc", "hours_desc"}


@app.route("/")
def index():
    q = request.args.get("q", "").strip().lower()
    sort = request.args.get("sort", "default")
    selected_programs = request.args.getlist("program")

    if sort not in ALLOWED_SORTS:
        sort = "default"

    conn = sqlite3.connect("database.db")
    conn.row_factory = sqlite3.Row
    rows = conn.execute("SELECT rowid AS id, * FROM items").fetchall()
    Prows = conn.execute("SELECT * FROM programs").fetchall()
    conn.close()

    rates = {p["namePrograms"]: p["currencyPerhour"] for p in Prows}
    programs_by_name = {p["namePrograms"]: dict(p) for p in Prows}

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
        item["hours"] = ceil(float(price) / float(rate)) if price is not None and rate else None
        item["program_data"] = programs_by_name.get(item.get("program")) or {}
        items.append(item)

    if selected_programs:
        selected_set = {p.lower() for p in selected_programs}
        items = [x for x in items if str(x.get("program") or "").lower() in selected_set]

    if sort == "name_asc":
        items.sort(key=lambda x: str(x.get("name") or "").lower())
    elif sort == "name_desc":
        items.sort(key=lambda x: str(x.get("name") or "").lower(), reverse=True)
    elif sort == "price_asc":
        items.sort(key=lambda x: (x.get("price") is None, float(x["price"]) if x.get("price") is not None else 0))
    elif sort == "price_desc":
        items.sort(key=lambda x: (x.get("price") is None, -(float(x["price"]) if x.get("price") is not None else 0)))
    elif sort == "hours_asc":
        items.sort(key=lambda x: (x.get("hours") is None, x["hours"] if x.get("hours") is not None else 0))
    elif sort == "hours_desc":
        items.sort(key=lambda x: (x.get("hours") is None, -(x["hours"] if x.get("hours") is not None else 0)))

    return render_template(
        "index.html",
        ceil=ceil,
        items=items,
        q=q,
        sort=sort,
        selected_programs=selected_programs,
        programs=Prows,
    )


@app.route("/item/<int:item_id>", methods=["GET", "POST"])
def item_detail(item_id):
    conn = sqlite3.connect("database.db")
    conn.row_factory = sqlite3.Row

    row = conn.execute("SELECT rowid AS id, * FROM items WHERE rowid = ?", (item_id,)).fetchone()
    if row is None:
        conn.close()
        abort(404)

    if request.method == "POST":
        raw_stars = request.form.get("stars", "").strip()
        comment = request.form.get("comment", "").strip()

        try:
            stars = int(raw_stars)
        except ValueError:
            stars = None

        if stars is not None and 1 <= stars <= 5:
            conn.execute(
                "INSERT INTO reviews (item_id, stars, comment, useful) VALUES (?, ?, ?, 0)",
                (item_id, stars, comment or None),
            )
            conn.commit()

        conn.close()
        return redirect(url_for("item_detail", item_id=item_id))

    Prows = conn.execute("SELECT * FROM programs").fetchall()
    reviews = conn.execute(
        "SELECT id, item_id, stars, comment, useful, created_at FROM reviews WHERE item_id = ? ORDER BY useful DESC, id DESC",
        (item_id,),
    ).fetchall()
    stats = conn.execute(
        "SELECT ROUND(AVG(stars), 1) AS avg_stars, COUNT(*) AS review_count FROM reviews WHERE item_id = ?",
        (item_id,),
    ).fetchone()
    conn.close()

    rates = {p["namePrograms"]: p["currencyPerhour"] for p in Prows}
    programs_by_name = {p["namePrograms"]: dict(p) for p in Prows}

    item = dict(row)
    rate = rates.get(item.get("program"))
    price = item.get("price")
    item["hours"] = ceil(float(price) / float(rate)) if price is not None and rate else None
    item["program_data"] = programs_by_name.get(item.get("program")) or {}

    return render_template(
        "detail.html",
        item=item,
        reviews=reviews,
        avg_stars=stats["avg_stars"],
        review_count=stats["review_count"],
    )




if __name__ == "__main__":
    app.run(debug=True)
