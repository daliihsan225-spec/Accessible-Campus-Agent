"""واجهة Streamlit (هيكل أولي).  التشغيل:  streamlit run app.py
تسأل أولاً: الاسم + المرحلة + الكلية، ثم تفتح المحادثة."""
import streamlit as st

from src.config import FACULTIES
from src.tools import check_slope

st.set_page_config(page_title="تحسين الوصول", page_icon="♿")
st.title("♿ تدقيق مسارات الوصول - P08")

with st.sidebar:
    name = st.text_input("الاسم")
    stage = st.selectbox("المرحلة", ["الأولى", "الثانية", "الثالثة", "الرابعة", "الخامسة"])
    faculty = st.selectbox("الكلية", FACULTIES)

if not name:
    st.info("أدخلي الاسم في الشريط الجانبي للبدء.")
    st.stop()

st.write(f"مرحباً {name} - {faculty} - المرحلة {stage}")
st.subheader("تجربة أولية: حساب ميل منحدر")
rise = st.number_input("الارتفاع (سم)", min_value=0.0, value=30.0)
run = st.number_input("الطول الأفقي (سم)", min_value=0.0, value=360.0)
if st.button("احسب"):
    st.write(check_slope(rise, run)["message"])
