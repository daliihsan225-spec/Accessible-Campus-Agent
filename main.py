"""الواجهة (Streamlit).  التشغيل:  streamlit run main.py
هذا ملف مثال يوضح الربط. إن وصلكِ main.py من زميلتكِ فاستبدلي به هذا الملف، وأبقي سطر الربط:
    from src.agent import run_agent
    out = run_agent(سؤال, faculty=..., name=..., stage=..., history=...)
    out["answer"]  # النص   |   out["steps"]  # الأدوات المستخدمة
"""
import os

import streamlit as st

from src.agent import run_agent
from src.config import FACULTIES
from src.db import init_db
from src.tools import approve_report, generate_report

st.set_page_config(page_title="Accessible Campus Agent", page_icon="♿", layout="wide")
init_db(seed=True)                       # يُنشئ القاعدة التجريبية إن لم تكن موجودة (آمن للتكرار)

# ---- أول شيء: نسأل الاسم والمرحلة والكلية ----
with st.sidebar:
    st.header("بياناتك")
    name = st.text_input("الاسم")
    stage = st.selectbox("المرحلة", ["الأولى", "الثانية", "الثالثة", "الرابعة", "الخامسة"])
    faculty = st.selectbox("الكلية", FACULTIES)
    role = st.radio("الدور", ["مدقق/مشاهد", "مهندس الشعبة"])
    pin = st.text_input("رمز المهندس", type="password") if role == "مهندس الشعبة" else ""
    is_engineer = role == "مهندس الشعبة" and pin == os.environ.get("ADMIN_PIN", "1234")

if not name:
    st.info("أدخلي الاسم في الشريط الجانبي للبدء.")
    st.stop()

if st.session_state.get("who") != (name, faculty):     # محادثة جديدة عند تغيير المستخدم
    st.session_state.who, st.session_state.history = (name, faculty), []

tab_chat, tab_report = st.tabs(["المحادثة", "التقرير"])

with tab_chat:
    for m in st.session_state.history:
        with st.chat_message(m["role"]):
            st.markdown(m["content"])
    q = st.chat_input("مثال: كيف أصل من Main Gate إلى Third Faculty؟")
    if q:
        with st.chat_message("user"):
            st.markdown(q)
        with st.chat_message("assistant"):
            try:
                with st.spinner("الوكيل يعمل..."):
                    out = run_agent(q, faculty=faculty, name=name, stage=stage,
                                    history=st.session_state.history[-6:])
                answer = out["answer"] or "(لا جواب)"
                st.markdown(answer)
                for s in out["steps"]:
                    with st.expander(f"أداة: {s['tool']}"):
                        st.json({"arguments": s["arguments"], "result": s["result"]})
            except Exception as e:
                answer = f"تعذّر تشغيل الوكيل: {e}"
                st.error(answer)
        st.session_state.history += [{"role": "user", "content": q}, {"role": "assistant", "content": answer}]

with tab_report:
    rep = generate_report(faculty)
    st.markdown(rep["report"])
    st.download_button("تحميل التقرير", rep["report"], "access_report.md")
    if st.button("اعتماد التقرير"):
        r = approve_report("engineer" if is_engineer else "auditor", name)
        st.success(f"اعتمده {r['approved_by']} في {r['approved_at']}") if r["ok"] else st.error(r["error"])
