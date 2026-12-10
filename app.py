"""
دليل الطالب - Student Term Guide
نقطة التشغيل + الصفحات (routes).

التشغيل:
    pip install -r requirements.txt
    python app.py
ثم افتح: http://127.0.0.1:5000
"""
from datetime import date

from flask import Flask, abort, redirect, render_template, request, url_for

from config import CATEGORIES, DEFAULT_WEIGHTS, GRADE_CATEGORIES, MAX_ABSENCE_PERCENT
from database import close_db, get_db, init_db
from logic import attendance_info, days_left, fmt, summarize

app = Flask(__name__)
app.teardown_appcontext(close_db)
app.jinja_env.filters["fmt"] = fmt


def get_course_or_404(db, course_id):
    course = db.execute("SELECT * FROM courses WHERE id=?", (course_id,)).fetchone()
    if course is None:
        abort(404)
    return course


# ---------------------------------------------------------------- الصفحة الرئيسية
@app.route("/")
def index():
    db = get_db()
    courses = []
    for c in db.execute("SELECT * FROM courses ORDER BY name"):
        courses.append({**dict(c), "s": summarize(db, c["id"]), "att": attendance_info(db, c["id"])})

    tasks = []
    for t in db.execute(
        """SELECT t.*, c.name AS course_name FROM tasks t JOIN courses c ON c.id = t.course_id
           WHERE t.done = 0 ORDER BY (t.due = ''), t.due LIMIT 8"""
    ):
        tasks.append({**dict(t), "left": days_left(t["due"])})

    return render_template("index.html", courses=courses, tasks=tasks,
                           cats=CATEGORIES, defaults=DEFAULT_WEIGHTS)


# ---------------------------------------------------------------- المواد
@app.route("/course/add", methods=["POST"])
def add_course():
    name = request.form.get("name", "").strip()
    if not name:
        abort(400)
    db = get_db()
    cur = db.execute("INSERT INTO courses (name, doctor) VALUES (?, ?)",
                     (name, request.form.get("doctor", "").strip()))
    for cat in CATEGORIES:
        try:
            w = float(request.form.get(f"w_{cat}", 0) or 0)
        except ValueError:
            w = 0
        if w > 0:
            db.execute("INSERT INTO weights (course_id, category, weight) VALUES (?, ?, ?)",
                       (cur.lastrowid, cat, w))
    db.commit()
    return redirect(url_for("course_page", course_id=cur.lastrowid))


@app.route("/course/<int:course_id>")
def course_page(course_id):
    db = get_db()
    course = get_course_or_404(db, course_id)
    grades = db.execute("SELECT * FROM grades WHERE course_id=? ORDER BY id DESC", (course_id,)).fetchall()
    attendance = db.execute("SELECT * FROM attendance WHERE course_id=? ORDER BY day DESC", (course_id,)).fetchall()
    tasks = [
        {**dict(t), "left": days_left(t["due"])}
        for t in db.execute(
            "SELECT * FROM tasks WHERE course_id=? ORDER BY done, (due = ''), due", (course_id,)
        )
    ]
    weights = {r["category"] for r in db.execute("SELECT category FROM weights WHERE course_id=?", (course_id,))}
    grade_cats = [c for c in GRADE_CATEGORIES if c in weights] or GRADE_CATEGORIES
    return render_template(
        "course.html",
        course=course, s=summarize(db, course_id), att=attendance_info(db, course_id),
        grades=grades, attendance=attendance, tasks=tasks, grade_cats=grade_cats,
        today=date.today().isoformat(), max_abs=MAX_ABSENCE_PERCENT,
    )


@app.route("/course/<int:course_id>/delete", methods=["POST"])
def delete_course(course_id):
    db = get_db()
    get_course_or_404(db, course_id)
    db.execute("DELETE FROM courses WHERE id=?", (course_id,))
    db.commit()
    return redirect(url_for("index"))


# ---------------------------------------------------------------- الدرجات والحضور والمطلوبات
@app.route("/course/<int:course_id>/grade", methods=["POST"])
def add_grade(course_id):
    db = get_db()
    get_course_or_404(db, course_id)
    category = request.form.get("category")
    try:
        score = float(request.form["score"])
        max_score = float(request.form["max_score"])
    except (KeyError, ValueError):
        abort(400)
    if category not in GRADE_CATEGORIES or max_score <= 0 or score < 0:
        abort(400)
    db.execute(
        "INSERT INTO grades (course_id, category, title, score, max_score) VALUES (?, ?, ?, ?, ?)",
        (course_id, category, request.form.get("title", "").strip(), score, max_score),
    )
    db.commit()
    return redirect(url_for("course_page", course_id=course_id))


@app.route("/course/<int:course_id>/attendance", methods=["POST"])
def add_attendance(course_id):
    db = get_db()
    get_course_or_404(db, course_id)
    day = request.form.get("day", "")
    try:
        date.fromisoformat(day)
    except ValueError:
        abort(400)
    present = 1 if request.form.get("present") == "1" else 0
    db.execute("INSERT INTO attendance (course_id, day, present) VALUES (?, ?, ?)", (course_id, day, present))
    db.commit()
    return redirect(url_for("course_page", course_id=course_id))


@app.route("/course/<int:course_id>/task", methods=["POST"])
def add_task(course_id):
    db = get_db()
    get_course_or_404(db, course_id)
    title = request.form.get("title", "").strip()
    if not title:
        abort(400)
    db.execute("INSERT INTO tasks (course_id, title, due) VALUES (?, ?, ?)",
               (course_id, title, request.form.get("due", "")))
    db.commit()
    return redirect(url_for("course_page", course_id=course_id))


@app.route("/task/<int:task_id>/toggle", methods=["POST"])
def toggle_task(task_id):
    db = get_db()
    task = db.execute("SELECT * FROM tasks WHERE id=?", (task_id,)).fetchone()
    if task is None:
        abort(404)
    db.execute("UPDATE tasks SET done = 1 - done WHERE id=?", (task_id,))
    db.commit()
    return redirect(request.referrer or url_for("course_page", course_id=task["course_id"]))


@app.route("/delete/<kind>/<int:item_id>", methods=["POST"])
def delete_item(kind, item_id):
    if kind not in ("grades", "attendance", "tasks"):
        abort(404)
    db = get_db()
    row = db.execute(f"SELECT course_id FROM {kind} WHERE id=?", (item_id,)).fetchone()
    if row is None:
        abort(404)
    db.execute(f"DELETE FROM {kind} WHERE id=?", (item_id,))
    db.commit()
    return redirect(url_for("course_page", course_id=row["course_id"]))


init_db()

if __name__ == "__main__":
    app.run(debug=True)
