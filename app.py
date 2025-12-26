import os
import sqlite3
from flask import Flask, render_template, request, redirect, session
from functools import wraps

app = Flask(__name__)
app.secret_key = os.environ.get("SECRET_KEY", "dev-secret")

APP_PASSWORD = "sagai24"

X_GROUP = [
1,3,4,5,8,9,10,11,13,16,17,18,20,21,28,29,30,33,34,36,37,41,42,43,44,45,
48,49,50,53,55,58,59,60,64,65,66,68,70,71,74,77,78,80,82,83,84,86,91,93,
96,99,100,103
]

Y_GROUP = [
2,6,7,12,14,15,19,22,23,24,25,26,27,31,32,35,38,39,40,46,47,51,52,54,56,
57,61,62,63,67,69,72,73,75,76,79,81,85,87,88,89,90,92,94,95,97,98,101,
102,104
]

EXCLUDE_PAIR = {(9,23), (23,9)}

def get_db():
    conn = sqlite3.connect("database.db")
    conn.row_factory = sqlite3.Row
    return conn

def init_db():
    db = get_db()
    db.execute("""
        CREATE TABLE IF NOT EXISTS votes (
            user INTEGER,
            target INTEGER,
            score INTEGER,
            PRIMARY KEY (user, target)
        )
    """)
    db.commit()

init_db()

def login_required(f):
    @wraps(f)
    def wrapper(*args, **kwargs):
        if not session.get("auth"):
            return redirect("/login")
        return f(*args, **kwargs)
    return wrapper

@app.route("/login", methods=["GET", "POST"])
def login():
    error = None
    if request.method == "POST":
        if request.form["password"] == APP_PASSWORD:
            session["auth"] = True
            return redirect("/")
        else:
            error = "パスワードが違います"
    return render_template("login.html", error=error)

@app.route("/logout")
def logout():
    session.clear()
    return redirect("/login")

@app.route("/", methods=["GET", "POST"])
@login_required
def index():
    if request.method == "POST":
        num = int(request.form["number"])
        if num in X_GROUP:
            session["user"] = num
            session["group"] = "x"
        elif num in Y_GROUP:
            session["user"] = num
            session["group"] = "y"
        else:
            return render_template("index.html", error="数値が間違っています")
        return redirect("/rate")
    return render_template("index.html")

@app.route("/rate", methods=["GET", "POST"])
@login_required
def rate():
    user = session["user"]
    group = session["group"]
    targets = Y_GROUP if group == "x" else X_GROUP

    db = get_db()
    voted = {r["target"] for r in db.execute(
        "SELECT target FROM votes WHERE user=?", (user,)
    )}

    remaining = [t for t in targets if t not in voted]

    if not remaining:
        return redirect("/result")

    target = min(remaining)

    if request.method == "POST":
        score = int(request.form["score"])
        db.execute(
            "INSERT OR REPLACE INTO votes VALUES (?, ?, ?)",
            (user, target, score)
        )
        db.commit()
        return redirect("/rate")

    return render_template("index.html", target=target, rating=True)

@app.route("/result")
@login_required
def result():
    user = session["user"]
    db = get_db()

    best, good = [], []

    for row in db.execute("SELECT target, score FROM votes WHERE user=?", (user,)):
        target, score = row
        rev = db.execute(
            "SELECT score FROM votes WHERE user=? AND target=?",
            (target, user)
        ).fetchone()
        if not rev:
            continue

        pair = (user, target)
        if pair in EXCLUDE_PAIR:
            continue

        if score == 2 and rev["score"] == 2:
            best.append(target)
        elif score >= 1 and rev["score"] >= 1:
            good.append(target)

    return render_template("result.html", best=best, good=good)

@app.route("/edit/<int:target>", methods=["GET", "POST"])
@login_required
def edit(target):
    user = session["user"]
    db = get_db()

    if request.method == "POST":
        score = int(request.form["score"])
        db.execute(
            "UPDATE votes SET score=? WHERE user=? AND target=?",
            (score, user, target)
        )
        db.commit()
        return redirect("/result")

    return render_template("edit.html", target=target)

if __name__ == "__main__":
    app.run(debug=True)
