"""أدوات الوكيل. الحسابات والقواعد في Python وليس في النموذج اللغوي.
المنجز الآن: check_slope (يغطي TC-01 وTC-02). الباقي هيكل للتطوير (اسم صاحب كل جزء بجانبه)."""
from . import config

SLOPE_LIMIT = next(s[3] for s in config.DEFAULT_STANDARDS if s[0] == "R1")


def check_slope(rise_cm, run_cm, limit=SLOPE_LIMIT):
    """يحسب الميل % ويقارنه بالحد. بلا قياس => 'قياس ناقص' ولا يُعدّ متاحاً (لا نخمّن)."""
    if rise_cm is None or run_cm is None or run_cm <= 0:
        return {"status": "incomplete", "slope_percent": None,
                "message": "قياس ناقص: أدخلي الارتفاع والطول (الطول > 0)."}
    slope = round(rise_cm / run_cm * 100, 1)       # تقريب لمنزلة واحدة: 8.33 -> 8.3 (اتفقوا على القاعدة)
    ok = slope <= limit
    return {"status": "compliant" if ok else "non_compliant", "slope_percent": slope, "limit": limit,
            "message": f"الميل {slope}% {'مطابق' if ok else 'غير مطابق'} (الحد {limit}%)."}


def find_accessible_path(start, end):      # TODO: Dijkstra يتجاهل المقاطع غير المتاحة
    raise NotImplementedError


def rank_fixes():                           # TODO: ترتيب الإصلاحات بعدد المسارات مقابل مستوى الكلفة
    raise NotImplementedError


def build_audit_report(scope):              # TODO: تقرير يربط كل رقم بسجل أو حساب (NFR-05)
    raise NotImplementedError
