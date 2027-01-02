from functools import wraps
from math import ceil
import sqlite3
from flask import Flask, abort, flash, redirect, render_template, request, session, url_for
from werkzeug.security import check_password_hash, generate_password_hash
import json
from pathlib import Path
from datetime import datetime, timezone

app = Flask(__name__)
app.secret_key = "change-this-to-a-random-secret-key"

ALLOWED_SORTS = {
    "default",
    "name_asc",
    "name_desc",
    "price_asc",
    "price_desc",
    "hours_asc",
    "hours_desc",
}



def get_current_user():
    user_id = session.get("user_id")
    if not user_id:
        return None
    conn = sqlite3.connect("database.db")
    conn.row_factory = sqlite3.Row
    user = conn.execute("SELECT id, username FROM users WHERE id = ?", (user_id,)).fetchone()
    conn.close()
    return user


def login_required(f):
    @wraps(f)
    def decorated(*args, **kwargs):
        if not session.get("user_id"):
            return redirect(url_for("login", next=request.path))
        return f(*args, **kwargs)
    return decorated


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
        hours = ceil(float(price) / float(rate)) if price is not None and rate else None
        item["hours"] = hours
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
        current_user=get_current_user(),
    )


@app.route("/item/<int:item_id>", methods=["GET", "POST"])
def item_detail(item_id):
    conn = sqlite3.connect("database.db")
    conn.row_factory = sqlite3.Row

    row = conn.execute("SELECT rowid AS id, * FROM items WHERE rowid = ?", (item_id,)).fetchone()
    if row is None:
        conn.close()
        abort(404)

    current_user = get_current_user()

    if request.method == "POST":
        if not current_user:
            conn.close()
            return redirect(url_for("login", next=request.path))

        raw_stars = request.form.get("stars", "").strip()
        comment = request.form.get("comment", "").strip()

        try:
            stars = int(raw_stars)
        except ValueError:
            stars = None

        if stars is not None and 1 <= stars <= 5:
            conn.execute(
                "INSERT INTO reviews (item_id, user_id, stars, comment, useful) VALUES (?, ?, ?, ?, 0)",
                (item_id, current_user["id"], stars, comment or None),
            )
            conn.commit()

        conn.close()
        return redirect(url_for("item_detail", item_id=item_id))

    Prows = conn.execute("SELECT * FROM programs").fetchall()
    reviews = conn.execute(
        """
        SELECT r.id, r.item_id, r.user_id, r.stars, r.comment, r.useful, r.created_at, u.username
        FROM reviews r
        LEFT JOIN users u ON r.user_id = u.id
        WHERE r.item_id = ?
        ORDER BY r.useful DESC, r.id DESC
        """,
        (item_id,),
    ).fetchall()
    stats = conn.execute(
        "SELECT ROUND(AVG(stars), 1) AS avg_stars, COUNT(*) AS review_count FROM reviews WHERE item_id = ?",
        (item_id,),
    ).fetchone()

    voted_ids = set()
    if current_user:
        voted_rows = conn.execute(
            "SELECT review_id FROM review_votes WHERE user_id = ?",
            (current_user["id"],),
        ).fetchall()
        voted_ids = {r["review_id"] for r in voted_rows}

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
        current_user=current_user,
        voted_ids=voted_ids,
    )


@app.route("/review/<int:review_id>/useful", methods=["POST"])
@login_required
def add_useful(review_id):
    user_id = session["user_id"]
    conn = sqlite3.connect("database.db")
    conn.row_factory = sqlite3.Row

    review = conn.execute("SELECT id, item_id FROM reviews WHERE id = ?", (review_id,)).fetchone()
    if not review:
        conn.close()
        abort(404)

    already_voted = conn.execute(
        "SELECT 1 FROM review_votes WHERE review_id = ? AND user_id = ?",
        (review_id, user_id),
    ).fetchone()

    if not already_voted:
        conn.execute(
            "INSERT INTO review_votes (review_id, user_id) VALUES (?, ?)",
            (review_id, user_id),
        )
        conn.execute(
            "UPDATE reviews SET useful = useful + 1 WHERE id = ?",
            (review_id,),
        )
        conn.commit()

    conn.close()
    return redirect(url_for("item_detail", item_id=review["item_id"]))


@app.route("/register", methods=["GET", "POST"])
def register():
    error = None
    if request.method == "POST":
        username = request.form.get("username", "").strip()
        password = request.form.get("password", "")
        if not username or not password:
            error = "Username and password are required."
        else:
            conn = sqlite3.connect("database.db")
            existing = conn.execute("SELECT id FROM users WHERE username = ?", (username,)).fetchone()
            if existing:
                conn.close()
                error = "Username already taken."
            else:
                cur = conn.execute(
                    "INSERT INTO users (username, password_hash) VALUES (?, ?)",
                    (username, generate_password_hash(password)),
                )
                conn.commit()
                user_id = cur.lastrowid
                conn.close()
                session["user_id"] = user_id
                return redirect(url_for("index"))
    return render_template("register.html", error=error)


@app.route("/login", methods=["GET", "POST"])
def login():
    error = None
    if request.method == "POST":
        username = request.form.get("username", "").strip()
        password = request.form.get("password", "")
        conn = sqlite3.connect("database.db")
        conn.row_factory = sqlite3.Row
        user = conn.execute("SELECT * FROM users WHERE username = ?", (username,)).fetchone()
        conn.close()
        if user and check_password_hash(user["password_hash"], password):
            session["user_id"] = user["id"]
            next_url = request.args.get("next") or url_for("index")
            return redirect(next_url)
        error = "Invalid username or password."
    return render_template("login.html", error=error)


@app.route("/logout", methods=["POST"])
def logout():
    session.pop("user_id", None)
    return redirect(url_for("index"))

@app.route("/profile")
@login_required
def profile():
    user = get_current_user()
    if not user:
        return redirect(url_for("login", next=request.path))

    conn = sqlite3.connect("database.db")
    conn.row_factory = sqlite3.Row
    user_reviews = conn.execute(
        """
        SELECT r.id, r.item_id, r.stars, r.comment, r.useful, r.created_at, i.name AS item_name
        FROM reviews r
        LEFT JOIN items i ON r.item_id = i.rowid
        WHERE r.user_id = ?
        ORDER BY r.id DESC
        """,
        (user["id"],),
    ).fetchall()
    conn.close()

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

    return render_template(
        "profile.html",
        current_user=user,
        reviews=user_reviews,
        items=items,
    )

@app.route("/review/<int:review_id>/delete", methods=["POST"])
@login_required
def delete_review(review_id):
    user_id = session["user_id"]
    conn = sqlite3.connect("database.db")
    conn.row_factory = sqlite3.Row

    review = conn.execute("SELECT id, user_id FROM reviews WHERE id = ?", (review_id,)).fetchone()
    if not review:
        conn.close()
        abort(404)

    if review["user_id"] != user_id:
        conn.close()
        abort(403)

    conn.execute("DELETE FROM review_votes WHERE review_id = ?", (review_id,))
    conn.execute("DELETE FROM reviews WHERE id = ? AND user_id = ?", (review_id, user_id))
    conn.commit()
    conn.close()

    return redirect(url_for("profile"))

REQUESTS_FILE = Path("requests_log.json")


@app.route("/request", methods=["GET", "POST"])
def request_page():
    if request.method == "POST":
        req_type = request.form.get("req_type", "feature").strip()
        subject = request.form.get("subject", "").strip()
        message = request.form.get("message", "").strip()

        if not subject or not message:
            flash("Please fill in both a subject and a message.", "error")
            return render_template("request.html", req_type=req_type, subject=subject, message=message)

        entry = {
            "type": req_type,
            "subject": subject,
            "message": message,
            "submitted_at": datetime.now(timezone.utc).isoformat(),
        }

        existing = []
        if REQUESTS_FILE.exists():
            try:
                existing = json.loads(REQUESTS_FILE.read_text(encoding="utf-8"))
            except json.JSONDecodeError:
                existing = []

        existing.append(entry)
        REQUESTS_FILE.write_text(json.dumps(existing, indent=2), encoding="utf-8")

        flash("Your request has been submitted. Thank you!", "success")
        return redirect(url_for("request_page"))

    return render_template("request.html", req_type="feature", subject="", message="")

if __name__ == "__main__":
    app.run(debug=True)
