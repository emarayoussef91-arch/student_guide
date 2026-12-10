"""الحسابات: الدرجات، الحضور، والمواعيد."""
from datetime import date

from config import CATEGORIES, MAX_ABSENCE_PERCENT


def fmt(n):
    """تنسيق الأرقام: 7.0 -> 7 و 7.25 -> 7.25"""
    if n is None:
        return "—"
    return f"{n:.2f}".rstrip("0").rstrip(".")


def summarize(db, course_id):
    """يحسب ملخص درجات المادة، وكام محتاج في الفاينل عشان تنجح."""
    weights = {
        r["category"]: r["weight"]
        for r in db.execute("SELECT category, weight FROM weights WHERE course_id=?", (course_id,))
    }
    rows = []
    earned_total = 0.0
    graded_weight = 0.0
    earned_without_final = 0.0
    final_has_grade = False

    for cat in CATEGORIES:
        w = weights.get(cat, 0)
        if w <= 0:
            continue
        if cat == "حضور":
            total = db.execute("SELECT COUNT(*) FROM attendance WHERE course_id=?", (course_id,)).fetchone()[0]
            present = db.execute(
                "SELECT COUNT(*) FROM attendance WHERE course_id=? AND present=1", (course_id,)
            ).fetchone()[0]
            ratio = present / total if total else None
            detail = f"حضرت {present} من {total} محاضرة" if total else "لسه ما اتسجلش حضور"
        else:
            r = db.execute(
                "SELECT SUM(score) s, SUM(max_score) m, COUNT(*) c FROM grades WHERE course_id=? AND category=?",
                (course_id, cat),
            ).fetchone()
            ratio = r["s"] / r["m"] if r["m"] else None
            detail = f"{r['c']} درجة مسجلة" if r["c"] else "لسه ما اتسجلش"
        earned = w * ratio if ratio is not None else None
        if earned is not None:
            earned_total += earned
            graded_weight += w
            if cat != "فاينل":
                earned_without_final += earned
            else:
                final_has_grade = True
        rows.append({"cat": cat, "weight": w, "earned": earned, "detail": detail,
                     "percent": round(ratio * 100) if ratio is not None else None})

    total_weight = sum(weights.values())
    summary = {
        "rows": rows,
        "earned": earned_total,
        "graded_weight": graded_weight,
        "total_weight": total_weight,
        "percent": round(earned_total / graded_weight * 100) if graded_weight else None,
        "final_need": None,
    }

    # محتاج كام في الفاينل عشان تنجح (50% من المجموع الكلي)
    final_w = weights.get("فاينل", 0)
    if final_w and not final_has_grade and total_weight:
        pass_mark = total_weight / 2
        need = pass_mark - earned_without_final
        summary["final_need"] = {
            "pass_mark": pass_mark,
            "need": max(need, 0),
            "of": final_w,
            "percent": round(max(need, 0) / final_w * 100),
            "impossible": need > final_w,
            "safe": need <= 0,
        }
    return summary


def attendance_info(db, course_id):
    """إحصائيات الغياب وهل وصل لحد الخطر."""
    total = db.execute("SELECT COUNT(*) FROM attendance WHERE course_id=?", (course_id,)).fetchone()[0]
    absent = db.execute(
        "SELECT COUNT(*) FROM attendance WHERE course_id=? AND present=0", (course_id,)
    ).fetchone()[0]
    pct = round(absent / total * 100) if total else 0
    return {"total": total, "absent": absent, "pct": pct, "danger": pct > MAX_ABSENCE_PERCENT}


def days_left(due):
    """عدد الأيام الباقية لميعاد التسليم (سالب لو متأخر)."""
    if not due:
        return None
    try:
        return (date.fromisoformat(due) - date.today()).days
    except ValueError:
        return None
