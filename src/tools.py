"""الدوال السبع التي طلبتها إيلاف. الحسابات والقواعد هنا في Python وليس في النموذج اللغوي.

بسيطة (بلا قاعدة):  calculate_slope, check_door_width, check_corridor_width
بالقاعدة:           get_building_info, find_nearest_location, find_accessible_route, generate_report
ولا يعتمد التقرير إلا على سجلات القاعدة (NFR-05). كل دالة ترجع dict فيه ok أو error.
"""
import heapq
import math
from datetime import datetime

from . import config
from .db import get_conn

DISCLAIMER = "فحص أولي وليس شهادة مطابقة."
CM_PER_INCH = 2.54


def _limit(element, parameter, conn=None):
    """يقرأ الحد من جدول standards إن وُجد، وإلا من الإعدادات الافتراضية."""
    if conn is not None:
        row = conn.execute("SELECT limit_value FROM standards WHERE element=? AND parameter=?",
                           (element, parameter)).fetchone()
        if row:
            return row[0]
    return next(s[3] for s in config.DEFAULT_STANDARDS if s[1] == element and s[2] == parameter)


def _num(v):
    return v is not None and not isinstance(v, bool) and isinstance(v, (int, float))


# ------------------------------------------------------------------ دوال الحساب (بلا قاعدة)
def calculate_slope(rise_cm, run_cm, limit=None):
    """الميل % = الارتفاع ÷ الطول × 100، يُقرَّب لمنزلة واحدة. قياس ناقص => incomplete (لا نخمّن)."""
    limit = limit if limit is not None else _limit("ramp", "slope_percent_max")
    if not _num(rise_cm) or not _num(run_cm) or rise_cm < 0 or run_cm <= 0:
        return {"status": "incomplete", "slope_percent": None,
                "message": "قياس ناقص أو غير صالح: أدخلي الارتفاع (>=0) والطول الأفقي (>0) بالسنتيمتر."}
    slope = round(rise_cm / run_cm * 100, 1)
    ok = slope <= limit
    return {"status": "compliant" if ok else "non_compliant", "slope_percent": slope, "limit": limit,
            "message": f"الميل {slope}% {'مطابق' if ok else 'غير مطابق'} (الحد {limit}%)."}


def _width_check(width, unit, limit, what):
    if unit != "cm":                       # TC-05: عرض بالإنش أو غيره => رفض مع رسالة تصحيح
        hint = f" (القيمة بالسنتيمتر تساوي تقريباً {round(width * CM_PER_INCH, 1)})" \
            if unit in ("in", "inch") and _num(width) else ""
        return {"status": "rejected", "message": f"الوحدة '{unit}' غير مقبولة. أدخلي {what} بالسنتيمتر (cm){hint}."}
    if not _num(width) or width <= 0:
        return {"status": "incomplete", "message": f"قياس ناقص أو غير صالح: أدخلي {what} بالسنتيمتر (قيمة أكبر من 0)."}
    ok = width >= limit
    return {"status": "compliant" if ok else "non_compliant", "width_cm": width, "limit": limit,
            "message": f"{what} {width} سم {'مطابق' if ok else 'غير مطابق'} (الحد الأدنى {limit} سم)."}


def check_door_width(width, unit="cm"):
    return _width_check(width, unit, _limit("door", "clear_width_cm_min"), "عرض الباب الصافي")


def check_corridor_width(width, unit="cm"):
    return _width_check(width, unit, _limit("corridor", "clear_width_cm_min"), "عرض الممر الصافي")


# ------------------------------------------------------------------ تقييم مقطع من القاعدة
def evaluate_segment(conn, seg):
    """يرجع (status, [أسباب]) لمقطع: compliant / non_compliant / incomplete."""
    t = seg["type"]
    if t == "step":
        return "non_compliant", ["درج بلا بديل"]
    m = conn.execute("SELECT * FROM measurements WHERE segment_id=? ORDER BY rowid DESC LIMIT 1",
                     (seg["segment_id"],)).fetchone()
    if m is None:
        return "incomplete", ["لا توجد قياسات لهذا المقطع"]
    reasons, missing = [], []
    if t == "ramp":
        r = calculate_slope(m["rise_cm"], m["run_cm"], _limit("ramp", "slope_percent_max", conn))
        (missing if r["status"] == "incomplete" else reasons if r["status"] == "non_compliant" else []
         ).append(r["message"])
        if m["rise_cm"] and m["rise_cm"] > _limit("ramp", "handrail_required_if_rise_cm_over", conn):
            if m["handrail"] is None:
                missing.append("لم يُقاس وجود الدرابزين")
            elif m["handrail"] == "no":
                reasons.append("درابزين مطلوب (الارتفاع أكبر من الحد)")
    elif t in ("door", "corridor", "sidewalk"):
        el = "door" if t == "door" else "corridor"
        w = m["clear_width_cm"]
        if not _num(w):
            missing.append("عرض صافٍ غير مقاس")
        elif w < _limit(el, "clear_width_cm_min", conn):
            reasons.append(f"العرض {w} سم أقل من الحد {_limit(el, 'clear_width_cm_min', conn)} سم")
        th = m["threshold_mm"]
        if _num(th) and th > _limit("threshold", "height_mm_max", conn):
            reasons.append(f"العتبة {th} ملم أعلى من الحد")
    elif t == "elevator":
        pass                                # لا قاعدة رقمية للمصعد في ملف المشروع؛ يكفي وجود قياس (افتراض يُراجَع)
    if m["surface"] in ("slippery", "gravel"):
        reasons.append("سطح غير ثابت")
    if reasons:
        return "non_compliant", reasons
    if missing:
        return "incomplete", missing
    return "compliant", []


# ------------------------------------------------------------------ دوال القاعدة
def _point(conn, name):
    n = str(name or "").strip().lower()
    return conn.execute("SELECT * FROM points WHERE lower(name)=?", (n,)).fetchone() or \
        conn.execute("SELECT * FROM points WHERE lower(name) LIKE ? ORDER BY point_id LIMIT 1",
                     (f"%{n}%",)).fetchone() if n else None


def get_building_info(name, db_path=None):
    conn = get_conn(db_path)
    try:
        p = _point(conn, name)
        if p is None:
            return {"error": f"المكان '{name}' غير موجود. الأماكن: " +
                    "، ".join(r[0] for r in conn.execute("SELECT name FROM points"))}
        segs = conn.execute("SELECT * FROM segments WHERE from_point=? OR to_point=?",
                            (p["point_id"], p["point_id"])).fetchall()
        rows = []
        for s in segs:
            st, why = evaluate_segment(conn, s)
            rows.append({"segment_id": s["segment_id"], "type": s["type"], "status": st, "reasons": why})
        return {"ok": True, "point": dict(p), "segments": rows,
                "source": f"points#{p['point_id']}, segments, measurements"}
    finally:
        conn.close()


def find_nearest_location(latitude, longitude, db_path=None):
    """أقرب نقطة حسب GPS (مسافة هافرساين بالأمتار)."""
    if not _num(latitude) or not _num(longitude) or not (-90 <= latitude <= 90 and -180 <= longitude <= 180):
        return {"error": "إحداثيات غير صالحة: خط العرض بين -90 و90 وخط الطول بين -180 و180."}
    conn = get_conn(db_path)
    try:
        best = None
        for p in conn.execute("SELECT * FROM points WHERE lat IS NOT NULL AND lon IS NOT NULL"):
            f1, f2 = math.radians(latitude), math.radians(p["lat"])
            a = math.sin((f2 - f1) / 2) ** 2 + math.cos(f1) * math.cos(f2) * \
                math.sin(math.radians(p["lon"] - longitude) / 2) ** 2
            d = 6371000 * 2 * math.asin(math.sqrt(a))
            if best is None or d < best[0]:
                best = (d, p)
        if best is None:
            return {"error": "لا توجد نقاط بإحداثيات في القاعدة."}
        return {"ok": True, "name": best[1]["name"], "distance_m": round(best[0], 1),
                "source": f"points#{best[1]['point_id']}"}
    finally:
        conn.close()


def _dijkstra(graph, start, end):
    dist, prev, pq = {start: 0.0}, {}, [(0.0, start)]
    while pq:
        d, u = heapq.heappop(pq)
        if u == end:
            break
        if d > dist.get(u, math.inf):
            continue
        for v, w, sid in graph.get(u, []):
            if d + w < dist.get(v, math.inf):
                dist[v], prev[v] = d + w, (u, sid)
                heapq.heappush(pq, (d + w, v))
    if end not in dist:
        return None
    path, segs, u = [end], [], end
    while u != start:
        u, sid = prev[u]
        path.append(u); segs.append(sid)
    return path[::-1], segs[::-1], dist[end]


def find_accessible_route(start, end, db_path=None):
    """أقصر مسار كل مقاطعه مطابقة. وإن لم يوجد: يذكر العوائق على أقصر مسار ويقترح الإصلاح."""
    conn = get_conn(db_path)
    try:
        a, b = _point(conn, start), _point(conn, end)
        for q, p in ((start, a), (end, b)):
            if p is None:
                return {"error": f"المكان '{q}' غير موجود في القاعدة."}
        status, full, ok_graph = {}, {}, {}
        for s in conn.execute("SELECT * FROM segments"):
            st, why = evaluate_segment(conn, s)
            status[s["segment_id"]] = (st, why, s["type"])
            w = s["length_m"] if _num(s["length_m"]) and s["length_m"] > 0 else 1.0
            for u, v in ((s["from_point"], s["to_point"]), (s["to_point"], s["from_point"])):
                full.setdefault(u, []).append((v, w, s["segment_id"]))
                if st == "compliant":
                    ok_graph.setdefault(u, []).append((v, w, s["segment_id"]))
        names = {r[0]: r[1] for r in conn.execute("SELECT point_id, name FROM points")}
        res = _dijkstra(ok_graph, a["point_id"], b["point_id"])
        if res:
            path, segs, total = res
            return {"ok": True, "accessible": True, "from": a["name"], "to": b["name"],
                    "path": [names[p] for p in path], "segments": segs, "length_m": round(total, 1),
                    "source": "segments#" + ",".join(map(str, segs)) + " (كلها compliant)"}
        any_res = _dijkstra(full, a["point_id"], b["point_id"])
        if not any_res:
            return {"ok": True, "accessible": False, "from": a["name"], "to": b["name"],
                    "blockers": [], "message": "لا يوجد أي مسار بين النقطتين في الشبكة."}
        _, segs, _ = any_res
        blockers = [{"segment_id": s, "type": status[s][2], "status": status[s][0], "reasons": status[s][1]}
                    for s in segs if status[s][0] != "compliant"]
        return {"ok": True, "accessible": False, "from": a["name"], "to": b["name"], "blockers": blockers,
                "message": "الطريق غير متاح بالكامل. العوائق على أقصر مسار موصوفة في blockers.",
                "source": "segments#" + ",".join(str(x["segment_id"]) for x in blockers)}
    finally:
        conn.close()


def rank_fixes(db_path=None):
    cost = {"low": 1, "medium": 2, "high": 3}
    conn = get_conn(db_path)
    try:
        rows = [dict(r) for r in conn.execute("SELECT * FROM fixes WHERE status='open'")]
    finally:
        conn.close()
    rows.sort(key=lambda r: (-(r["routes_affected"] or 0), cost.get(r["est_cost_level"], 9)))
    return rows


def generate_report(faculty=None, db_path=None):
    """تقرير Markdown. كل رقم مصدره جدول مذكور تحت القسم. غير معتمد حتى يعتمده المهندس."""
    conn = get_conn(db_path)
    try:
        q = "SELECT * FROM points" + (" WHERE faculty LIKE ?" if faculty else "")
        pts = conn.execute(q, (f"%{faculty}%",) if faculty else ()).fetchall()
        segs = conn.execute("SELECT * FROM segments").fetchall()
        ev = {s["segment_id"]: evaluate_segment(conn, s) for s in segs}
    finally:
        conn.close()
    cnt = {k: sum(1 for st, _ in ev.values() if st == k) for k in ("compliant", "non_compliant", "incomplete")}
    L = [f"# تقرير تدقيق الوصول", f"- التاريخ: {datetime.now():%Y-%m-%d %H:%M}",
         f"- النطاق: {faculty or 'كل الحرم'}", f"- الحالة: غير معتمد (يعتمده مهندس الشعبة)", f"- ملاحظة: {DISCLAIMER}", "",
         "## ملخص المقاطع", f"- مطابقة: {cnt['compliant']} | غير مطابقة: {cnt['non_compliant']} | قياس ناقص: {cnt['incomplete']}",
         f"- المجموع: {len(segs)}", "_المصدر: جدول segments + measurements + standards_", "",
         "## تفاصيل المقاطع غير المتاحة"]
    bad = [(s, ev[s["segment_id"]]) for s in segs if ev[s["segment_id"]][0] != "compliant"]
    L += [f"- مقطع #{s['segment_id']} ({s['type']}): {'، '.join(why)}" for s, (_, why) in bad] or ["- لا يوجد."]
    L += ["_المصدر: segments + measurements_", "", "## الأماكن في النطاق"]
    L += [f"- {p['name']} ({p['kind']})" for p in pts] or ["- لا يوجد."]
    L += ["_المصدر: points_", "", "## الإصلاحات المرتبة (بعدد المسارات المتأثرة ثم الكلفة)"]
    L += [f"{i}. مقطع #{f['segment_id']}: {f['issue']} | مسارات: {f['routes_affected']} | كلفة: {f['est_cost_level']}"
          for i, f in enumerate(rank_fixes(db_path), 1)] or ["- لا يوجد."]
    L += ["_المصدر: fixes_"]
    return {"ok": True, "report": "\n".join(L), "counts": cnt}


def approve_report(role, approver="-"):
    """الاعتماد للمهندس فقط (TC-06). لا تُعرَّض هذه الدالة للوكيل، تستدعيها الواجهة بعد التحقق من الدور."""
    if role != "engineer":
        return {"ok": False, "error": "رفض الصلاحية: اعتماد التقرير لمهندس الشعبة فقط."}
    return {"ok": True, "approved_by": approver, "approved_at": datetime.now().strftime("%Y-%m-%d %H:%M:%S")}


# ------------------------------------------------------------------ ربط الأدوات بالنموذج
def _schema(name, desc, props, required):
    return {"type": "function", "function": {"name": name, "description": desc, "parameters": {
        "type": "object", "properties": props, "required": required}}}


_N, _S = {"type": "number"}, {"type": "string"}
TOOL_SCHEMAS = [
    _schema("calculate_slope", "يحسب ميل المنحدر % ويقارنه بالحد (الأبعاد بالسنتيمتر).",
            {"rise_cm": _N, "run_cm": _N}, ["rise_cm", "run_cm"]),
    _schema("check_door_width", "يفحص عرض الباب الصافي (بالسنتيمتر cm فقط).",
            {"width": _N, "unit": {"type": "string", "enum": ["cm", "in"]}}, ["width"]),
    _schema("check_corridor_width", "يفحص عرض الممر الصافي (بالسنتيمتر cm فقط).",
            {"width": _N, "unit": {"type": "string", "enum": ["cm", "in"]}}, ["width"]),
    _schema("get_building_info", "معلومات مكان (بوابة/مبنى/قاعة) وحالة مقاطعه.", {"name": _S}, ["name"]),
    _schema("find_nearest_location", "أقرب مكان لإحداثيات GPS.", {"latitude": _N, "longitude": _N},
            ["latitude", "longitude"]),
    _schema("find_accessible_route", "أقصر مسار متاح بالكامل بين مكانين، أو سبب عدم توفره.",
            {"start": _S, "end": _S}, ["start", "end"]),
    _schema("generate_report", "ينشئ تقرير تدقيق (اختيارياً لكلية محددة).", {"faculty": _S}, []),
]
TOOLS = {f.__name__: f for f in (calculate_slope, check_door_width, check_corridor_width, get_building_info,
                                 find_nearest_location, find_accessible_route, generate_report)}


def dispatch(name, arguments):
    """ينفذ أداة بالاسم. اسم مجهول أو وسائط خاطئة => error واضح، لا استثناء."""
    fn = TOOLS.get(name)
    if fn is None:
        return {"error": f"أداة غير معروفة: {name}"}
    try:
        return fn(**(arguments or {}))
    except TypeError as e:
        return {"error": f"وسائط غير صحيحة للأداة {name}: {e}"}
    except Exception as e:              # لا نُسقط الوكيل؛ نعيد الخطأ كما هو
        return {"error": f"فشل تنفيذ {name}: {e}"}
