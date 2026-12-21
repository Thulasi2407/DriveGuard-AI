import streamlit as st
import pandas as pd
import sqlite3
import json

from datetime import date, datetime

from database.db import (
    DB_PATH,
    add_bus,
    add_staff,
    add_route,
    add_trip,
    acknowledge_incident
)

from modules.streamlit_camera import DriveGuardVideoProcessor
from modules.alert_bridge import get_passenger_alerts, get_camera_status
from streamlit_webrtc import webrtc_streamer, WebRtcMode
from streamlit_autorefresh import st_autorefresh




# =====================================================
# PAGE CONFIGURATION
# =====================================================

st.set_page_config(
    page_title="DriveGuard AI",
    page_icon="🚌",
    layout="wide"
)


# =====================================================
# DRIVEGUARD AI - MODERN UI THEME
# =====================================================
st.markdown("""
<style>
@import url('https://fonts.googleapis.com/css2?family=DM+Sans:wght@400;500;600;700;800&family=Space+Grotesk:wght@500;600;700&display=swap');
:root { --dg-bg:#08111f; --dg-panel:#101d30; --dg-blue:#38bdf8; --dg-muted:#91a4bd; }
.stApp { background: radial-gradient(circle at 12% 0%, #142a46 0, #08111f 38%, #070d18 100%); color:#edf5ff; font-family:'DM Sans',sans-serif; }
[data-testid="stHeader"] { background:rgba(8,17,31,.75); }
.block-container { padding-top:1.8rem; padding-bottom:2.5rem; max-width:1500px; }
[data-testid="stSidebar"] { background:linear-gradient(180deg,#0d1b2e 0%,#091321 100%); border-right:1px solid rgba(148,163,184,.16); }
[data-testid="stSidebar"] [data-testid="stMarkdownContainer"] p { color:#b9c9dc; }
[data-testid="stSidebar"] label { color:#dce9f8 !important; font-weight:600; }
[data-testid="stRadio"] > label { color:#91a4bd !important; font-size:.78rem; text-transform:uppercase; letter-spacing:.12em; }
[data-testid="stRadio"] div[role="radiogroup"] label { padding: .55rem .7rem; border-radius:10px; margin-bottom:.18rem; }
[data-testid="stRadio"] div[role="radiogroup"] label:hover { background:rgba(56,189,248,.10); }
h1,h2,h3 { font-family:'Space Grotesk',sans-serif !important; color:#f4f8ff !important; letter-spacing:-.025em; }
h1 { font-size:2.35rem !important; }
h2 { font-size:1.55rem !important; }
h3 { font-size:1.15rem !important; }
p, label, span { color:inherit; }
[data-testid="stMetric"] { background:linear-gradient(145deg,rgba(20,39,63,.96),rgba(13,27,45,.96)); border:1px solid rgba(125,170,210,.18); padding:18px 20px; border-radius:16px; box-shadow:0 12px 28px rgba(0,0,0,.16); }
[data-testid="stMetricLabel"] p { color:#9eb2ca !important; font-size:.86rem !important; font-weight:600; }
[data-testid="stMetricValue"] { color:#f4f8ff !important; font-family:'Space Grotesk',sans-serif; }
[data-testid="stMetricDelta"] { color:#7dd3fc !important; }
[data-testid="stDataFrame"] { border:1px solid rgba(125,170,210,.18); border-radius:14px; overflow:hidden; }
[data-testid="stForm"], [data-testid="stExpander"] { background:rgba(16,29,48,.72); border:1px solid rgba(125,170,210,.17); border-radius:14px; }
.stButton > button, .stDownloadButton > button, [data-testid="stFormSubmitButton"] > button { background:linear-gradient(100deg,#0284c7,#2563eb); color:white; border:0; border-radius:10px; font-weight:700; padding:.55rem 1rem; }
.stButton > button:hover, .stDownloadButton > button:hover { border:0; background:linear-gradient(100deg,#0ea5e9,#3b82f6); color:white; box-shadow:0 7px 22px rgba(14,165,233,.22); }
[data-testid="stAlert"] { border-radius:12px; }
hr { border-color:rgba(148,163,184,.18) !important; }
.dg-hero { background:linear-gradient(115deg,rgba(14,44,72,.98),rgba(18,38,67,.92) 55%,rgba(20,56,91,.9)); border:1px solid rgba(56,189,248,.24); border-radius:22px; padding:25px 28px; margin:0 0 22px 0; box-shadow:0 18px 45px rgba(0,0,0,.2); }
.dg-eyebrow { color:#7dd3fc; text-transform:uppercase; letter-spacing:.17em; font-size:.72rem; font-weight:800; margin-bottom:8px; }
.dg-hero-title { color:#f8fbff; font-family:'Space Grotesk',sans-serif; font-size:2rem; font-weight:700; margin:0; }
.dg-hero-sub { color:#b7cce2; margin-top:7px; font-size:.96rem; }
.dg-status { display:inline-block; background:rgba(34,197,94,.13); border:1px solid rgba(74,222,128,.32); color:#86efac; padding:6px 11px; border-radius:99px; font-size:.76rem; font-weight:700; }
.dg-section { color:#8fa9c5; text-transform:uppercase; letter-spacing:.13em; font-size:.72rem; font-weight:800; margin:12px 0 10px; }
.dg-card { background:linear-gradient(145deg,rgba(18,36,59,.98),rgba(12,25,42,.98)); border:1px solid rgba(125,170,210,.18); border-radius:16px; padding:17px 18px; min-height:112px; box-shadow:0 10px 24px rgba(0,0,0,.13); }
.dg-card-label { color:#9eb2ca; font-size:.82rem; font-weight:600; }
.dg-card-value { color:#f4f8ff; font-family:'Space Grotesk',sans-serif; font-size:1.85rem; font-weight:700; margin-top:8px; }
.dg-card-note { color:#7f96b1; font-size:.74rem; margin-top:3px; }
.dg-card-blue { border-top:3px solid #38bdf8; }
.dg-card-violet { border-top:3px solid #a78bfa; }
.dg-card-amber { border-top:3px solid #fbbf24; }
.dg-card-red { border-top:3px solid #fb7185; }
.dg-card-green { border-top:3px solid #4ade80; }
.dg-footer { color:#7187a2; font-size:.75rem; text-align:center; padding:12px 0 0; }

/* =====================================================
   FIX: INPUT AND ANNOUNCEMENT TEXT VISIBILITY
   ===================================================== */
.stTextInput input,
.stTextArea textarea,
[data-testid="stTextInput"] input,
[data-testid="stTextArea"] textarea,
[data-baseweb="input"] input,
[data-baseweb="textarea"] textarea {
    background: #ffffff !important;
    background-color: #ffffff !important;
    color: #111827 !important;
    -webkit-text-fill-color: #111827 !important;
    caret-color: #111827 !important;
    opacity: 1 !important;
    font-size: 16px !important;
}

.stTextInput input::placeholder,
.stTextArea textarea::placeholder,
[data-testid="stTextInput"] input::placeholder,
[data-testid="stTextArea"] textarea::placeholder,
[data-baseweb="input"] input::placeholder,
[data-baseweb="textarea"] textarea::placeholder {
    color: #6b7280 !important;
    -webkit-text-fill-color: #6b7280 !important;
    opacity: 1 !important;
}

.stTextInput label,
.stTextArea label,
[data-testid="stTextInput"] label,
[data-testid="stTextArea"] label {
    color: #f4f8ff !important;
    font-weight: 600 !important;
}

</style>
""", unsafe_allow_html=True)


# =====================================================
# SIDEBAR NAVIGATION
# =====================================================

st.sidebar.markdown("""
<div style="padding:8px 4px 18px 4px;">
  <div style="font-size:2rem;">🚌</div>
  <div style="font-family:Space Grotesk,sans-serif;font-size:1.25rem;font-weight:800;color:#f4f8ff;">DriveGuard <span style="color:#38bdf8;">AI</span></div>
  <div style="font-size:.72rem;color:#8198b4;letter-spacing:.12em;text-transform:uppercase;margin-top:4px;">Fleet safety console</div>
</div>
""", unsafe_allow_html=True)
st.sidebar.markdown("<div style='height:1px;background:rgba(148,163,184,.18);margin-bottom:15px;'></div>", unsafe_allow_html=True)

page = st.sidebar.radio(
    "Select Page",
    [
        "Dashboard",
        "Live Camera",
        "Buses",
        "Staff",
        "Routes",
        "Trips",
        "Incidents",
        "Acknowledge Incidents",
        "Passenger Safety Alerts"
    ]
)


# =====================================================
# AUTOMATIC REFRESH
# =====================================================

if page not in ["Live Camera", "Buses", "Staff", "Routes", "Trips"]:
    st_autorefresh(
        interval=10000,
        limit=None,
        key="driveguard_auto_refresh"
    )


# =====================================================
# DATABASE CONNECTION
# =====================================================

def load_data(query):

    connection = sqlite3.connect(DB_PATH)

    try:
        data = pd.read_sql_query(query, connection)
    finally:
        connection.close()

    return data


# =====================================================
# CSV DOWNLOAD HELPER
# =====================================================

def download_csv(data, button_label, file_name, key):

    st.download_button(
        label=button_label,
        data=data.to_csv(index=False).encode("utf-8-sig"),
        file_name=file_name,
        mime="text/csv",
        key=key
    )


# =====================================================
# LOAD DATABASE TABLES
# =====================================================

buses = load_data("SELECT * FROM buses")

staff = load_data("SELECT * FROM staff")

routes = load_data("SELECT * FROM routes")


trips = load_data("""
    SELECT
        t.trip_id,
        b.bus_number,
        r.route_name,
        r.origin,
        r.destination,
        d.name AS driver_name,
        c.name AS conductor_name,
        t.service_date,
        t.start_time,
        t.end_time
    FROM trip_assignments t
    LEFT JOIN buses b ON t.bus_id = b.bus_id
    LEFT JOIN routes r ON t.route_id = r.route_id
    LEFT JOIN staff d ON t.driver_id = d.staff_id
    LEFT JOIN staff c ON t.conductor_id = c.staff_id
    ORDER BY t.trip_id DESC
""")


# Incident records with acknowledgement details

incidents = load_data("""
    SELECT
        i.incident_id,
        i.monitoring_session,
        i.timestamp,
        i.fatigue_level,
        i.incident_status,
        i.ear,
        i.perclos,
        i.closure_duration,
        i.incident_message,
        b.bus_number,
        d.name AS driver_name,
        r.route_name,
        a.name AS acknowledged_by_name,
        i.acknowledged_at
    FROM incidents i
    LEFT JOIN buses b
        ON i.bus_id = b.bus_id
    LEFT JOIN staff d
        ON i.driver_id = d.staff_id
    LEFT JOIN routes r
        ON i.route_id = r.route_id
    LEFT JOIN staff a
        ON i.acknowledged_by = a.staff_id
    ORDER BY i.incident_id DESC
""")


# =====================================================
# APPLICATION HEADER
# =====================================================

st.markdown("""
<div class="dg-hero">
  <div class="dg-eyebrow">Intelligent transport safety platform</div>
  <div class="dg-hero-title">🚌 DriveGuard AI</div>
  <div class="dg-hero-sub">Intelligent Driver Fatigue Detection &amp; Bus Safety Monitoring</div>
</div>
""", unsafe_allow_html=True)


# =====================================================
# STAGE 8 AND STAGE 9: DASHBOARD AND DRIVER RISK ANALYSIS
# =====================================================

if page == "Dashboard":

    st.markdown('<div class="dg-section">Overview / Fleet intelligence</div>', unsafe_allow_html=True)
    st.title("Fleet Monitoring Dashboard")
    st.markdown('<span class="dg-status">● Monitoring data refreshed automatically</span>', unsafe_allow_html=True)
    st.write("")

    # FLEET OVERVIEW
    overview = st.columns(4)
    overview_items = [
        ("TOTAL BUSES", len(buses), "Registered fleet vehicles", "blue"),
        ("TOTAL STAFF", len(staff), "Drivers and conductors", "violet"),
        ("TOTAL TRIPS", len(trips), "Trip assignments recorded", "amber"),
        ("TOTAL INCIDENTS", len(incidents), "Fatigue events logged", "red"),
    ]
    for column, (label, value, note, accent) in zip(overview, overview_items):
        column.markdown(
            f'<div class="dg-card dg-card-{accent}"><div class="dg-card-label">{label}</div>'
            f'<div class="dg-card-value">{value:,}</div><div class="dg-card-note">{note}</div></div>',
            unsafe_allow_html=True
        )

    st.write("")
    st.markdown('<div class="dg-section">Safety status / Incident summary</div>', unsafe_allow_html=True)
    if not incidents.empty:
        drowsy = int((incidents["fatigue_level"] == "DROWSY").sum())
        critical = int((incidents["fatigue_level"] == "CRITICAL").sum())
        open_count = int((incidents["incident_status"] == "OPEN").sum())
        acknowledged = int((incidents["incident_status"] == "ACKNOWLEDGED").sum())
    else:
        drowsy = critical = open_count = acknowledged = 0

    summary = st.columns(4)
    summary_items = [
        ("DROWSY EVENTS", drowsy, "Fatigue warning events", "amber"),
        ("CRITICAL EVENTS", critical, "High-priority fatigue events", "red"),
        ("OPEN ALERTS", open_count, "Awaiting acknowledgement", "violet"),
        ("ACKNOWLEDGED", acknowledged, "Alerts acknowledged", "green"),
    ]
    for column, (label, value, note, accent) in zip(summary, summary_items):
        column.markdown(
            f'<div class="dg-card dg-card-{accent}"><div class="dg-card-label">{label}</div>'
            f'<div class="dg-card-value">{value:,}</div><div class="dg-card-note">{note}</div></div>',
            unsafe_allow_html=True
        )

    st.divider()
    if incidents.empty:
        st.info("No fatigue incidents recorded yet. Incident analytics will appear here when monitoring events are logged.")
    else:
        # DAILY AND MONTHLY STATISTICS
        st.markdown('<div class="dg-section">Analytics / Incident trends</div>', unsafe_allow_html=True)
        st.subheader("Daily and Monthly Incident Statistics")
        date_data = incidents.copy()
        date_data["Date"] = pd.to_datetime(date_data["timestamp"], errors="coerce")
        date_data["Month"] = date_data["Date"].dt.strftime("%Y-%m")
        chart_col1, chart_col2 = st.columns(2)

        with chart_col1:
            st.markdown("#### Daily incidents")
            daily_report = (
                date_data.dropna(subset=["Date"])
                .groupby(date_data["Date"].dt.date)
                .size().reset_index(name="Incidents")
            )
            if not daily_report.empty:
                st.line_chart(daily_report.set_index("Date"), use_container_width=True)
            else:
                st.info("No valid date information available.")

        with chart_col2:
            st.markdown("#### Monthly incidents")
            monthly_report = (
                date_data.dropna(subset=["Month"])
                .groupby("Month").size().reset_index(name="Incidents")
            )
            if not monthly_report.empty:
                st.bar_chart(monthly_report.set_index("Month"), use_container_width=True)
            else:
                st.info("No monthly data available.")

        st.divider()
        # STAGE 9: DRIVER FATIGUE RISK ANALYSIS
        st.markdown('<div class="dg-section">Risk intelligence / Driver analysis</div>', unsafe_allow_html=True)
        st.subheader("Driver-wise Fatigue Risk Analysis")
        driver_report = (
            incidents.groupby("driver_name", dropna=False)
            .agg(
                Total_Incidents=("incident_id", "count"),
                Drowsy=("fatigue_level", lambda x: (x == "DROWSY").sum()),
                Critical=("fatigue_level", lambda x: (x == "CRITICAL").sum())
            ).reset_index()
        )
        driver_report["Risk_Score"] = driver_report["Drowsy"] + (driver_report["Critical"] * 2)

        def calculate_risk(score):
            if score == 0:
                return "LOW"
            elif score <= 2:
                return "MODERATE"
            return "HIGH"

        driver_report["Risk_Level"] = driver_report["Risk_Score"].apply(calculate_risk)
        st.dataframe(driver_report, use_container_width=True, hide_index=True)

        st.subheader("Driver Risk Level Summary")
        risk_counts = driver_report["Risk_Level"].value_counts().reindex(["LOW", "MODERATE", "HIGH"], fill_value=0)
        risk_cols = st.columns(3)
        risk_cols[0].metric("Low Risk Drivers", int(risk_counts["LOW"]))
        risk_cols[1].metric("Moderate Risk Drivers", int(risk_counts["MODERATE"]))
        risk_cols[2].metric("High Risk Drivers", int(risk_counts["HIGH"]))

        risk_chart_col1, risk_chart_col2 = st.columns(2)
        with risk_chart_col1:
            st.markdown("#### Driver incident comparison")
            st.bar_chart(driver_report.set_index("driver_name")[["Drowsy", "Critical"]], use_container_width=True)
        with risk_chart_col2:
            st.markdown("#### Driver risk score")
            st.bar_chart(driver_report.set_index("driver_name")[["Risk_Score"]], use_container_width=True)

        st.caption(
            "Prototype risk indicator: Drowsy incident = 1 point, Critical incident = 2 points. "
            "These thresholds are illustrative and are not a validated driver safety assessment."
        )

        st.divider()
        st.markdown('<div class="dg-section">Fleet intelligence / Vehicle comparison</div>', unsafe_allow_html=True)
        st.subheader("Bus-wise Incident Comparison")
        bus_report = incidents.groupby("bus_number", dropna=False).size().reset_index(name="Total Incidents")
        st.dataframe(bus_report, use_container_width=True, hide_index=True)
        st.bar_chart(bus_report.set_index("bus_number"), use_container_width=True)

        st.divider()
        st.markdown('<div class="dg-section">Live records / Recent activity</div>', unsafe_allow_html=True)
        st.subheader("Latest Incidents")
        st.dataframe(incidents.head(10), use_container_width=True, hide_index=True)


# =====================================================
# LIVE CAMERA PAGE - CRITICAL-ONLY MULTILINGUAL ALERT
# =====================================================

elif page == "Live Camera":

    st.header("📷 Live Driver Fatigue Detection")
    st.write(
        "Monitor driver facial landmarks and fatigue indicators "
        "using your webcam."
    )
    st.info("Allow camera permission when your browser requests it.")
    st.warning(
        "Passenger announcements are triggered only when the driver "
        "status changes into CRITICAL."
    )

    webrtc_streamer(
        key="driveguard-camera",
        mode=WebRtcMode.SENDRECV,
        video_processor_factory=DriveGuardVideoProcessor,
        media_stream_constraints={"video": True, "audio": False},
        async_processing=True
    )

    st.caption("Metrics: EAR, MAR, PERCLOS, eye state and fatigue status.")
    st.divider()
    st.subheader("🚨 Critical Passenger Safety Announcement")

    english_message = (
        "Attention passengers. The driver requires immediate assistance. "
        "Please remain calm and follow the conductor's instructions."
    )
    telugu_message = (
        "ప్రయాణికులారా, డ్రైవర్‌కు తక్షణ సహాయం అవసరం. "
        "దయచేసి ప్రశాంతంగా ఉండి కండక్టర్ సూచనలను పాటించండి."
    )
    hindi_message = (
        "यात्रियों, चालक को तुरंत सहायता की आवश्यकता है। "
        "कृपया शांत रहें और कंडक्टर के निर्देशों का पालन करें।"
    )

    if "critical_announcement_pending" not in st.session_state:
        st.session_state.critical_announcement_pending = False
    if "critical_announcement_auto_play" not in st.session_state:
        st.session_state.critical_announcement_auto_play = False

    # Refresh only while waiting. Frequent Streamlit reruns while speech is
    # playing would recreate the audio iframe and interrupt the announcement.
    if not st.session_state.critical_announcement_pending:
        st_autorefresh(
            interval=1500,
            limit=None,
            key="critical_passenger_status_refresh"
        )

    camera_status = get_camera_status()
    passenger_alerts = get_passenger_alerts()
    critical_alerts = [a for a in passenger_alerts if a == "CRITICAL"]

    if camera_status != "CRITICAL":
        st.session_state.critical_announcement_pending = False
        st.session_state.critical_announcement_auto_play = False
    elif critical_alerts and not st.session_state.critical_announcement_pending:
        st.session_state.critical_announcement_pending = True
        st.session_state.critical_announcement_auto_play = True

    if camera_status == "CRITICAL" and st.session_state.critical_announcement_pending:

        st.error("🚨 CRITICAL ALERT: DRIVER REQUIRES IMMEDIATE ASSISTANCE")
        st.markdown("### English Announcement")
        st.write(english_message)
        st.markdown("### Telugu Announcement")
        st.write(telugu_message)
        st.markdown("### Hindi Announcement")
        st.write(hindi_message)

        speech_data = json.dumps(
            [
                {"text": english_message, "lang": "en-IN", "name": "English"},
                {"text": telugu_message, "lang": "te-IN", "name": "Telugu"},
                {"text": hindi_message, "lang": "hi-IN", "name": "Hindi"}
            ],
            ensure_ascii=False
        ).replace("<", "\\u003c")

        auto_play = st.session_state.critical_announcement_auto_play
        st.session_state.critical_announcement_auto_play = False

        speech_html = f"""
        <div style="background:#10243b;padding:18px;border-radius:12px;color:white;font-family:Arial,sans-serif;">
          <h3 style="color:#fca5a5;">🚨 CRITICAL PASSENGER ANNOUNCEMENT</h3>
          <p style="color:#cbd5e1;">Playback order: English → Telugu → Hindi</p>
          <p id="critical-status" style="color:#cbd5e1;">Preparing announcement...</p>
          <button id="enable-audio" style="background:#0284c7;color:white;border:0;border-radius:8px;padding:10px 14px;cursor:pointer;">Enable audio once</button>
          <button id="stop-critical" style="background:#475569;color:white;border:0;border-radius:8px;padding:10px 14px;cursor:pointer;">Stop</button>
        </div>
        <script>
        (() => {{
          const announcements = {speech_data};
          const autoPlay = {str(auto_play).lower()};
          const status = document.getElementById("critical-status");
          const enableButton = document.getElementById("enable-audio");
          const stopButton = document.getElementById("stop-critical");
          let stopped = false;
          let currentIndex = 0;
          let started = false;

          function speakNext() {{
            if (stopped) return;
            if (currentIndex >= announcements.length) {{
              status.textContent = "English, Telugu and Hindi announcements completed.";
              return;
            }}
            const item = announcements[currentIndex];
            const utterance = new SpeechSynthesisUtterance(item.text);
            utterance.lang = item.lang;
            utterance.rate = 0.9;
            utterance.onstart = () => {{ status.textContent = "Playing " + item.name + "..."; }};
            utterance.onend = () => {{ currentIndex += 1; speakNext(); }};
            utterance.onerror = (event) => {{
              status.textContent = "Speech could not play (" + item.name + "): " + event.error;
            }};
            window.speechSynthesis.speak(utterance);
          }}

          function startAnnouncement() {{
            if (started || stopped) return;
            if (!("speechSynthesis" in window)) {{
              status.textContent = "This browser does not support speech synthesis.";
              return;
            }}
            started = true;
            enableButton.style.display = "none";
            window.speechSynthesis.cancel();
            currentIndex = 0;
            speakNext();
          }}

          // Browser autoplay policies require one initial user gesture.
          // Save that permission for this browser and auto-play later alerts.
          enableButton.addEventListener("click", () => {{
            try {{ localStorage.setItem("driveguard_audio_enabled", "yes"); }} catch (e) {{}}
            startAnnouncement();
          }});

          stopButton.addEventListener("click", () => {{
            stopped = true;
            window.speechSynthesis.cancel();
            status.textContent = "Announcement stopped.";
          }});

          let audioEnabled = false;
          try {{ audioEnabled = localStorage.getItem("driveguard_audio_enabled") === "yes"; }} catch (e) {{}}

          if (autoPlay && audioEnabled) {{
            enableButton.style.display = "none";
            startAnnouncement();
          }} else if (autoPlay && !audioEnabled) {{
            status.textContent = "First-time setup: click Enable audio once. Future CRITICAL alerts will start automatically.";
          }} else {{
            status.textContent = "Audio is ready.";
          }}
        }})();
        </script>
        """

        st.components.v1.html(speech_html, height=190, scrolling=False)

        st.caption(
            "Audio plays on the device viewing this dashboard. This is not "
            "a physical bus PA broadcast or a remote passenger-phone alert."
        )

        if st.button("Clear displayed critical alert", key="clear_critical_announcement"):
            st.session_state.critical_announcement_pending = False
            st.session_state.critical_announcement_auto_play = False
            st.rerun()

    elif camera_status == "CRITICAL":
        st.warning("CRITICAL status detected. Waiting for the passenger alert event.")
    else:
        st.success(
            f"Camera status: {camera_status}. No passenger announcement is playing."
        )

    st.caption(
        "Only CRITICAL triggers passenger announcements. DROWSY, NORMAL "
        "and NO FACE do not trigger passenger voice alerts."
    )


# =====================================================
# BUSES PAGE
# =====================================================

elif page == "Buses":

    st.header("🚌 Bus Management")

    st.subheader("Registered Buses")

    st.metric("Total Buses", len(buses))

    st.dataframe(buses, use_container_width=True)

    download_csv(
        buses,
        "📥 Download Bus Report",
        "DriveGuard_Bus_Report.csv",
        "download_buses"
    )

    st.divider()

    st.subheader("Register New Bus")

    with st.form("add_bus_form"):

        bus_number = st.text_input("Bus Number")

        registration_number = st.text_input(
            "Registration Number"
        )

        capacity = st.number_input(
            "Bus Capacity",
            min_value=1,
            max_value=100,
            value=50
        )

        submitted = st.form_submit_button("Add Bus")

        if submitted:

            if not bus_number.strip() or not registration_number.strip():

                st.error("Please enter all bus details.")

            else:

                try:

                    add_bus(
                        bus_number,
                        registration_number,
                        int(capacity)
                    )

                    st.success("Bus registered successfully!")
                    st.rerun()

                except (ValueError, sqlite3.IntegrityError) as error:

                    st.error(str(error))


# =====================================================
# STAFF PAGE
# =====================================================

elif page == "Staff":

    st.header("👨‍✈️ Staff Management")

    st.subheader("Registered Staff")

    st.metric("Total Staff", len(staff))

    st.dataframe(staff, use_container_width=True)

    st.divider()

    st.subheader("Register New Staff")

    with st.form("add_staff_form"):

        name = st.text_input("Staff Name")

        role = st.selectbox(
            "Staff Role",
            ["DRIVER", "CONDUCTOR"]
        )

        phone = st.text_input("Phone Number")

        submitted = st.form_submit_button("Register Staff")

        if submitted:

            if not name.strip():

                st.error("Please enter the staff name.")

            else:

                try:

                    add_staff(name, role, phone)

                    st.success("Staff registered successfully!")
                    st.rerun()

                except (ValueError, sqlite3.IntegrityError) as error:

                    st.error(str(error))


# =====================================================
# ROUTES PAGE
# =====================================================

elif page == "Routes":

    st.header("🛣️ Route Management")

    st.subheader("Available Routes")

    st.dataframe(routes, use_container_width=True)

    st.divider()

    st.subheader("Add New Route")

    with st.form("add_route_form"):

        route_name = st.text_input("Route Name")

        origin = st.text_input("Starting Location")

        destination = st.text_input("Destination")

        submitted = st.form_submit_button("Add Route")

        if submitted:

            if not route_name.strip() or not origin.strip() or not destination.strip():

                st.error("Please fill in all route details.")

            else:

                try:

                    add_route(
                        route_name,
                        origin,
                        destination
                    )

                    st.success("Route added successfully!")
                    st.rerun()

                except (ValueError, sqlite3.IntegrityError) as error:

                    st.error(str(error))


# =====================================================
# TRIPS PAGE
# =====================================================

elif page == "Trips":

    st.header("📋 Trip Management")

    st.subheader("Existing Trip Assignments")

    st.dataframe(trips, use_container_width=True)

    download_csv(
        trips,
        "📥 Download Trip Report",
        "DriveGuard_Trip_Report.csv",
        "download_trips"
    )

    st.divider()

    st.subheader("Assign New Trip")

    drivers = staff[staff["role"] == "DRIVER"]
    conductors = staff[staff["role"] == "CONDUCTOR"]

    if buses.empty:

        st.warning("Please register a bus first.")

    elif routes.empty:

        st.warning("Please add a route first.")

    elif drivers.empty:

        st.warning("Please register a driver first.")

    elif conductors.empty:

        st.warning("Please register a conductor first.")

    else:

        bus_options = buses["bus_id"].tolist()
        route_options = routes["route_id"].tolist()
        driver_options = drivers["staff_id"].tolist()
        conductor_options = conductors["staff_id"].tolist()

        bus_labels = dict(zip(
            buses["bus_id"],
            buses["bus_number"]
        ))

        route_labels = dict(zip(
            routes["route_id"],
            routes["route_name"]
        ))

        driver_labels = dict(zip(
            drivers["staff_id"],
            drivers["name"]
        ))

        conductor_labels = dict(zip(
            conductors["staff_id"],
            conductors["name"]
        ))

        with st.form("add_trip_form"):

            selected_bus = st.selectbox(
                "Select Bus",
                bus_options,
                format_func=lambda x: bus_labels[x]
            )

            selected_route = st.selectbox(
                "Select Route",
                route_options,
                format_func=lambda x: route_labels[x]
            )

            selected_driver = st.selectbox(
                "Select Driver",
                driver_options,
                format_func=lambda x: driver_labels[x]
            )

            selected_conductor = st.selectbox(
                "Select Conductor",
                conductor_options,
                format_func=lambda x: conductor_labels[x]
            )

            service_date = st.date_input(
                "Service Date",
                value=date.today()
            )

            start_time = st.text_input(
                "Start Time (HH:MM)",
                value="09:00"
            )

            end_time = st.text_input(
                "End Time (HH:MM)",
                value="17:00"
            )

            submitted = st.form_submit_button("Assign Trip")

            if submitted:

                try:

                    start_dt = datetime.strptime(start_time, "%H:%M")
                    end_dt = datetime.strptime(end_time, "%H:%M")

                    if end_dt <= start_dt:

                        st.error("End time must be later than start time.")

                    else:

                        add_trip(
                            int(selected_bus),
                            int(selected_route),
                            int(selected_driver),
                            int(selected_conductor),
                            str(service_date),
                            start_time,
                            end_time
                        )

                        st.success("Trip assigned successfully!")
                        st.rerun()

                except ValueError as error:

                    st.error(str(error))

                except sqlite3.IntegrityError as error:

                    st.error(f"Database error: {error}")


# =====================================================
# INCIDENTS PAGE
# =====================================================

elif page == "Incidents":

    st.header("🚨 Fatigue Incident Records")

    if incidents.empty:

        st.info("No incidents recorded yet.")

    else:

        st.subheader("Filter Incidents")

        col1, col2, col3 = st.columns(3)

        with col1:

            level_filter = st.selectbox(
                "Fatigue Level",
                ["ALL", "DROWSY", "CRITICAL"]
            )

        with col2:

            status_filter = st.selectbox(
                "Incident Status",
                ["ALL", "OPEN", "ACKNOWLEDGED"]
            )

        with col3:

            driver_search = st.text_input(
                "Search Driver Name"
            )

        filtered = incidents.copy()

        if level_filter != "ALL":

            filtered = filtered[
                filtered["fatigue_level"] == level_filter
            ]

        if status_filter != "ALL":

            filtered = filtered[
                filtered["incident_status"] == status_filter
            ]

        if driver_search.strip():

            filtered = filtered[
                filtered["driver_name"].fillna("").str.contains(
                    driver_search.strip(),
                    case=False
                )
            ]

        st.divider()

        st.subheader("Filtered Incident Records")

        st.metric("Matching Incidents", len(filtered))

        if filtered.empty:

            st.warning("No incidents match your filters.")

        else:

            st.dataframe(
                filtered,
                use_container_width=True
            )

        download_csv(
            filtered,
            "📥 Download Incident Report (CSV)",
            "DriveGuard_Incident_Report.csv",
            "download_incidents"
        )

        st.divider()

        st.subheader("Incident Level Distribution")

        st.bar_chart(
            incidents["fatigue_level"].value_counts()
        )

        st.subheader("Incident Status Distribution")

        st.bar_chart(
            incidents["incident_status"].value_counts()
        )

        st.divider()

        # DRIVER-WISE REPORT

        st.subheader("Driver-wise Incident History")

        driver_history = incidents.groupby(
            "driver_name",
            dropna=False
        ).size().reset_index(name="Total Incidents")

        st.dataframe(
            driver_history,
            use_container_width=True
        )

        download_csv(
            driver_history,
            "📥 Download Driver-wise Report",
            "DriveGuard_Driver_Report.csv",
            "download_driver_report"
        )

        st.divider()

        # BUS-WISE REPORT

        st.subheader("Bus-wise Fatigue Report")

        bus_report = incidents.groupby(
            "bus_number",
            dropna=False
        ).size().reset_index(name="Total Incidents")

        st.dataframe(
            bus_report,
            use_container_width=True
        )

        download_csv(
            bus_report,
            "📥 Download Bus-wise Fatigue Report",
            "DriveGuard_Bus_Fatigue_Report.csv",
            "download_bus_fatigue_report"
        )

        st.divider()

        # ACKNOWLEDGEMENT TRACKING

        st.subheader("Incident Acknowledgement Tracking")

        acknowledgement_report = incidents[
            [
                "incident_id",
                "incident_status",
                "acknowledged_by_name",
                "acknowledged_at"
            ]
        ]

        st.dataframe(
            acknowledgement_report,
            use_container_width=True
        )


# =====================================================
# ACKNOWLEDGE INCIDENTS PAGE
# =====================================================

elif page == "Acknowledge Incidents":

    st.header("Acknowledge Fatigue Incidents")

    open_incidents = load_data("""
        SELECT
            i.incident_id,
            i.fatigue_level,
            i.timestamp,
            i.incident_message,
            b.bus_number,
            d.name AS driver_name,
            r.route_name,
            t.conductor_id,
            c.name AS conductor_name

        FROM incidents i

        LEFT JOIN trip_assignments t
            ON i.trip_id = t.trip_id

        LEFT JOIN buses b
            ON i.bus_id = b.bus_id

        LEFT JOIN staff d
            ON i.driver_id = d.staff_id

        LEFT JOIN routes r
            ON i.route_id = r.route_id

        LEFT JOIN staff c
            ON t.conductor_id = c.staff_id

        WHERE i.incident_status = 'OPEN'

        ORDER BY i.incident_id DESC
    """)

    if open_incidents.empty:

        st.success("No open incidents available.")

    else:

        st.dataframe(
            open_incidents,
            use_container_width=True
        )

        incident_ids = open_incidents["incident_id"].tolist()

        selected_incident = st.selectbox(
            "Select Incident ID",
            incident_ids
        )

        selected_row = open_incidents[
            open_incidents["incident_id"] == selected_incident
        ].iloc[0]

        st.subheader("Selected Incident Details")

        st.write("Bus:", selected_row["bus_number"])
        st.write("Driver:", selected_row["driver_name"])
        st.write("Route:", selected_row["route_name"])
        st.write("Fatigue Level:", selected_row["fatigue_level"])
        st.write("Assigned Conductor:", selected_row["conductor_name"])

        conductor_id = selected_row["conductor_id"]

        if pd.isna(conductor_id):

            st.error("No conductor is assigned to this trip.")

        else:

            if st.button("Acknowledge Incident"):

                success, message = acknowledge_incident(
                    int(selected_incident),
                    int(conductor_id)
                )

                if success:

                    st.success(message)
                    st.rerun()

                else:

                    st.error(message)


# =====================================================
# PASSENGER SAFETY ALERTS
# =====================================================

elif page == "Passenger Safety Alerts":

    st.markdown('<div class="dg-section">Passenger communication / Safety center</div>', unsafe_allow_html=True)
    st.title("Passenger Safety Alerts")
    st.write("Create bus-specific emergency notices, safety warnings and general announcements.")

    alert_col1, alert_col2, alert_col3 = st.columns(3)
    with sqlite3.connect(DB_PATH) as connection:
        active_count = pd.read_sql_query(
            "SELECT COUNT(*) AS total FROM passenger_alerts WHERE alert_status = 'ACTIVE'",
            connection
        ).iloc[0]["total"]
        emergency_count = pd.read_sql_query(
            "SELECT COUNT(*) AS total FROM passenger_alerts WHERE alert_type = 'EMERGENCY' AND alert_status = 'ACTIVE'",
            connection
        ).iloc[0]["total"]
        total_alert_count = pd.read_sql_query(
            "SELECT COUNT(*) AS total FROM passenger_alerts",
            connection
        ).iloc[0]["total"]

    alert_col1.metric("Active Alerts", int(active_count))
    alert_col2.metric("Active Emergencies", int(emergency_count))
    alert_col3.metric("Total Announcements", int(total_alert_count))

    st.divider()
    st.subheader("Create a Passenger Announcement")

    if buses.empty:
        st.warning("Register at least one bus before creating a bus-specific alert.")
    else:
        bus_options = [None] + buses["bus_id"].tolist()
        bus_labels = {None: "All buses"}
        bus_labels.update(dict(zip(buses["bus_id"], buses["bus_number"])))

        with st.form("passenger_safety_alert_form", clear_on_submit=True):
            selected_bus_id = st.selectbox(
                "Target Bus",
                bus_options,
                format_func=lambda value: bus_labels[value]
            )
            alert_type = st.selectbox(
                "Alert Category",
                ["EMERGENCY", "WARNING", "INFO"],
                format_func=lambda value: {
                    "EMERGENCY": "Emergency – urgent passenger safety notice",
                    "WARNING": "Warning – caution or unsafe situation",
                    "INFO": "Information – route or general announcement"
                }[value]
            )
            alert_title = st.text_input("Announcement Title", max_chars=100)
            alert_message = st.text_area("Announcement Message", max_chars=1000)
            created_by = st.text_input("Created By (Conductor / Admin)", value="Admin", max_chars=80)
            submitted = st.form_submit_button("Publish Announcement", use_container_width=True)

            if submitted:
                if not alert_title.strip() or not alert_message.strip() or not created_by.strip():
                    st.error("Please complete the title, message and created-by fields.")
                else:
                    try:
                        with sqlite3.connect(DB_PATH) as connection:
                            connection.execute("""
                                INSERT INTO passenger_alerts
                                (bus_id, alert_type, title, message, created_by)
                                VALUES (?, ?, ?, ?, ?)
                            """, (
                                int(selected_bus_id) if selected_bus_id is not None else None,
                                alert_type,
                                alert_title.strip(),
                                alert_message.strip(),
                                created_by.strip()
                            ))
                            connection.commit()
                        st.success("Passenger announcement saved successfully.")
                        st.rerun()
                    except sqlite3.Error as error:
                        st.error(f"Could not save the announcement: {error}")

    st.divider()
    st.subheader("Announcement History")

    alert_history = load_data("""
        SELECT
            a.alert_id,
            CASE WHEN a.bus_id IS NULL THEN 'ALL BUSES' ELSE b.bus_number END AS target_bus,
            a.alert_type,
            a.title,
            a.message,
            a.created_by,
            a.created_at,
            a.alert_status
        FROM passenger_alerts a
        LEFT JOIN buses b ON a.bus_id = b.bus_id
        ORDER BY a.alert_id DESC
    """)

    if alert_history.empty:
        st.info("No passenger announcements have been created yet.")
    else:
        active_alerts = alert_history[alert_history["alert_status"] == "ACTIVE"]
        if active_alerts.empty:
            st.info("There are no active passenger announcements.")
        else:
            st.markdown("#### Currently Active Announcements")
            for _, alert in active_alerts.iterrows():
                alert_type_value = str(alert["alert_type"])
                if alert_type_value == "EMERGENCY":
                    st.error(f"🚨 {alert['title']}  |  {alert['target_bus']}\n\n{alert['message']}")
                elif alert_type_value == "WARNING":
                    st.warning(f"⚠️ {alert['title']}  |  {alert['target_bus']}\n\n{alert['message']}")
                else:
                    st.info(f"ℹ️ {alert['title']}  |  {alert['target_bus']}\n\n{alert['message']}")
                st.caption(f"Created by {alert['created_by']} • {alert['created_at']} • Alert ID: {alert['alert_id']}")

                # Browser-based text-to-speech. Audio plays on the device
                # currently viewing this Streamlit page, not on a remote bus PA.
                import json
                speech_title = json.dumps(str(alert["title"])).replace("<", "\\u003c")
                speech_message = json.dumps(str(alert["message"])).replace("<", "\\u003c")
                speech_component = f"""
                <div style="display:flex;gap:10px;align-items:center;margin:4px 0 14px;">
                  <button id="play-{int(alert['alert_id'])}" style="background:#0284c7;color:white;border:0;border-radius:8px;padding:9px 16px;font-weight:700;cursor:pointer;">
                    🔊 Play Announcement
                  </button>
                  <button id="stop-{int(alert['alert_id'])}" style="background:#475569;color:white;border:0;border-radius:8px;padding:9px 16px;font-weight:700;cursor:pointer;">
                    ⏹ Stop
                  </button>
                  <span id="status-{int(alert['alert_id'])}" style="color:#94a3b8;font:13px Arial,sans-serif;"></span>
                </div>
                <script>
                (() => {{
                  const title = {speech_title};
                  const message = {speech_message};
                  const play = document.getElementById('play-{int(alert['alert_id'])}');
                  const stop = document.getElementById('stop-{int(alert['alert_id'])}');
                  const status = document.getElementById('status-{int(alert['alert_id'])}');
                  play.addEventListener('click', () => {{
                    if (!('speechSynthesis' in window)) {{
                      status.textContent = 'Speech is not supported by this browser.';
                      return;
                    }}
                    window.speechSynthesis.cancel();
                    const utterance = new SpeechSynthesisUtterance(title + '. ' + message);
                    utterance.lang = 'en-IN';
                    utterance.rate = 0.9;
                    utterance.onstart = () => status.textContent = 'Playing announcement…';
                    utterance.onend = () => status.textContent = 'Playback finished.';
                    utterance.onerror = () => status.textContent = 'Could not play audio. Check device sound settings.';
                    window.speechSynthesis.speak(utterance);
                  }});
                  stop.addEventListener('click', () => {{
                    if ('speechSynthesis' in window) window.speechSynthesis.cancel();
                    status.textContent = 'Playback stopped.';
                  }});
                }})();
                </script>
                """
                st.components.v1.html(speech_component, height=58, scrolling=False)

            st.markdown("#### Resolve an Announcement")
            active_ids = active_alerts["alert_id"].astype(int).tolist()
            selected_alert_id = st.selectbox(
                "Select active alert to resolve",
                active_ids,
                format_func=lambda alert_id: (
                    f"#{alert_id} – " + str(active_alerts.loc[active_alerts["alert_id"] == alert_id, "title"].iloc[0])
                ),
                key="resolve_passenger_alert_id"
            )
            if st.button("Mark Announcement as Resolved", key="resolve_passenger_alert_button"):
                with sqlite3.connect(DB_PATH) as connection:
                    connection.execute(
                        "UPDATE passenger_alerts SET alert_status = 'RESOLVED' WHERE alert_id = ?",
                        (int(selected_alert_id),)
                    )
                    connection.commit()
                st.success("Announcement marked as resolved.")
                st.rerun()

        with st.expander("View complete announcement history"):
            st.dataframe(alert_history, use_container_width=True, hide_index=True)
            download_csv(
                alert_history,
                "Download Passenger Alert History",
                "DriveGuard_Passenger_Alerts.csv",
                "download_passenger_alerts"
            )

    st.caption("Prototype note: announcements are currently saved and displayed in this dashboard. Android push delivery and physical bus-speaker playback will be connected in a later integration step.")


# =====================================================
# FOOTER
# =====================================================

st.divider()

st.caption(
    "DRIVEGUARD AI  •  Driver Fatigue Detection  •  Fleet Safety Monitoring"
)
