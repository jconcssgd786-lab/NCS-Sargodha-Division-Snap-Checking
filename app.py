import streamlit as st
import pandas as pd
import os

from dotenv import load_dotenv

from database import (
    init_db,
    create_user,
    authenticate_user,
    save_record,
    get_records,
    get_dashboard,
    audit_log
)

from nadra_api import verify_cnic, validate_cnic, mask_cnic

load_dotenv()

st.set_page_config(
    page_title="NCS Sargodha Snap Checking",
    page_icon="🛡️",
    layout="wide"
)

init_db()

st.markdown("""
<style>
.stApp {
    background-color: #f4f6fa;
}
h1 {
    color: #17365D;
}
[data-testid="stMetric"] {
    background: white;
    padding: 18px;
    border-radius: 10px;
}
</style>
""", unsafe_allow_html=True)


def bootstrap_admin():

    username = os.getenv("BOOTSTRAP_ADMIN_USERNAME")
    password = os.getenv("BOOTSTRAP_ADMIN_PASSWORD")

    if username and password:
        try:
            create_user(username, password, "admin")
        except Exception:
            pass


bootstrap_admin()


def login():

    st.title("NCS SARGODHA DIVISION")
    st.subheader("SMART SNAP CHECKING SYSTEM")

    with st.form("login_form"):

        username = st.text_input("Username")
        password = st.text_input("Password", type="password")

        submit = st.form_submit_button("LOGIN")

        if submit:

            user = authenticate_user(username, password)

            if user:
                st.session_state.user = user
                audit_log(username, "LOGIN", "Successful login")
                st.rerun()

            else:
                st.error("Invalid username or password")


if "user" not in st.session_state:

    login()
    st.stop()


user = st.session_state.user

st.sidebar.title("NCS SARGODHA")

st.sidebar.write(
    f"User: {user['username']}"
)

page = st.sidebar.radio(
    "MAIN MENU",
    [
        "Dashboard",
        "New Snap Checking",
        "Checking History",
        "Officer Records",
        "Reports",
        "User Management"
    ]
)

if st.sidebar.button("Logout"):

    audit_log(user["username"], "LOGOUT", "Logout")
    del st.session_state.user
    st.rerun()


st.title("NCS Sargodha Division")
st.caption("Smart Snap Checking Management System")


if page == "Dashboard":

    data = get_dashboard()

    c1, c2, c3 = st.columns(3)

    c1.metric("Total Checking", data["total"])
    c2.metric("Today's Checking", data["today"])
    c3.metric("Duplicate Alerts", data["duplicates"])

    st.subheader("District-wise Checking")

    district_df = pd.DataFrame(
        data["districts"],
        columns=["District", "Total Checking"]
    )

    if not district_df.empty:
        st.bar_chart(
            district_df.set_index("District")
        )

        st.dataframe(district_df, use_container_width=True)


elif page == "New Snap Checking":

    st.subheader("NEW SNAP CHECKING")

    with st.form("snap_form"):

        c1, c2 = st.columns(2)

        cnic = c1.text_input(
            "CNIC Number",
            max_chars=13
        )

        district = c2.selectbox(
            "District",
            ["Sargodha", "Khushab", "Mianwali", "Bhakkar"]
        )

        station = st.selectbox(
            "NCS Station",
            [
                "NCS Sargodha",
                "NCS Khushab",
                "NCS Mianwali",
                "NCS Bhakkar"
            ]
        )

        location = st.text_input("Naka Location")

        officer = st.text_input("Officer Name")
        pcnf = st.text_input("PCNF Number")
        rank = st.text_input("Rank")

        purpose = st.selectbox(
            "Checking Purpose",
            [
                "Routine Snap Checking",
                "Naka Checking",
                "Specific Information",
                "Other"
            ]
        )

        remarks = st.text_area("Official Remarks")

        st.markdown("### GPS Coordinates")

        c3, c4 = st.columns(2)

        latitude = c3.text_input("Latitude")
        longitude = c4.text_input("Longitude")

        submit = st.form_submit_button(
            "VERIFY AND SAVE",
            use_container_width=True
        )

    if submit:

        if not validate_cnic(cnic):
            st.error("Enter a valid 13-digit CNIC.")

        elif not location or not officer:
            st.error("Naka location and officer name are required.")

        else:

            result = verify_cnic(cnic)

            existing = get_records(cnic=cnic)

            duplicate = len(existing) > 0

            try:
                lat = float(latitude) if latitude else None
                lon = float(longitude) if longitude else None
            except ValueError:
                lat, lon = None, None

            record = {
                "cnic": cnic,
                "district": district,
                "station": station,
                "location": location,
                "officer": officer,
                "pcnf": pcnf,
                "rank": rank,
                "purpose": purpose,
                "remarks": remarks,
                "latitude": lat,
                "longitude": lon,
                "verification_status": result["status"],
                "verification_reference": result.get("reference"),
                "verification_mode": result["mode"],
                "duplicate_alert": int(duplicate),
                "created_by": user["username"]
            }

            record_id = save_record(record)

            audit_log(
                user["username"],
                "NEW_SNAP_CHECK",
                f"Record ID {record_id}; CNIC {mask_cnic(cnic)}"
            )

            st.success(
                f"Record saved successfully. ID: {record_id}"
            )

            st.info(
                f"Verification: {result['status']} | "
                f"Mode: {result['mode']}"
            )

            st.write(result["message"])

            if duplicate:
                st.warning(
                    "DUPLICATE CNIC ALERT: Previous checking record exists."
                )


elif page == "Checking History":

    st.subheader("SNAP CHECKING HISTORY")

    c1, c2, c3 = st.columns(3)

    cnic = c1.text_input("Search CNIC")
    district = c2.selectbox(
        "District",
        ["All", "Sargodha", "Khushab", "Mianwali", "Bhakkar"]
    )
    officer = c3.text_input("Officer Name")

    rows = get_records(
        cnic=cnic or None,
        district=None if district == "All" else district,
        officer=officer or None
    )

    if rows:

        df = pd.DataFrame(rows)

        df["cnic"] = df["cnic"].map(mask_cnic)

        st.dataframe(
            df,
            use_container_width=True,
            hide_index=True
        )

    else:
        st.info("No records found.")


elif page == "Officer Records":

    st.subheader("OFFICER-WISE RECORD")

    rows = get_records()

    if rows:

        df = pd.DataFrame(rows)

        report = df.groupby(
            ["officer", "pcnf", "district"]
        ).size().reset_index(name="Total Checking")

        st.dataframe(
            report,
            use_container_width=True,
            hide_index=True
        )

    else:
        st.info("No officer records available.")


elif page == "Reports":

    st.subheader("OFFICIAL REPORTS")

    rows = get_records()

    if rows:

        df = pd.DataFrame(rows)

        df["cnic"] = df["cnic"].map(mask_cnic)

        st.dataframe(
            df,
            use_container_width=True,
            hide_index=True
        )

        import io

        excel_buffer = io.BytesIO()

        df.to_excel(
            excel_buffer,
            index=False,
            engine="openpyxl"
        )

        st.download_button(
            "DOWNLOAD EXCEL REPORT",
            excel_buffer.getvalue(),
            "NCS_Snap_Checking.xlsx"
        )

        from reportlab.lib.pagesizes import landscape, A4
        from reportlab.platypus import SimpleDocTemplate, Table
        from reportlab.lib import colors

        pdf_buffer = io.BytesIO()

        doc = SimpleDocTemplate(
            pdf_buffer,
            pagesize=landscape(A4)
        )

        table_data = [
            df.columns.tolist()
        ] + df.fillna("").astype(str).values.tolist()

        table = Table(table_data, repeatRows=1)

        table.setStyle([
            ("BACKGROUND", (0, 0), (-1, 0), colors.navy),
            ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
            ("GRID", (0, 0), (-1, -1), 0.5, colors.grey)
        ])

        doc.build([table])

        st.download_button(
            "DOWNLOAD PDF REPORT",
            pdf_buffer.getvalue(),
            "NCS_Snap_Checking.pdf"
        )

    else:
        st.info("No report data available.")


elif page == "User Management":

    if user["role"] != "admin":
        st.error("Admin access required.")
        st.stop()

    st.subheader("CREATE NEW USER")

    with st.form("create_user"):

        username = st.text_input("Username")
        password = st.text_input(
            "Password (minimum 12 characters)",
            type="password"
        )

        role = st.selectbox(
            "User Role",
            ["operator", "admin"]
        )

        submit = st.form_submit_button("CREATE USER")

    if submit:

        try:

            create_user(
                username,
                password,
                role
            )

            st.success("User created successfully.")

        except Exception as e:

            st.error(str(e))
