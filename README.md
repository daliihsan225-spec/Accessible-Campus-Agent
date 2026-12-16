# Accessible-Campus-Agent (P08) - تحسين الوصول للأشخاص ذوي الإعاقة

وكيل ذكي يقارن قياسات ميدانية لمسارات الحرم الجامعي (منحدرات، أبواب، ممرات، مصاعد، عتبات) بحدود مرجعية،
ويحدد هل المسار بين نقطتين متاح بالكامل، ويصدر **تقرير تدقيق** وقائمة **إصلاحات مرتبة**.
مسؤول المستخدم: الشعبة الهندسية وشؤون الطلبة. *هذا فحص أولي وليس شهادة مطابقة. البيانات مصطنعة/تجريبية.*

## التشغيل (Windows + VS Code)
```
python -m venv .venv
.venv\Scripts\activate
pip install -r requirements.txt
python check_setup.py
pytest
streamlit run main.py
```

## الهيكل
| المسار | وظيفته |
|---|---|
| `main.py` | واجهة Streamlit (اسم، مرحلة، كلية، محادثة، تقرير) |
| `src/config.py` | المسارات والحدود الافتراضية والكليات |
| `src/db.py` | إنشاء SQLite من `data/schema.sql` |
| `src/tools.py` | الدوال السبع: calculate_slope, check_door_width, check_corridor_width, get_building_info, find_nearest_location, find_accessible_route, generate_report |
| `src/agent.py` | حلقة الوكيل + نموذج لغوي (Groq/Ollama) (حد أقصى 5 دورات) |
| `data/` | schema.sql وقاعدة campus.db (تُنشأ محلياً) |
| `tests/` | اختبارات (TC-01..TC-06) |
| `docs/` | وثائق وتوزيع المهام |

## الحالة
- [x] الهيكل والبيئة | [x] الدوال السبع + اختبارات TC-01..TC-06 | [x] حلقة الوكيل | [x] واجهة أولية
- [ ] استبدال schema.sql بتصميم فاطمة | [ ] ربط واجهة الفريق (main.py) | [ ] تجربة مع نموذج حقيقي | [ ] قياس الأزمنة (NFR-04)
- البيانات في `data/seed_demo.sql` مصطنعة للتجربة فقط.

## تشغيل الوكيل مع نموذج
اضبطي مفتاح Groq في متغير بيئة (لا تكتبيه في ملف): `set LLM_API_KEY=...` ثم `streamlit run main.py`.

## العمل على Git
فرع لكل ميزة (`feature/...`) ثم Pull Request ومراجعة زميلة. لا ترفعوا `.env` أو مفاتيح API.
