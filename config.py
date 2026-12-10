"""إعدادات المشروع وثوابته."""
import os

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
DB_PATH = os.path.join(BASE_DIR, "student_guide.db")

# أنواع الدرجات. "حضور" بتتحسب من جدول الحضور، والباقي من جدول الدرجات
CATEGORIES = ["شفوي", "عملي", "كويزات", "أسايمنت", "ميدتيرم", "فاينل", "حضور"]
GRADE_CATEGORIES = [c for c in CATEGORIES if c != "حضور"]

# التوزيع الافتراضي للدرجات (المجموع 100)
DEFAULT_WEIGHTS = {
    "شفوي": 10, "عملي": 10, "كويزات": 5, "أسايمنت": 5,
    "ميدتيرم": 15, "فاينل": 50, "حضور": 5,
}

# نسبة الغياب اللي بعدها فيه خطر الحرمان
MAX_ABSENCE_PERCENT = 25
