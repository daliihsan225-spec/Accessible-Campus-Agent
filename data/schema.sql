-- مسودة الجداول (ملف الدكتورة، البند 4) + إحداثيات GPS. تُستبدل بتصميم فاطمة عند وصوله.
CREATE TABLE IF NOT EXISTS points (
  point_id INTEGER PRIMARY KEY, name TEXT NOT NULL UNIQUE,
  kind TEXT CHECK(kind IN ('gate','building','hall','parking')), faculty TEXT,
  lat REAL, lon REAL);
CREATE TABLE IF NOT EXISTS segments (
  segment_id INTEGER PRIMARY KEY,
  from_point INTEGER NOT NULL REFERENCES points(point_id),
  to_point INTEGER NOT NULL REFERENCES points(point_id),
  type TEXT CHECK(type IN ('ramp','door','corridor','elevator','step','sidewalk')),
  length_m REAL);
CREATE TABLE IF NOT EXISTS measurements (
  segment_id INTEGER NOT NULL REFERENCES segments(segment_id),
  rise_cm REAL, run_cm REAL, clear_width_cm REAL, threshold_mm REAL,
  handrail TEXT CHECK(handrail IN ('yes','no')),
  surface TEXT CHECK(surface IN ('firm','slippery','gravel')),
  measured_by TEXT, measured_at TEXT);
CREATE TABLE IF NOT EXISTS standards (
  rule_id TEXT PRIMARY KEY, element TEXT, parameter TEXT, limit_value REAL, unit TEXT, source TEXT);
CREATE TABLE IF NOT EXISTS fixes (
  fix_id INTEGER PRIMARY KEY, segment_id INTEGER REFERENCES segments(segment_id), issue TEXT,
  est_cost_level TEXT CHECK(est_cost_level IN ('low','medium','high')),
  routes_affected INTEGER, status TEXT DEFAULT 'open');
