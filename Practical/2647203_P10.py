# =======================================================================
# Domain: Clean Energy Systems & Grid Decarbonization
# Topic : Streamlit CRUD Web Application with SQLite & MySQL DB-API
# =======================================================================

import sqlite3
import mysql.connector
import streamlit as st
import pandas as pd

st.set_page_config(page_title="Microgrid Site Management System", layout="wide")


# -----------------------------------------------------------------------
# 1. Database Configuration & Initialization
# -----------------------------------------------------------------------
MYSQL_CONFIG = {
    "host": "localhost",
    "user": "root",
    "password": "2647203",
    "database": "clean_energy_db"
}

INITIAL_SITES = [
    ("SITE_01", "Substation North",   150.0, 78.5, "Surplus"),
    ("SITE_02", "Substation South",    90.0, 24.0, "Deficit"),
    ("SITE_03", "Substation East",    200.0, 86.0, "Surplus"),
    ("SITE_04", "Substation West",    120.0, 52.5, "Balanced"),
    ("SITE_05", "Industrial Zone A",  350.0, 19.0, "Deficit"),
    ("SITE_06", "Tech Park Hub",      280.0, 91.2, "Surplus"),
    ("SITE_07", "Campus Microgrid",   110.0, 64.0, "Balanced"),
    ("SITE_08", "Coastal Wind Farm",  400.0, 82.0, "Surplus"),
    ("SITE_09", "Metro Depot Grid",   175.0, 31.5, "Deficit"),
    ("SITE_10", "Hospital Backup",    220.0, 95.0, "Balanced")
]


def get_connection(db_type):
    if db_type == "SQLite":
        return sqlite3.connect("microgrid_telemetry.db", check_same_thread=False)
    return mysql.connector.connect(
        host=MYSQL_CONFIG["host"],
        user=MYSQL_CONFIG["user"],
        password=MYSQL_CONFIG["password"],
        database=MYSQL_CONFIG["database"]
    )


def init_db(db_type):
    conn = None
    cursor = None
    try:
        if db_type == "MySQL":
            tmp_conn = mysql.connector.connect(
                host=MYSQL_CONFIG["host"],
                user=MYSQL_CONFIG["user"],
                password=MYSQL_CONFIG["password"]
            )
            tmp_cur = tmp_conn.cursor()
            tmp_cur.execute(f"CREATE DATABASE IF NOT EXISTS {MYSQL_CONFIG['database']}")
            tmp_conn.commit()
            tmp_cur.close()
            tmp_conn.close()

        conn = get_connection(db_type)
        cursor = conn.cursor()

        if db_type == "SQLite":
            cursor.execute("""
                CREATE TABLE IF NOT EXISTS microgrid_sites (
                    site_id TEXT PRIMARY KEY,
                    location TEXT NOT NULL,
                    capacity_kw REAL NOT NULL,
                    battery_soc REAL NOT NULL,
                    energy_status TEXT NOT NULL
                )
            """)
        else:
            cursor.execute("""
                CREATE TABLE IF NOT EXISTS microgrid_sites (
                    site_id VARCHAR(20) PRIMARY KEY,
                    location VARCHAR(100) NOT NULL,
                    capacity_kw FLOAT NOT NULL,
                    battery_soc FLOAT NOT NULL,
                    energy_status VARCHAR(20) NOT NULL
                )
            """)

        cursor.execute("SELECT COUNT(*) FROM microgrid_sites")
        if cursor.fetchone()[0] == 0:
            ph = "?" if db_type == "SQLite" else "%s"
            cursor.executemany(
                f"INSERT INTO microgrid_sites VALUES ({ph}, {ph}, {ph}, {ph}, {ph})",
                INITIAL_SITES
            )

        conn.commit()
        return True, "Connected"
    except Exception as e:
        if conn:
            conn.rollback()
        return False, str(e)
    finally:
        if cursor:
            cursor.close()
        if conn:
            conn.close()


# -----------------------------------------------------------------------
# 2. CRUD & Reporting Functions
# -----------------------------------------------------------------------
def insert_site(db_type, site_id, location, capacity_kw, battery_soc, energy_status):
    conn = None
    cursor = None
    try:
        conn = get_connection(db_type)
        cursor = conn.cursor()
        ph = "?" if db_type == "SQLite" else "%s"
        query = f"""
            INSERT INTO microgrid_sites (site_id, location, capacity_kw, battery_soc, energy_status)
            VALUES ({ph}, {ph}, {ph}, {ph}, {ph})
        """
        cursor.execute(query, (site_id.strip().upper(), location.strip(), capacity_kw, battery_soc, energy_status))
        conn.commit()
        return True, f"Record '{site_id.strip().upper()}' inserted successfully."
    except (sqlite3.IntegrityError, mysql.connector.IntegrityError):
        if conn:
            conn.rollback()
        return False, f"Site ID '{site_id.strip().upper()}' already exists."
    except Exception as e:
        if conn:
            conn.rollback()
        return False, f"Database error: {e}"
    finally:
        if cursor:
            cursor.close()
        if conn:
            conn.close()


def read_sites(db_type, status_filter="All", search_id=""):
    conn = None
    cursor = None
    try:
        conn = get_connection(db_type)
        cursor = conn.cursor()
        ph = "?" if db_type == "SQLite" else "%s"

        if search_id.strip():
            cursor.execute(f"SELECT * FROM microgrid_sites WHERE site_id = {ph}", (search_id.strip().upper(),))
        elif status_filter != "All":
            cursor.execute(f"SELECT * FROM microgrid_sites WHERE energy_status = {ph}", (status_filter,))
        else:
            cursor.execute("SELECT * FROM microgrid_sites ORDER BY site_id")

        rows = cursor.fetchall()
        cols = ["Site ID", "Location", "Capacity (kW)", "Battery SoC (%)", "Energy Status"]
        return pd.DataFrame(rows, columns=cols), None
    except Exception as e:
        return pd.DataFrame(), str(e)
    finally:
        if cursor:
            cursor.close()
        if conn:
            conn.close()


def update_site(db_type, site_id, location, capacity_kw, new_soc, new_status):
    conn = None
    cursor = None
    try:
        conn = get_connection(db_type)
        cursor = conn.cursor()
        ph = "?" if db_type == "SQLite" else "%s"
        query = f"""
            UPDATE microgrid_sites
            SET location = {ph}, capacity_kw = {ph}, battery_soc = {ph}, energy_status = {ph}
            WHERE site_id = {ph}
        """
        cursor.execute(query, (location.strip(), capacity_kw, new_soc, new_status, site_id))
        if cursor.rowcount > 0:
            conn.commit()
            return True, f"Updated '{site_id}' (SoC: {new_soc}%, Status: {new_status})."
        else:
            conn.rollback()
            return False, f"Site ID '{site_id}' not found."
    except Exception as e:
        if conn:
            conn.rollback()
        return False, f"Update error: {e}"
    finally:
        if cursor:
            cursor.close()
        if conn:
            conn.close()


def delete_site(db_type, site_id):
    conn = None
    cursor = None
    try:
        conn = get_connection(db_type)
        cursor = conn.cursor()
        ph = "?" if db_type == "SQLite" else "%s"
        cursor.execute(f"DELETE FROM microgrid_sites WHERE site_id = {ph}", (site_id,))
        if cursor.rowcount > 0:
            conn.commit()
            return True, f"Deleted record '{site_id}' successfully."
        else:
            conn.rollback()
            return False, f"Site ID '{site_id}' not found."
    except Exception as e:
        if conn:
            conn.rollback()
        return False, f"Transaction rolled back due to error: {e}"
    finally:
        if cursor:
            cursor.close()
        if conn:
            conn.close()


def fetch_status_summary(db_type):
    conn = None
    cursor = None
    try:
        conn = get_connection(db_type)
        cursor = conn.cursor()
        cursor.execute("""
            SELECT energy_status,
                   COUNT(*) AS site_count,
                   ROUND(SUM(capacity_kw), 2) AS total_capacity_kw,
                   ROUND(AVG(battery_soc), 2) AS avg_battery_soc
            FROM microgrid_sites
            GROUP BY energy_status
            ORDER BY site_count DESC
        """)
        rows = cursor.fetchall()
        cols = ["Energy Status", "Site Count", "Total Capacity (kW)", "Average Battery SoC (%)"]
        return pd.DataFrame(rows, columns=cols)
    finally:
        if cursor:
            cursor.close()
        if conn:
            conn.close()


def fetch_low_battery_sites(db_type, threshold=40.0):
    conn = None
    cursor = None
    try:
        conn = get_connection(db_type)
        cursor = conn.cursor()
        ph = "?" if db_type == "SQLite" else "%s"
        cursor.execute(
            f"SELECT site_id, location, capacity_kw, battery_soc, energy_status FROM microgrid_sites WHERE battery_soc < {ph} ORDER BY battery_soc ASC",
            (threshold,)
        )
        rows = cursor.fetchall()
        cols = ["Site ID", "Location", "Capacity (kW)", "Battery SoC (%)", "Energy Status"]
        return pd.DataFrame(rows, columns=cols)
    finally:
        if cursor:
            cursor.close()
        if conn:
            conn.close()


# -----------------------------------------------------------------------
# 3. CRUD Interface Renderer
# -----------------------------------------------------------------------
def render_crud_interface(db_type, key_prefix):
    connected, status_msg = init_db(db_type)

    st.subheader("Database Selection")
    col1, col2, col3 = st.columns([2, 2, 1])
    with col1:
        db_label = "SQLite (microgrid_telemetry.db)" if db_type == "SQLite" else "MySQL (localhost / clean_energy_db)"
        st.text_input("Database", value=db_label, disabled=True, key=f"{key_prefix}_db")
    with col2:
        st.text_input("Operations", value="CRUD", disabled=True, key=f"{key_prefix}_op")
    with col3:
        st.text_input("Status", value="Connected" if connected else "Disconnected", disabled=True, key=f"{key_prefix}_st")

    if not connected:
        st.error(f"Connection Error: {status_msg}")
        return

    df_summary, _ = read_sites(db_type)
    if not df_summary.empty:
        m1, m2, m3, m4 = st.columns(4)
        m1.metric("Total Sites", len(df_summary))
        m2.metric("Total Capacity (kW)", f"{df_summary['Capacity (kW)'].sum():.1f}")
        m3.metric("Average Battery SoC (%)", f"{df_summary['Battery SoC (%)'].mean():.1f}")
        m4.metric("Surplus Sites", int((df_summary["Energy Status"] == "Surplus").sum()))

        st.subheader("Sites by Energy Status")
        status_counts = df_summary["Energy Status"].value_counts()
        st.bar_chart(status_counts)

    st.divider()

    st.subheader("Navigation")
    operation = st.radio(
        "Navigation",
        ["Create", "Read", "Update", "Delete", "Reports"],
        horizontal=True,
        label_visibility="collapsed",
        key=f"{key_prefix}_nav"
    )

    st.divider()

    if operation == "Create":
        st.subheader("Add New Record")
        with st.form(f"{key_prefix}_create_form", clear_on_submit=True):
            site_id = st.text_input("Site ID", placeholder="e.g., SITE_11")
            location = st.text_input("Location", placeholder="e.g., Substation Central")
            capacity_kw = st.number_input("Capacity (kW)", min_value=1.0, max_value=5000.0, value=150.0)
            battery_soc = st.slider("Battery SoC (%)", min_value=0.0, max_value=100.0, value=75.0)
            energy_status = st.selectbox("Energy Status", ["Surplus", "Deficit", "Balanced"])

            submitted = st.form_submit_button("Insert Record")
            if submitted:
                if not site_id.strip() or not location.strip():
                    st.error("Validation Error: Site ID and Location cannot be empty.")
                elif not site_id.strip().upper().startswith("SITE_"):
                    st.error("Validation Error: Site ID must follow the format 'SITE_XX'.")
                else:
                    ok, msg = insert_site(db_type, site_id, location, capacity_kw, battery_soc, energy_status)
                    if ok:
                        st.success(msg)
                        st.rerun()
                    else:
                        st.error(msg)

    elif operation == "Read":
        st.subheader("View and Search Records")
        f1, f2 = st.columns(2)
        with f1:
            status_filter = st.selectbox("Filter by Energy Status", ["All", "Surplus", "Deficit", "Balanced"], key=f"{key_prefix}_flt")
        with f2:
            search_id = st.text_input("Search by Site ID", placeholder="e.g., SITE_01", key=f"{key_prefix}_srch")

        df_sites, err = read_sites(db_type, status_filter, search_id)
        if err:
            st.error(f"Read Error: {err}")
        elif df_sites.empty:
            st.warning("No matching records found.")
        else:
            st.write(f"Total Records Found: {len(df_sites)}")
            st.dataframe(df_sites, use_container_width=True, hide_index=True)

    elif operation == "Update":
        st.subheader("Modify Existing Record")
        df_all, _ = read_sites(db_type)

        if df_all.empty:
            st.warning("No records available to update.")
        else:
            selected_id = st.selectbox("Select Site ID", df_all["Site ID"].tolist(), key=f"{key_prefix}_upd_sel")
            row = df_all[df_all["Site ID"] == selected_id].iloc[0]

            with st.form(f"{key_prefix}_update_form"):
                new_loc = st.text_input("Location", value=row["Location"])
                new_cap = st.number_input("Capacity (kW)", min_value=1.0, max_value=5000.0, value=float(row["Capacity (kW)"]))
                new_soc = st.slider("Battery SoC (%)", min_value=0.0, max_value=100.0, value=float(row["Battery SoC (%)"]))
                statuses = ["Surplus", "Deficit", "Balanced"]
                new_status = st.selectbox("Energy Status", statuses, index=statuses.index(row["Energy Status"]))

                updated = st.form_submit_button("Update Record")
                if updated:
                    if not new_loc.strip():
                        st.error("Validation Error: Location cannot be empty.")
                    else:
                        ok, msg = update_site(db_type, selected_id, new_loc, new_cap, new_soc, new_status)
                        if ok:
                            st.success(msg)
                            st.rerun()
                        else:
                            st.error(msg)

    elif operation == "Delete":
        st.subheader("Delete Record")
        df_all, _ = read_sites(db_type)

        if df_all.empty:
            st.warning("No records available to delete.")
        else:
            del_id = st.selectbox("Select Site ID to Delete", df_all["Site ID"].tolist(), key=f"{key_prefix}_del_sel")
            st.table(df_all[df_all["Site ID"] == del_id])

            confirm = st.checkbox(f"Confirm permanent deletion of '{del_id}'", key=f"{key_prefix}_del_chk")
            if st.button("Delete Record", key=f"{key_prefix}_del_btn"):
                if not confirm:
                    st.warning("Please check the confirmation box first.")
                else:
                    ok, msg = delete_site(db_type, del_id)
                    if ok:
                        st.success(msg)
                        st.rerun()
                    else:
                        st.error(msg)

    elif operation == "Reports":
        st.subheader("Status-Wise Aggregation Report")
        df_status_rep = fetch_status_summary(db_type)
        st.dataframe(df_status_rep, use_container_width=True, hide_index=True)

        st.subheader("Low Battery SoC Alert Report (Below 40%)")
        df_low_soc = fetch_low_battery_sites(db_type, threshold=40.0)
        if df_low_soc.empty:
            st.write("All microgrid sites have Battery SoC at or above 40%.")
        else:
            st.dataframe(df_low_soc, use_container_width=True, hide_index=True)


# -----------------------------------------------------------------------
# 4. Main Application Tabs
# -----------------------------------------------------------------------
st.title("Microgrid Site Management System")
st.caption("Clean Energy Systems and Grid Decarbonization - DB-API CRUD Web Application")

tab_sqlite, tab_mysql = st.tabs(["SQLite Database", "MySQL Database"])

with tab_sqlite:
    render_crud_interface("SQLite", key_prefix="sqlite")

with tab_mysql:
    render_crud_interface("MySQL", key_prefix="mysql")