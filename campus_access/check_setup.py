"""يتأكد أن المشروع يعمل على جهازك:  python check_setup.py"""
import sys

print("Python:", sys.version.split()[0])
assert sys.version_info >= (3, 9), "المطلوب Python 3.9 أو أحدث"
for m in ("streamlit", "pandas", "pytest", "sqlite3"):
    try:
        __import__(m); print("OK  ", m)
    except ImportError:
        print("ناقص", m, "-> pip install -r requirements.txt")
from src.db import init_db
print("قاعدة البيانات:", init_db())
from src.tools import check_slope
print("TC-01:", check_slope(30, 360)["message"])
print("TC-02:", check_slope(30, 250)["message"])
print("كل شيء يعمل ✅")
