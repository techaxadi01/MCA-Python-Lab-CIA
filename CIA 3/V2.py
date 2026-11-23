import streamlit as st
import pandas as pd
import numpy as np
import matplotlib.pyplot as plt

# -----------------------------------------------------------------------
# Page Configuration
# -----------------------------------------------------------------------
st.set_page_config(
    page_title="CHRIST Campus Venue Analytics",
    layout="wide"
)

# Venue lookup reference matching christ_campus_events.csv
VENUE_INFO = {
    "Main Auditorium": {"block": "Audi Block", "cap": 800},
    "KE Auditorium": {"block": "Block IV", "cap": 500},
    "Assembly Hall": {"block": "Block I", "cap": 300},
    "Skyview": {"block": "Central Block", "cap": 250},
    "Panel Room 1": {"block": "Block II", "cap": 100},
    "Panel Room 2": {"block": "Block II", "cap": 100}
}

# -----------------------------------------------------------------------
# Initialize Dataset in Session State
# -----------------------------------------------------------------------
if "events_df" not in st.session_state:
    st.session_state.events_df = pd.read_csv("christ_campus_events.csv")

df = st.session_state.events_df.copy()

# Pandas & NumPy feature preparation
df["Date_dt"] = pd.to_datetime(df["Date"])
df["Month"] = df["Date_dt"].dt.month_name()
df["Duration_Hrs"] = df["End_Hour"] - df["Start_Hour"]

df["Utilization_Pct"] = np.round((df["Expected_Footfall"] / df["Venue_Capacity"]) * 100, 1)
df["Attendance_Accuracy_Pct"] = np.where(
    df["Booking_Status"] == "Completed",
    np.round((df["Actual_Footfall"] / df["Expected_Footfall"]) * 100, 1),
    np.nan
)

df["Load_Tier"] = pd.cut(
    df["Utilization_Pct"],
    bins=[0, 60, 85, 100],
    labels=["Under-Utilized (<60%)", "Optimal (60-85%)", "Near Capacity (>85%)"]
)

# -----------------------------------------------------------------------
# Sidebar Navigation & Multi-Control Filters
# -----------------------------------------------------------------------
st.sidebar.header("Dashboard Controls")

period_choice = st.sidebar.radio(
    "Select Time Horizon:",
    ["Full Semester (Aug - Nov)", "Early Semester (Aug - Sep)", "Late Semester (Oct - Nov)"]
)

all_venues = sorted(df["Venue"].unique().tolist())
selected_venues = st.sidebar.multiselect("Select Venues:", all_venues, default=all_venues)

all_depts = sorted(df["Department"].unique().tolist())
selected_depts = st.sidebar.multiselect("Select Departments:", all_depts, default=all_depts)

all_statuses = sorted(df["Booking_Status"].unique().tolist())
selected_statuses = st.sidebar.multiselect("Booking Status:", all_statuses, default=all_statuses)

util_range = st.sidebar.slider("Utilization Range (%):", 0, 100, (0, 100))

# Apply Filters using Pandas & NumPy boolean masks
filtered_df = df[
    (df["Venue"].isin(selected_venues)) &
    (df["Department"].isin(selected_depts)) &
    (df["Booking_Status"].isin(selected_statuses)) &
    (df["Utilization_Pct"] >= util_range[0]) &
    (df["Utilization_Pct"] <= util_range[1])
]

if period_choice == "Early Semester (Aug - Sep)":
    filtered_df = filtered_df[filtered_df["Date_dt"].dt.month.isin([8, 9])]
elif period_choice == "Late Semester (Oct - Nov)":
    filtered_df = filtered_df[filtered_df["Date_dt"].dt.month.isin([10, 11])]

# -----------------------------------------------------------------------
# Title & 2 Top-Level Tabs (Analytics & Registration)
# -----------------------------------------------------------------------
st.title("CHRIST Campus Venue Utilization & Event Analytics Dashboard")
st.write("Interactive decision-support dashboard analyzing auditorium occupancy, scheduling clashes, department demand, and energy consumption across Central Campus.")

tab_analytics, tab_registration = st.tabs(["Analytics", "Registration"])

# =======================================================================
# TOP TAB 1: ANALYTICS (Contains KPIs + 4 Sub-Tabs)
# =======================================================================
with tab_analytics:
    kpi1, kpi2, kpi3, kpi4, kpi5 = st.columns(5)

    total_events = len(filtered_df)
    total_footfall = int(np.sum(filtered_df["Expected_Footfall"])) if total_events > 0 else 0
    avg_util = float(np.mean(filtered_df["Utilization_Pct"])) if total_events > 0 else 0.0
    overall_avg_util = float(np.mean(df["Utilization_Pct"]))
    clash_count = int(np.sum(filtered_df["Booking_Status"] == "Clash Flagged"))
    total_power = float(np.sum(filtered_df["Est_Power_kWh"])) if total_events > 0 else 0.0

    kpi1.metric("Total Events", f"{total_events}", f"{total_events - len(df)} vs All" if total_events != len(df) else "Full Dataset")
    kpi2.metric("Expected Footfall", f"{total_footfall:,}")
    kpi3.metric("Avg Hall Utilization", f"{avg_util:.1f}%", f"{avg_util - overall_avg_util:+.1f}% vs Sem Avg")
    kpi4.metric("Clashes Flagged", f"{clash_count}", delta_color="inverse")
    kpi5.metric("Est. Energy Load", f"{total_power:,.1f} kWh")

    st.divider()

    # 4 Sub-Tabs Inside Analytics
    tab1, tab2, tab3, tab4 = st.tabs([
        "Venue & Time Trends",
        "Department & Event Insights",
        "Clash & Capacity Diagnostics",
        "Data Explorer & Stats"
    ])

    # -------------------------------------------------------------------
    # SUB-TAB 1: VENUE & TIME TRENDS
    # -------------------------------------------------------------------
    with tab1:
        if filtered_df.empty:
            st.warning("No records match the current filter selection.")
        else:
            col1, col2 = st.columns(2)

            with col1:
                st.subheader("Total Expected Footfall by Venue")
                venue_group = filtered_df.groupby("Venue")["Expected_Footfall"].sum().sort_values(ascending=True)
                fig1, ax1 = plt.subplots(figsize=(6, 4))
                ax1.barh(venue_group.index, venue_group.values, color="#2b5c8f", edgecolor="black")
                ax1.set_title("Cumulative Student Footfall per Campus Venue")
                ax1.set_xlabel("Expected Footfall")
                ax1.set_ylabel("Venue")
                ax1.grid(axis="x", linestyle="--", alpha=0.5)
                st.pyplot(fig1)

            with col2:
                st.subheader("Monthly Campus Event Demand Trend")
                month_order = ["August", "September", "October", "November"]
                monthly_trend = (
                    filtered_df.groupby("Month", observed=False)["Expected_Footfall"]
                    .sum()
                    .reindex(month_order)
                    .dropna()
                )
                fig2, ax2 = plt.subplots(figsize=(6, 4))
                ax2.plot(monthly_trend.index, monthly_trend.values, marker="o", linewidth=2.2, color="#d95f02")
                ax2.set_title("Monthly Expected Footfall Progression")
                ax2.set_xlabel("Semester Month")
                ax2.set_ylabel("Total Expected Footfall")
                ax2.grid(True, linestyle="--", alpha=0.5)
                st.pyplot(fig2)

            st.divider()
            col3, col4 = st.columns(2)

            with col3:
                st.subheader("Booking Status Distribution")
                status_counts = filtered_df["Booking_Status"].value_counts()
                fig3, ax3 = plt.subplots(figsize=(6, 4))
                ax3.pie(
                    status_counts.values,
                    labels=status_counts.index,
                    autopct="%1.1f%%",
                    startangle=140,
                    colors=["#4daf4a", "#377eb8", "#e41a1c", "#ff7f00"]
                )
                ax3.set_title("Proportion of Event Booking Outcomes")
                st.pyplot(fig3)

            with col4:
                st.subheader("Peak Event Start Hours")
                hour_counts = filtered_df["Start_Hour"].value_counts().sort_index()
                fig4, ax4 = plt.subplots(figsize=(6, 4))
                ax4.bar(hour_counts.index.astype(str) + ":00", hour_counts.values, color="#66a61e", edgecolor="black")
                ax4.set_title("Frequency of Events by Start Hour")
                ax4.set_xlabel("Start Hour (24-Hour Clock)")
                ax4.set_ylabel("Number of Events")
                ax4.grid(axis="y", linestyle="--", alpha=0.5)
                st.pyplot(fig4)

    # -------------------------------------------------------------------
    # SUB-TAB 2: DEPARTMENT & EVENT INSIGHTS
    # -------------------------------------------------------------------
    with tab2:
        if filtered_df.empty:
            st.warning("No records match the current filter selection.")
        else:
            c1, c2 = st.columns(2)

            with c1:
                st.subheader("Events Organized by Department")
                dept_counts = filtered_df["Department"].value_counts()
                fig5, ax5 = plt.subplots(figsize=(6, 4.5))
                ax5.bar(dept_counts.index, dept_counts.values, color="#7570b3", edgecolor="black")
                ax5.set_title("Departmental Venue Booking Frequency")
                ax5.set_xlabel("Department")
                ax5.set_ylabel("Event Count")
                plt.xticks(rotation=35, ha="right")
                ax5.grid(axis="y", linestyle="--", alpha=0.5)
                st.pyplot(fig5)

            with c2:
                st.subheader("Average Utilization (%) by Event Type")
                type_util = filtered_df.groupby("Event_Type")["Utilization_Pct"].mean().sort_values(ascending=False)
                fig6, ax6 = plt.subplots(figsize=(6, 4.5))
                ax6.bar(type_util.index, type_util.values, color="#e7298a", edgecolor="black")
                ax6.set_title("Mean Hall Capacity Utilization by Event Category")
                ax6.set_xlabel("Event Type")
                ax6.set_ylabel("Avg Utilization (%)")
                plt.xticks(rotation=35, ha="right")
                ax6.grid(axis="y", linestyle="--", alpha=0.5)
                st.pyplot(fig6)

            st.subheader("Department vs Venue Utilization Matrix (Pivot Table)")
            pivot_matrix = pd.pivot_table(
                filtered_df,
                values="Expected_Footfall",
                index="Department",
                columns="Venue",
                aggfunc="sum",
                fill_value=0
            )
            st.dataframe(pivot_matrix, use_container_width=True)

    # -------------------------------------------------------------------
    # SUB-TAB 3: CLASH & CAPACITY DIAGNOSTICS
    # -------------------------------------------------------------------
    with tab3:
        if filtered_df.empty:
            st.warning("No records match the current filter selection.")
        else:
            sc1, sc2 = st.columns(2)

            with sc1:
                st.subheader("Expected vs Actual Footfall (Completed Events)")
                completed_df = filtered_df[filtered_df["Booking_Status"] == "Completed"]
                fig7, ax7 = plt.subplots(figsize=(6, 4))
                ax7.scatter(
                    completed_df["Expected_Footfall"],
                    completed_df["Actual_Footfall"],
                    alpha=0.7,
                    color="#1b9e77",
                    edgecolors="black"
                )
                if not completed_df.empty:
                    max_val = max(completed_df["Expected_Footfall"].max(), completed_df["Actual_Footfall"].max())
                    ax7.plot([0, max_val], [0, max_val], "r--", label="100% Forecast Match")
                    ax7.legend()
                ax7.set_title("Forecast Accuracy: Expected vs Actual Turnout")
                ax7.set_xlabel("Expected Footfall")
                ax7.set_ylabel("Actual Footfall")
                ax7.grid(True, linestyle="--", alpha=0.5)
                st.pyplot(fig7)

            with sc2:
                st.subheader("Distribution of Venue Utilization (%)")
                fig8, ax8 = plt.subplots(figsize=(6, 4))
                ax8.hist(filtered_df["Utilization_Pct"], bins=12, color="#386cb0", edgecolor="black", alpha=0.85)
                ax8.axvline(np.mean(filtered_df["Utilization_Pct"]), color="red", linestyle="--", label="Mean Utilization")
                ax8.set_title("Histogram of Venue Seating Occupancy")
                ax8.set_xlabel("Utilization (%)")
                ax8.set_ylabel("Frequency")
                ax8.legend()
                ax8.grid(axis="y", linestyle="--", alpha=0.5)
                st.pyplot(fig8)

            st.divider()
            st.subheader("Flagged Scheduling Clashes & High-Load Alerts")
            clash_df = filtered_df[filtered_df["Booking_Status"] == "Clash Flagged"]
            if clash_df.empty:
                st.success("No scheduling clashes found in the filtered selection.")
            else:
                st.dataframe(
                    clash_df[["Event_ID", "Event_Name", "Department", "Venue", "Date", "Start_Hour", "End_Hour", "Expected_Footfall"]],
                    use_container_width=True
                )

    # -------------------------------------------------------------------
    # SUB-TAB 4: DATA EXPLORER & STATISTICAL SUMMARY
    # -------------------------------------------------------------------
    with tab4:
        st.subheader("Filtered Campus Event Dataset")
        display_cols = [col for col in filtered_df.columns if col != "Date_dt"]
        st.dataframe(filtered_df[display_cols], use_container_width=True)

        with st.expander("View NumPy & Pandas Descriptive Statistics"):
            num_cols = ["Venue_Capacity", "Duration_Hrs", "Expected_Footfall", "Actual_Footfall", "Utilization_Pct", "Est_Power_kWh"]
            st.dataframe(filtered_df[num_cols].describe().round(2), use_container_width=True)

# =======================================================================
# TOP TAB 2: REGISTRATION
# =======================================================================
with tab_registration:
    st.subheader("Register a New Campus Event")
    st.write("Submit event details below. NumPy overlap logic automatically checks for venue schedule clashes.")

    with st.form("event_registration_form"):
        f1, f2, f3 = st.columns(3)

        with f1:
            reg_name = st.text_input("Event Name", value="MCA Guest Lecture")
            reg_dept = st.selectbox("Department", [
                "Computer Science", "Management", "Commerce", "Psychology",
                "Law", "Physics", "Life Sciences", "Student Council", "Media Studies"
            ])
            reg_type = st.selectbox("Event Type", [
                "Guest Lecture", "Workshop", "Seminar", "Hackathon",
                "National Fest", "Cultural Audition", "Panel Discussion", "Conclave"
            ])

        with f2:
            reg_venue = st.selectbox("Select Venue", list(VENUE_INFO.keys()))
            reg_date = st.date_input("Event Date", value=pd.to_datetime("2026-11-25"))
            reg_av = st.selectbox("AV Setup Required", [
                "Full Sound + LED Wall", "Standard AV + Projector", "Basic Mic + Screen"
            ])

        with f3:
            reg_start = st.number_input("Start Hour (8 to 18)", min_value=8, max_value=18, value=10)
            reg_end = st.number_input("End Hour (9 to 19)", min_value=9, max_value=19, value=12)
            reg_footfall = st.number_input("Expected Footfall", min_value=10, max_value=800, value=150)

        submit_btn = st.form_submit_button("Register Event")

        if submit_btn:
            venue_cap = VENUE_INFO[reg_venue]["cap"]
            venue_block = VENUE_INFO[reg_venue]["block"]
            date_str = reg_date.strftime("%Y-%m-%d")

            if not reg_name.strip():
                st.error("Event Name cannot be empty.")
            elif reg_start >= reg_end:
                st.error("End Hour must be greater than Start Hour.")
            elif reg_footfall > venue_cap:
                st.error(f"Capacity Exceeded: {reg_venue} allows a maximum of {venue_cap} participants.")
            else:
                next_num = 1001 + len(st.session_state.events_df)
                new_id = f"EVT-{next_num}"

                # NumPy Schedule Clash Detection
                existing_df = st.session_state.events_df
                same_slot = existing_df[
                    (existing_df["Venue"] == reg_venue) &
                    (existing_df["Date"] == date_str) &
                    (existing_df["Booking_Status"] != "Cancelled")
                ]

                is_clash = False
                clash_msg = ""
                if not same_slot.empty:
                    starts = same_slot["Start_Hour"].to_numpy()
                    ends = same_slot["End_Hour"].to_numpy()
                    overlap = (reg_start < ends) & (reg_end > starts)
                    if np.any(overlap):
                        is_clash = True
                        clashing_event = same_slot[overlap].iloc[0]
                        clash_msg = (
                            f"Clashes with '{clashing_event['Event_Name']}' ({clashing_event['Event_ID']}) "
                            f"booked from {clashing_event['Start_Hour']}:00 to {clashing_event['End_Hour']}:00."
                        )

                status = "Clash Flagged" if is_clash else "Scheduled"
                est_power = np.round((reg_end - reg_start) * (venue_cap * 0.015), 1)

                new_record = pd.DataFrame([{
                    "Event_ID": new_id,
                    "Event_Name": reg_name.strip(),
                    "Department": reg_dept,
                    "Event_Type": reg_type,
                    "Venue": reg_venue,
                    "Block": venue_block,
                    "Venue_Capacity": venue_cap,
                    "Date": date_str,
                    "Start_Hour": int(reg_start),
                    "End_Hour": int(reg_end),
                    "Expected_Footfall": int(reg_footfall),
                    "Actual_Footfall": 0,
                    "AV_Setup": reg_av,
                    "Est_Power_kWh": float(est_power),
                    "Booking_Status": status
                }])

                st.session_state.events_df = pd.concat([st.session_state.events_df, new_record], ignore_index=True)

                if is_clash:
                    st.warning(f"Event {new_id} registered with status 'Clash Flagged'. {clash_msg}")
                else:
                    st.success(f"Event {new_id} ('{reg_name}') successfully scheduled in {reg_venue} on {date_str}!")

    st.divider()
    st.subheader("Venue Seating Capacity Reference")
    ref_df = pd.DataFrame([
        {"Venue": k, "Block": v["block"], "Max Capacity": v["cap"]}
        for k, v in VENUE_INFO.items()
    ])
    st.table(ref_df)