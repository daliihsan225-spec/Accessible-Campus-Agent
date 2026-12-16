import streamlit as st
from src.agent import run_agent
st.set_page_config(page_title="Campus Access Agent", layout="wide")
left_col, right_col = st.columns([1, 1.3], gap="large")
BUILDINGS = {
    "Building B1 (Engineering)": {
        "Ground Floor": ["Hall 101", "Hall 102"],
        "Floor 1": ["Hall 201", "Hall 202"],
        "Floor 2": ["Hall 301", "Hall 302"],
        "Elevators": ["Elevator E1 (مصعد E1 - يعمل)", "Elevator E2 (مصعد E2 - معطل)"],
    },
    "Building B2 (Administration & Economics)": {
        "Ground Floor": ["Hall B2-101", "Hall B2-102"],
        "Floor 1": ["Hall B2-201", "Hall B2-202"],
        "Floor 2": ["Hall B2-301", "Hall B2-302"],
        "Elevators": ["Elevator B2-E1 (مصعد B2-E1 - يعمل)"],
    },
}
with left_col:
    st.title("Campus Access Agent")
    st.write("Smart campus navigation assistant supporting accessible routes and elevator status awareness across campus buildings.")
    st.caption("Current preview includes Building B1 (Engineering) and Building B2 (Administration & Economics) with live elevator status.")


with right_col:
    with st.container(border=True):
        st.subheader("Access & Navigation Request")
        student_name = st.text_input("Student Name (الاسم)")
        college = st.selectbox(
            "College (الكلية)",
            [
                "Engineering (الهندسة)",
                "Administration & Economics (الإدارة والاقتصاد)",
                "Other (أخرى)",
            ],)

        stage = st.selectbox(
            "Academic Stage (المرحلة)",
            ["Stage 1", "Stage 2", "Stage 3", "Stage 4", "Stage 5"],
        )
        building = st.selectbox("Building (البناية)", list(BUILDINGS.keys()))

        floors = [f for f in BUILDINGS[building] if f != "Elevators"]
        start_floor = st.selectbox("Starting Floor (طابق البداية)", floors)
        start_point = st.selectbox(
            "Starting Point (نقطة البداية)", BUILDINGS[building][start_floor]
        )
        target_floor = st.selectbox("Target Floor (طابق الوجهة)", floors)
        room = st.selectbox(
            "Target Room / Hall (الغرفة / القاعة)", BUILDINGS[building][target_floor]
        )
        done_clicked = st.button("Done", type="primary")


if done_clicked:
    same_place = (start_floor, start_point) == (target_floor, room)
    if same_place:
        st.error("Starting point and destination cannot be the same.")
    else:
        st.success("Your navigation request has been processed successfully.")
        st.write(f"*Name:* {student_name or 'Not provided'}")
        st.write(f"*College:* {college}")
        st.write(f"*Stage:* {stage}")
        st.write(f"*Building:* {building}")
        st.write(f"*Starting Floor:* {start_floor}")
        st.write(f"*Starting Point:* {start_point}")
        st.write(f"*Target Floor:* {target_floor}")
        st.write(f"*Target Room / Hall:* {room}")

        if start_floor != target_floor:
            lifts = BUILDINGS[building]["Elevators"]
            working = [l for l in lifts if "معطل" not in l]
            faulty = [l for l in lifts if "معطل" in l]
            if working:
                st.info(f"Route from {start_floor} to {target_floor}: use a working elevator.")
                for l in working:
                    st.success(l)
            else:
                st.warning(f"Route from {start_floor} to {target_floor}: no working elevator is available.")
            for l in faulty:
                st.warning(l)
        else:
            st.info(f"{start_floor} route: Navigate via the corridor and check access points.")

        st.success(f"تم تأكيد الطلب: من {start_point} ({start_floor} - {building}) إلى {room} ({target_floor}).")
