"""إعدادات المشروع: المسارات والحدود المرجعية الافتراضية (من ملف الدكتورة، البند 6).
الحدود تُراجع مع الشعبة الهندسية ويُكتب مصدرها في حقل source."""
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
DB_PATH = ROOT / "data" / "campus.db"
SCHEMA_PATH = ROOT / "data" / "schema.sql"

FACULTIES = ["هندسة الذكاء الاصطناعي", "الأمن السيبراني", "كلية ثالثة (فيها مصعد)"]  # عدّلوها حسب كلياتكم

DEFAULT_STANDARDS = [  # (rule_id, element, parameter, limit, unit, source)
    ("R1", "ramp", "slope_percent_max", 8.3, "%", "افتراضي - يُراجع مع الشعبة"),
    ("R2", "door", "clear_width_cm_min", 82, "cm", "افتراضي - يُراجع مع الشعبة"),
    ("R3", "corridor", "clear_width_cm_min", 90, "cm", "افتراضي - يُراجع مع الشعبة"),
    ("R4", "threshold", "height_mm_max", 13, "mm", "افتراضي - يُراجع مع الشعبة"),
    ("R5", "ramp", "handrail_required_if_rise_cm_over", 15, "cm", "افتراضي - يُراجع مع الشعبة"),
]
