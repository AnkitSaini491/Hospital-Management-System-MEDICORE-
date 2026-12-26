
import streamlit as st
import sqlite3
import pandas as pd
import plotly.express as px
from datetime import date

# ---------------- PAGE CONFIG ----------------
st.set_page_config(
    page_title="Hospital Management System",
    page_icon="🏥",
    layout="wide"
)

# ---------------- DATABASE ----------------
conn = sqlite3.connect("hospital.db", check_same_thread=False)
c = conn.cursor()

c.execute("""CREATE TABLE IF NOT EXISTS patients(
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    name TEXT, age INTEGER, gender TEXT,
    phone TEXT, disease TEXT
)""")

c.execute("""CREATE TABLE IF NOT EXISTS doctors(
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    name TEXT, specialization TEXT, phone TEXT
)""")

c.execute("""CREATE TABLE IF NOT EXISTS appointments(
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    patient TEXT, doctor TEXT, appointment_date TEXT,
    status TEXT
)""")

c.execute("""CREATE TABLE IF NOT EXISTS bills(
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    patient TEXT, amount REAL, status TEXT
)""")

c.execute("""CREATE TABLE IF NOT EXISTS beds(
    id INTEGER PRIMARY KEY,
    bed_type TEXT,
    status TEXT DEFAULT 'Available',
    patient TEXT
)""")

c.execute("""CREATE TABLE IF NOT EXISTS medicines(
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    name TEXT, quantity INTEGER, price REAL
)""")

c.execute("""CREATE TABLE IF NOT EXISTS lab_tests(
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    patient TEXT, test_name TEXT, status TEXT
)""")

c.execute("""CREATE TABLE IF NOT EXISTS staff(
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    name TEXT, role TEXT, phone TEXT
)""")

# Insert beds only when table is empty
if c.execute("SELECT COUNT(*) FROM beds").fetchone()[0] == 0:
    for i in range(1, 11):
        c.execute(
            "INSERT INTO beds(id, bed_type, status, patient) VALUES(?,?,?,?)",
            (i, "General", "Available", "")
        )

conn.commit()


# ---------------- HELPER FUNCTIONS ----------------
def run_query(query, values=()):
    c.execute(query, values)
    conn.commit()


def get_data(query):
    return pd.read_sql_query(query, conn)


def metric_card(title, value, icon):
    st.metric(label=f"{icon} {title}", value=value)


# ---------------- CUSTOM CSS ----------------
st.markdown("""
<style>
.stApp {
    background-color: #f4f7fb;
}
section[data-testid="stSidebar"] {
    background-color: #10243a;
}
section[data-testid="stSidebar"] * {
    color: white !important;
}
h1, h2, h3 {
    color: #10243a;
}
div[data-testid="stMetric"] {
    background: white;
    padding: 18px;
    border-radius: 12px;
    border: 1px solid #e5eaf0;
}
.stButton>button {
    background-color: #087f8c;
    color: white;
    border-radius: 8px;
    border: none;
}
</style>
""", unsafe_allow_html=True)


# ---------------- SIDEBAR ----------------
st.sidebar.title("🏥 MEDICORE")
st.sidebar.caption("Hospital Management System")
st.sidebar.divider()

page = st.sidebar.radio(
    "MAIN MENU",
    [
        "Dashboard",
        "Patients",
        "Doctors",
        "Appointments",
        "Billing",
        "Bed Management",
        "Pharmacy",
        "Laboratory",
        "Staff",
        "Analytics"
    ]
)

st.sidebar.divider()
st.sidebar.success("System Online")
st.sidebar.caption("Version 3.0")


# ==================================================
# DASHBOARD
# ==================================================
if page == "Dashboard":

    st.title("🏥 Hospital Dashboard")
    st.write("Welcome to MEDICORE Hospital Management System")
    st.divider()

    patients = c.execute("SELECT COUNT(*) FROM patients").fetchone()[0]
    doctors = c.execute("SELECT COUNT(*) FROM doctors").fetchone()[0]
    appointments = c.execute("SELECT COUNT(*) FROM appointments").fetchone()[0]
    revenue = c.execute(
        "SELECT COALESCE(SUM(amount),0) FROM bills WHERE status='Paid'"
    ).fetchone()[0]

    col1, col2, col3, col4 = st.columns(4)

    with col1:
        metric_card("Total Patients", patients, "👥")
    with col2:
        metric_card("Total Doctors", doctors, "👨‍⚕️")
    with col3:
        metric_card("Appointments", appointments, "📅")
    with col4:
        metric_card("Revenue", f"₹{revenue:,.0f}", "💰")

    st.divider()

    col1, col2 = st.columns(2)

    with col1:
        st.subheader("Appointment Overview")
        df = get_data(
            "SELECT status, COUNT(*) as total FROM appointments GROUP BY status"
        )
        if not df.empty:
            fig = px.pie(
                df, names="status", values="total",
                hole=0.5, title="Appointment Status"
            )
            st.plotly_chart(fig, use_container_width=True)
        else:
            st.info("No appointment records available.")

    with col2:
        st.subheader("Bed Availability")
        beds = get_data(
            "SELECT status, COUNT(*) as total FROM beds GROUP BY status"
        )
        fig = px.bar(
            beds, x="status", y="total",
            color="status", title="Bed Status"
        )
        st.plotly_chart(fig, use_container_width=True)

    st.subheader("Recent Patients")
    st.dataframe(
        get_data("SELECT * FROM patients ORDER BY id DESC LIMIT 5"),
        use_container_width=True
    )


# ==================================================
# PATIENTS
# ==================================================
elif page == "Patients":

    st.title("👥 Patient Management")

    with st.expander("➕ Register New Patient", expanded=True):
        with st.form("patient_form"):
            col1, col2 = st.columns(2)

            name = col1.text_input("Patient Name")
            age = col2.number_input("Age", 1, 120, 25)
            gender = col1.selectbox("Gender", ["Male", "Female", "Other"])
            phone = col2.text_input("Phone Number")
            disease = st.text_input("Disease / Problem")

            submit = st.form_submit_button("Register Patient")

            if submit:
                if name.strip():
                    run_query(
                        """INSERT INTO patients
                        (name, age, gender, phone, disease)
                        VALUES(?,?,?,?,?)""",
                        (name, age, gender, phone, disease)
                    )
                    st.success("Patient registered successfully!")
                else:
                    st.error("Please enter patient name.")

    st.subheader("Patient Records")

    search = st.text_input("Search Patient")

    df = get_data("SELECT * FROM patients")

    if search:
        df = df[df["name"].str.contains(search, case=False, na=False)]

    st.dataframe(df, use_container_width=True)

    if not df.empty:
        patient_id = st.number_input(
            "Enter Patient ID to delete", min_value=1, step=1
        )
        if st.button("Delete Patient"):
            linked = c.execute(
                """SELECT
                (SELECT COUNT(*) FROM appointments WHERE patient=(
                    SELECT name FROM patients WHERE id=?
                )) +
                (SELECT COUNT(*) FROM bills WHERE patient=(
                    SELECT name FROM patients WHERE id=?
                )) +
                (SELECT COUNT(*) FROM lab_tests WHERE patient=(
                    SELECT name FROM patients WHERE id=?
                ))""",
                (patient_id, patient_id, patient_id)
            ).fetchone()[0]

            if linked:
                st.error("Patient has linked records. Cannot delete.")
            else:
                run_query("DELETE FROM patients WHERE id=?", (patient_id,))
                st.success("Patient deleted.")
                st.rerun()


# ==================================================
# DOCTORS
# ==================================================
elif page == "Doctors":

    st.title("👨‍⚕️ Doctor Management")

    with st.form("doctor_form"):
        name = st.text_input("Doctor Name")
        specialization = st.selectbox(
            "Specialization",
            ["General Physician", "Cardiologist", "Neurologist",
             "Orthopedic", "Dermatologist", "Pediatrician"]
        )
        phone = st.text_input("Phone Number")

        if st.form_submit_button("Add Doctor"):
            if name.strip():
                run_query(
                    "INSERT INTO doctors(name,specialization,phone) VALUES(?,?,?)",
                    (name, specialization, phone)
                )
                st.success("Doctor added successfully!")
            else:
                st.error("Enter doctor name.")

    st.subheader("Available Doctors")
    st.dataframe(
        get_data("SELECT * FROM doctors"),
        use_container_width=True
    )


# ==================================================
# APPOINTMENTS
# ==================================================
elif page == "Appointments":

    st.title("📅 Appointment Management")

    patients = get_data("SELECT name FROM patients")
    doctors = get_data("SELECT name FROM doctors")

    if patients.empty or doctors.empty:
        st.warning("Please register at least one patient and one doctor first.")
    else:
        with st.form("appointment_form"):
            patient = st.selectbox("Select Patient", patients["name"].tolist())
            doctor = st.selectbox("Select Doctor", doctors["name"].tolist())
            appointment_date = st.date_input("Appointment Date", date.today())

            if st.form_submit_button("Book Appointment"):
                run_query(
                    """INSERT INTO appointments
                    (patient, doctor, appointment_date, status)
                    VALUES(?,?,?,?)""",
                    (patient, doctor, str(appointment_date), "Scheduled")
                )
                st.success("Appointment booked successfully!")

    st.subheader("Appointment Records")

    df = get_data("SELECT * FROM appointments")
    st.dataframe(df, use_container_width=True)

    if not df.empty:
        appointment_id = st.number_input(
            "Appointment ID", min_value=1, step=1
        )
        status = st.selectbox(
            "Update Status",
            ["Scheduled", "Completed", "Cancelled"]
        )

        if st.button("Update Appointment"):
            run_query(
                "UPDATE appointments SET status=? WHERE id=?",
                (status, appointment_id)
            )
            st.success("Appointment updated!")
            st.rerun()


# ==================================================
# BILLING
# ==================================================
elif page == "Billing":

    st.title("💳 Billing Management")

    patients = get_data("SELECT name FROM patients")

    if patients.empty:
        st.warning("Register a patient before generating a bill.")
    else:
        with st.form("billing_form"):
            patient = st.selectbox("Select Patient", patients["name"].tolist())
            amount = st.number_input("Bill Amount (₹)", min_value=0.0)
            status = st.selectbox("Payment Status", ["Paid", "Pending"])

            if st.form_submit_button("Generate Bill"):
                run_query(
                    "INSERT INTO bills(patient,amount,status) VALUES(?,?,?)",
                    (patient, amount, status)
                )
                st.success("Bill generated successfully!")

    st.subheader("Billing Records")
    df = get_data("SELECT * FROM bills")
    st.dataframe(df, use_container_width=True)

    if not df.empty:
        st.download_button(
            "Download Bills CSV",
            df.to_csv(index=False),
            "hospital_bills.csv",
            "text/csv"
        )


# ==================================================
# BED MANAGEMENT
# ==================================================
elif page == "Bed Management":

    st.title("🛏️ Bed Management")

    beds = get_data("SELECT * FROM beds")

    col1, col2 = st.columns(2)
    col1.metric("Total Beds", len(beds))
    col2.metric(
        "Available Beds",
        len(beds[beds["status"] == "Available"])
    )

    patients = get_data("SELECT name FROM patients")

    if not patients.empty:
        with st.form("bed_form"):
            available = beds[beds["status"] == "Available"]

            if not available.empty:
                bed_id = st.selectbox("Select Available Bed", available["id"])
                patient = st.selectbox("Select Patient", patients["name"])

                if st.form_submit_button("Assign Bed"):
                    run_query(
                        "UPDATE beds SET status=?, patient=? WHERE id=?",
                        ("Occupied", patient, int(bed_id))
                    )
                    st.success("Bed assigned successfully!")
                    st.rerun()
            else:
                st.warning("No beds available.")

    st.subheader("Bed Records")
    st.dataframe(get_data("SELECT * FROM beds"), use_container_width=True)

    occupied = beds[beds["status"] == "Occupied"]

    if not occupied.empty:
        bed_id = st.selectbox(
            "Select Bed to Release", occupied["id"]
        )

        if st.button("Release Bed"):
            run_query(
                "UPDATE beds SET status='Available', patient='' WHERE id=?",
                (int(bed_id),)
            )
            st.success("Bed released!")
            st.rerun()


# ==================================================
# PHARMACY
# ==================================================
elif page == "Pharmacy":

    st.title("💊 Pharmacy Management")

    with st.form("medicine_form"):
        name = st.text_input("Medicine Name")
        quantity = st.number_input("Quantity", min_value=0, step=1)
        price = st.number_input("Price (₹)", min_value=0.0)

        if st.form_submit_button("Add Medicine"):
            if name.strip():
                run_query(
                    "INSERT INTO medicines(name,quantity,price) VALUES(?,?,?)",
                    (name, quantity, price)
                )
                st.success("Medicine added successfully!")
            else:
                st.error("Enter medicine name.")

    st.subheader("Medicine Inventory")

    df = get_data("SELECT * FROM medicines")
    st.dataframe(df, use_container_width=True)

    if not df.empty:
        st.subheader("Update Stock")
        medicine_id = st.number_input(
            "Medicine ID", min_value=1, step=1
        )
        new_stock = st.number_input(
            "New Quantity", min_value=0, step=1
        )

        if st.button("Update Stock"):
            run_query(
                "UPDATE medicines SET quantity=? WHERE id=?",
                (new_stock, medicine_id)
            )
            st.success("Stock updated!")
            st.rerun()

        low_stock = df[df["quantity"] < 10]

        if not low_stock.empty:
            st.warning("Low Stock Alert")
            st.dataframe(low_stock, use_container_width=True)


# ==================================================
# LABORATORY
# ==================================================
elif page == "Laboratory":

    st.title("🧪 Laboratory Management")

    patients = get_data("SELECT name FROM patients")

    if not patients.empty:
        with st.form("lab_form"):
            patient = st.selectbox("Select Patient", patients["name"])
            test_name = st.selectbox(
                "Test Name",
                ["Blood Test", "Urine Test", "X-Ray",
                 "MRI", "CT Scan", "ECG"]
            )

            if st.form_submit_button("Request Test"):
                run_query(
                    """INSERT INTO lab_tests(patient,test_name,status)
                    VALUES(?,?,?)""",
                    (patient, test_name, "Pending")
                )
                st.success("Test requested successfully!")
    else:
        st.warning("Register a patient first.")

    st.subheader("Laboratory Records")

    df = get_data("SELECT * FROM lab_tests")
    st.dataframe(df, use_container_width=True)

    if not df.empty:
        test_id = st.number_input("Test ID", min_value=1, step=1)
        status = st.selectbox(
            "Test Status", ["Pending", "In Progress", "Completed"]
        )

        if st.button("Update Test Status"):
            run_query(
                "UPDATE lab_tests SET status=? WHERE id=?",
                (status, test_id)
            )
            st.success("Test status updated!")
            st.rerun()


# ==================================================
# STAFF
# ==================================================
elif page == "Staff":

    st.title("👨‍💼 Staff Management")

    with st.form("staff_form"):
        name = st.text_input("Staff Name")
        role = st.selectbox(
            "Role",
            ["Nurse", "Receptionist", "Lab Technician",
             "Pharmacist", "Accountant", "Other"]
        )
        phone = st.text_input("Phone Number")

        if st.form_submit_button("Add Staff"):
            if name.strip():
                run_query(
                    "INSERT INTO staff(name,role,phone) VALUES(?,?,?)",
                    (name, role, phone)
                )
                st.success("Staff member added!")
            else:
                st.error("Enter staff name.")

    st.subheader("Staff Directory")
    st.dataframe(get_data("SELECT * FROM staff"), use_container_width=True)


# ==================================================
# ANALYTICS
# ==================================================
elif page == "Analytics":

    st.title("📊 Hospital Analytics")

    patients = get_data("SELECT * FROM patients")
    bills = get_data("SELECT * FROM bills")
    medicines = get_data("SELECT * FROM medicines")
    appointments = get_data("SELECT * FROM appointments")

    col1, col2 = st.columns(2)

    with col1:
        st.subheader("Patient Gender Distribution")

        if not patients.empty:
            gender_data = patients["gender"].value_counts().reset_index()
            gender_data.columns = ["Gender", "Count"]

            fig = px.pie(
                gender_data,
                names="Gender",
                values="Count",
                hole=0.4
            )
            st.plotly_chart(fig, use_container_width=True)
        else:
            st.info("No patient data available.")

    with col2:
        st.subheader("Medicine Stock")

        if not medicines.empty:
            fig = px.bar(
                medicines,
                x="name",
                y="quantity",
                title="Available Medicine Stock"
            )
            st.plotly_chart(fig, use_container_width=True)
        else:
            st.info("No medicine data available.")

    st.subheader("Revenue Analysis")

    if not bills.empty:
        revenue_data = bills.groupby("status")["amount"].sum().reset_index()

        fig = px.bar(
            revenue_data,
            x="status",
            y="amount",
            color="status",
            title="Revenue by Payment Status"
        )
        st.plotly_chart(fig, use_container_width=True)
    else:
        st.info("No billing data available.")

    st.subheader("Appointment Status")

    if not appointments.empty:
        status_data = appointments["status"].value_counts().reset_index()
        status_data.columns = ["Status", "Count"]

        fig = px.bar(
            status_data,
            x="Status",
            y="Count",
            title="Appointment Statistics"
        )
        st.plotly_chart(fig, use_container_width=True)
    else:
        st.info("No appointment data available.")


# ---------------- FOOTER ----------------
st.sidebar.divider()
st.sidebar.caption("© 2026 MEDICORE Hospital")
st.sidebar.caption("Built with Python & Streamlit")

