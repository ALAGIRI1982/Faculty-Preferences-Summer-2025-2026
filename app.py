import io
import base64
import tempfile
from pathlib import Path
from streamlit.components.v1 import declare_component
import math
import threading
import time
from html import escape
from datetime import datetime, timedelta, timezone
import gspread
import pandas as pd
import streamlit as st
from google.oauth2.service_account import Credentials
from openpyxl.styles import Border, Font, PatternFill, Side
from reportlab.lib import colors
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import getSampleStyleSheet
from reportlab.platypus import Paragraph, SimpleDocTemplate, Spacer, Table, TableStyle

# -----------------------------
# PAGE CONFIG & STYLING
# -----------------------------
st.set_page_config(page_title="TRA Lab Course Preference System | V9", layout="wide", initial_sidebar_state="collapsed")
# Emergency native fallback: append ?native=1 to the application URL.
_USE_NATIVE = str(st.query_params.get("native", "")).strip() == "1"

st.markdown(
    """
<style>
/* Approved colourful faculty dashboard — presentation only. */
.stApp {
    background: #eef0fc;
}
.block-container {
    background: transparent;
    padding: clamp(12px, 2vw, 26px);
    padding-top: 3.25rem;
    max-width: 1600px;
}
.portal-title {
    text-align: center;
    font-size: clamp(25px, 3.2vw, 42px);
    font-weight: 850;
    line-height: 1.12;
    color: #101b45;
    margin-bottom: 4px;
}
.portal-term {
    text-align: center;
    font-size: 18px;
    font-weight: 600;
    color: #475569;
    margin-bottom: 14px;
}
.deadline-strip {
    border-radius: 12px;
    padding: 13px 20px;
    background: #076850;
    color: #ffffff;
    box-shadow: 0 2px 8px #111b4420;
}
.deadline-row {
    display: flex;
    flex-wrap: wrap;
    align-items: center;
    justify-content: space-between;
    gap: 10px 22px;
}
.deadline-status {
    font-size: 15px;
    font-weight: 850;
    letter-spacing: .02em;
    color: #102c34;
    background: #e3fff4;
    border-radius: 999px;
    padding: 8px 15px;
    text-align: center;
}
.deadline-status.closed { color: #991b1b; background: #fff1f2; }
.deadline-counter {
    font-size: clamp(26px, 3.1vw, 42px);
    font-weight: 850;
    font-variant-numeric: tabular-nums;
    line-height: 1.15;
    color: #ffffff;
    white-space: nowrap;
}
.deadline-detail { font-size: 16px; font-weight: 700; color: #ffffff; }
.deadline-updated { font-size: 12px; color: #ffffff; opacity: .92; margin-top: 5px; }
.deadline-warning { font-size: 14px; font-weight: 750; color: #ffffff; margin-top: 5px; }
.employee-verified {
    display:flex;
    flex-wrap:wrap;
    align-items:center;
    gap:8px 18px;
    padding:8px 0;
    font-size:16px;
    line-height:1.4;
    color:#17263a;
}
.employee-verified .verified-status {
    font-weight:800;
    color:#166534;
    background:#dcfce7;
    border-radius:999px;
    padding:6px 12px;
}
.employee-verified .employee-name {font-weight:750;}
.faculty-stat-row {
    display:grid;
    grid-template-columns:repeat(3,minmax(0,1fr));
    gap:12px;
}
.faculty-stat {
    display:flex;
    align-items:center;
    justify-content:space-between;
    gap:10px;
    border-radius:11px;
    padding:14px 16px;
    color:#ffffff;
    box-shadow:0 2px 7px #111b4420;
}
.faculty-stat.eligible {background:#0759c7;}
.faculty-stat.submitted {background:#147c30;}
.faculty-stat.pending {background:#b84d05;}
.faculty-stat-label {font-size:clamp(13px,1.3vw,18px);font-weight:750;}
.faculty-stat-number {font-size:clamp(23px,2.7vw,38px);font-weight:850;font-variant-numeric:tabular-nums;line-height:1;}
.basket1, .basket2, .summary-header {
    padding: 11px 16px;
    border-radius: 9px;
    color: #ffffff;
    font-weight: 800;
    font-size: 20px;
    margin-bottom: 7px;
}
.basket1 { background: #1045d3; }
.basket2 { background: #c00065; }
.summary-header { background: #18354e; }
.basket-panel-heading {
    font-size:clamp(16px,1.4vw,20px);
    font-weight:800;
    color:#12203c;
    line-height:1.2;
    padding:4px 0;
}
.rank-panel-heading {
    display:flex;
    flex-wrap:wrap;
    align-items:center;
    justify-content:space-between;
    gap:6px;
}
.selected-count {
    font-weight:800;
    font-size:14px;
    padding:5px 10px;
    border-radius:999px;
    background:#dbeafe;
    color:#1d4ed8;
    white-space:nowrap;
}
.selected-count.b2 {background:#fce7f3;color:#a90c58;}
.course-pill, .course-pill-b2 {
    display:flex;
    align-items:flex-start;
    gap:8px;
    background: #e5edff;
    border-left: 4px solid #2563eb;
    border-radius: 7px;
    padding: 9px 10px;
    font-size: 15px;
    line-height: 1.4;
    font-weight: 650;
    color: #17263a;
    min-height: 39px;
    overflow-wrap: anywhere;
}
.course-pill-b2 { background: #fbe6f2; border-left-color: #be185d; }
.rank-number {
    display: inline-block;
    flex:0 0 auto;
    min-width: 30px;
    font-size: 16px;
    font-weight: 850;
    line-height: 1.35;
    border-radius:4px;
    padding:1px 3px;
    color: #1244c6;
    background:#c6d9ff;
    text-align:center;
}
.course-pill-b2 .rank-number { color: #a90c58; background:#f7c3e1; }
.course-title-text {min-width:0;overflow-wrap:anywhere;}
/* Keep Streamlit widgets on clean white cards instead of animating the page. */
[data-testid="stVerticalBlockBorderWrapper"] {background:#ffffff;border-radius:12px;}
[data-testid="stVerticalBlockBorderWrapper"] [data-testid="stVerticalBlockBorderWrapper"] {background:transparent;}
/* Streamlit versions use different test IDs; class scoping keeps this
   presentation from altering the Admin or the confirmation dialog. */
div[data-testid="stButton"] > button[kind="primary"] {
    background: #126b48;
    color: #ffffff;
    font-weight: 700;
    border-radius: 8px;
    min-height: 43px;
    width: 100%;
    border: none;
    font-size: 15px;
}
div[data-testid="stButton"] > button[kind="primary"]:disabled {
    color: #64748b !important;
    background: #e2e8f0 !important;
    cursor: not-allowed;
}
div[data-testid="stButton"] > button[kind="secondary"] {
    padding: 6px 8px;
    min-height: 36px;
    width: 100%;
    font-size: 14px;
    line-height: 1.3;
    border-radius: 7px;
    border: 1px solid #cbd5e1;
    background-color: #ffffff;
    color: #17263a;
}
div[data-testid="stButton"] > button[kind="secondary"]:hover:not(:disabled) {
    border-color: #2563eb;
    background-color: #eff6ff;
}
div[data-testid="stButton"] > button[kind="secondary"]:disabled {
    background: #f1f5f9;
    color: #94a3b8;
}
div[data-testid="stButton"] > button[kind="secondary"] p {
    white-space: normal;
    overflow-wrap: anywhere;
}
/* Scope course alignment to both keyed lists, including disabled buttons.
   Streamlit can center text inside a nested Markdown container, so align
   the button AND every label wrapper, not only the button's flex container. */
:is(.st-key-course_list_b1, .st-key-course_list_b2,
    [class*="st-key-add_b1_"], [class*="st-key-add_b2_"],
    [data-testid="stVerticalBlock"]:has(> :is([data-testid="stElementContainer"], .element-container) .course-list-alignment-anchor))
button {
    display: flex !important;
    align-items: center !important;
    justify-content: flex-start !important;
    text-align: left !important;
    width: 100% !important;
    min-height: 42px !important;
    padding: 9px 16px !important;
    box-sizing: border-box !important;
}
:is(.st-key-course_list_b1, .st-key-course_list_b2,
    [class*="st-key-add_b1_"], [class*="st-key-add_b2_"],
    [data-testid="stVerticalBlock"]:has(> :is([data-testid="stElementContainer"], .element-container) .course-list-alignment-anchor))
button > :is(div, span),
:is(.st-key-course_list_b1, .st-key-course_list_b2,
    [class*="st-key-add_b1_"], [class*="st-key-add_b2_"],
    [data-testid="stVerticalBlock"]:has(> :is([data-testid="stElementContainer"], .element-container) .course-list-alignment-anchor))
button [data-testid="stMarkdownContainer"] {
    width: 100% !important;
    min-width: 0 !important;
    flex: 1 1 auto !important;
    justify-content: flex-start !important;
    text-align: left !important;
}
:is(.st-key-course_list_b1, .st-key-course_list_b2,
    [class*="st-key-add_b1_"], [class*="st-key-add_b2_"],
    [data-testid="stVerticalBlock"]:has(> :is([data-testid="stElementContainer"], .element-container) .course-list-alignment-anchor))
button p {
    width: 100% !important;
    margin: 0 !important;
    text-align: left !important;
    white-space: normal !important;
    overflow-wrap: anywhere !important;
}
/* Legacy Streamlit fallback marker: keep its empty element out of layout. */
:is([data-testid="stElementContainer"], .element-container):has(.course-list-alignment-anchor) {
    display: none !important;
}
/* Basket-specific button colours are scoped only to their available lists. */
:is(.st-key-course_list_b1,[class*="st-key-add_b1_"]) button {
    background:#e9efff !important;
    color:#12203c !important;
    border:1px solid #bbcfff !important;
    font-weight:650 !important;
}
:is(.st-key-course_list_b2,[class*="st-key-add_b2_"]) button {
    background:#fce7f3 !important;
    color:#35162b !important;
    border:1px solid #efb9d5 !important;
    font-weight:650 !important;
}
:is(.st-key-course_list_b1,[class*="st-key-add_b1_"]) button:hover:not(:disabled) {
    background:#cadbff !important;border-color:#1045d3 !important;
}
:is(.st-key-course_list_b2,[class*="st-key-add_b2_"]) button:hover:not(:disabled) {
    background:#f6c8e2 !important;border-color:#c00065 !important;
}
:is(.st-key-course_list_b1,.st-key-course_list_b2,
    [class*="st-key-add_b1_"],[class*="st-key-add_b2_"]) button:disabled {
    color:#6b7280 !important;
    opacity:.78;
    cursor:not-allowed;
}
:is(.st-key-course_list_b1,.st-key-course_list_b2,
    [class*="st-key-add_b1_"],[class*="st-key-add_b2_"]) button p {
    font-size:15px !important;
    line-height:1.35 !important;
    font-weight:650 !important;
}
:is([class*="st-key-b1_up_"], [class*="st-key-b1_dn_"]) button:not(:disabled) {
    color:#1045d3 !important;border:1px solid #9dbafa !important;font-weight:800;
}
:is([class*="st-key-b2_up_"], [class*="st-key-b2_dn_"]) button:not(:disabled) {
    color:#c00065 !important;border:1px solid #eba6cd !important;font-weight:800;
}
:is([class*="st-key-b1_del_"],[class*="st-key-b2_del_"]) button:not(:disabled) {
    color:#c62828 !important;border:1px solid #efb6b6 !important;font-weight:800;
}
.stDownloadButton > button {
    background: #166534;
    color: #ffffff;
    font-weight: 700;
    border-radius: 8px;
    min-height: 43px;
    width: 100%;
    border: none;
    font-size: 15px;
}
@media (max-width: 700px) {
    .block-container { padding-left: 12px; padding-right: 12px; }
    .deadline-strip { padding: 12px 8px; }
    .deadline-detail { font-size: 13px; }
    .deadline-row {justify-content:center;text-align:center;gap:9px;}
    .deadline-counter {font-size:clamp(20px,6vw,30px);}
    .faculty-stat-row {gap:6px;}
    .faculty-stat {flex-direction:column;padding:9px 5px;gap:4px;}
    .faculty-stat-label {font-size:12px;}
    .faculty-stat-number {font-size:24px;}
    .basket1,.basket2 {font-size:17px;padding:10px;}
}

/* V8 shared colourful academic theme — main, admin, confirmation and receipt. */
.stApp,[data-testid="stAppViewContainer"],[data-testid="stMain"] {
    background:linear-gradient(145deg,#dfe5ff 0%,#f0e9ff 55%,#e5efff 100%) !important;
}
[data-testid="stSidebar"],[data-testid="stSidebarContent"] {
    background:linear-gradient(155deg,#e4ebff 0%,#f8e8fa 100%) !important;
}
.admin-brand {
    color:#fff;background:linear-gradient(110deg,#0b43c9,#6836c9,#a70d80);
    padding:15px 12px;border-radius:11px;font-size:19px;font-weight:850;
    margin:2px 0 6px;box-shadow:0 3px 10px #4337a82b;
}
[data-testid="stSidebar"] [data-testid="stExpander"],
[data-testid="stSidebar"] [data-testid="stForm"] {
    border:1px solid #bdc9ee !important;border-radius:10px !important;
    background:#ffffffdf !important;
}
[data-testid="stSidebar"] [data-testid="stMetric"] {
    background:linear-gradient(100deg,#dbeafe,#e9d5ff) !important;
    border-left:4px solid #2455da !important;border-radius:8px;padding:9px;
}
[data-testid="stSidebar"] [data-testid="stMetricValue"] {color:#1245bb;font-weight:800;}
[data-testid="stSidebar"] button[data-testid="stBaseButton-primary"],
[data-testid="stSidebar"] button[kind="primary"],
[data-testid="stSidebar"] button[data-testid="stBaseButton-secondaryFormSubmit"] {
    background:linear-gradient(100deg,#0848cf,#7932c8) !important;color:#fff !important;
    border:0 !important;font-weight:750;border-radius:8px;
}
[data-testid="stSidebar"] button:disabled {opacity:.62;}
[data-testid="stSidebar"] [data-testid="stForm"] input,
[data-testid="stSidebar"] [data-baseweb="select"] > div {
    background:#f2f5ff !important;border-color:#b4c5ed !important;color:#182953 !important;
}
[data-testid="stDialog"] div[role="dialog"],div[role="dialog"] {
    background:linear-gradient(145deg,#f0f4ff 0%,#fff 45%,#f9eafa 100%) !important;
    border:2px solid #c8c9f3 !important;border-radius:16px !important;
    box-shadow:0 14px 50px #182c6b35 !important;
}
[data-testid="stDialog"] h1,[data-testid="stDialog"] h2,[data-testid="stDialog"] h3,
div[role="dialog"] h1,div[role="dialog"] h2,div[role="dialog"] h3 {color:#1238a8 !important;}
div[role="dialog"] [data-testid="stButton"] button[data-testid="stBaseButton-primary"],
div[role="dialog"] [data-testid="stButton"] button[kind="primary"] {
    background:linear-gradient(110deg,#128043,#006d89) !important;color:#fff !important;
    border:0 !important;font-weight:800;
}
div[role="dialog"] [data-testid="stButton"] button[data-testid="stBaseButton-secondary"],
div[role="dialog"] [data-testid="stButton"] button[kind="secondary"] {
    background:#e8e9ff !important;color:#4136a0 !important;border:1px solid #b5b7ec !important;
}
.stDownloadButton > button,button[data-testid="stBaseButton-secondary"][kind="secondary"] {
    border-radius:8px;
}
.stDownloadButton > button {background:linear-gradient(105deg,#0b8b56,#076b91) !important;color:#fff !important;}
</style>
""",
    unsafe_allow_html=True,
)

if _USE_NATIVE:
    st.markdown(
        "<div class='portal-title'>TRA Lab Course Preference System</div>"
        "<div class='portal-term'>Winter 2026–2027</div>",
        unsafe_allow_html=True,
    )
else:
    st.markdown("""
    <style>
    .stApp {background:linear-gradient(145deg,#dfe5ff,#f0e9ff 55%,#e5efff) !important;}
    [data-testid="stAppViewContainer"], [data-testid="stMain"] {background:linear-gradient(145deg,#dfe5ff,#f0e9ff 55%,#e5efff) !important;}
    [data-testid="stHeader"] {background:transparent !important;}
    .block-container, [data-testid="stMainBlockContainer"] {
        max-width:1600px !important; padding:0.7rem clamp(7px,1.5vw,24px) 0.5rem !important;
        background:transparent !important; margin:auto !important;
    }
    iframe[title*="score_faculty_gui_v9"] {width:100% !important;border:0 !important;padding:0 !important;}
    </style>
    """, unsafe_allow_html=True)

# -----------------------------
# GOOGLE SHEETS CONNECTION
# -----------------------------
SPREADSHEET_ID = "1y1a9UvWW-xrIBR7-hEWn70I7NmsSHpX3AEspg-PLXfg"

@st.cache_resource
def get_write_lock():
    return threading.Lock()

write_lock = get_write_lock()

@st.cache_resource
def get_spreadsheet():
    scope = [
        "https://www.googleapis.com/auth/spreadsheets",
        "https://www.googleapis.com/auth/drive",
    ]
    creds = Credentials.from_service_account_info(
        st.secrets["gcp_service_account"], scopes=scope
    )
    client = gspread.authorize(creds)
    return client.open_by_key(SPREADSHEET_ID)

try:
    ss = get_spreadsheet()
except Exception as e:
    st.error(f"Database connection error: {e}")
    st.stop()

# -----------------------------
# PORTAL MODE & DATA LOADERS
# -----------------------------
# IST is a fixed UTC+05:30 offset; no additional timezone package is required.
IST = timezone(timedelta(hours=5, minutes=30), name="IST")

# New, independent settings keys avoid unexpectedly reopening a portal that
# was disabled under the previous manual-control system. Existing rows remain.
DEADLINE_KEY = "Preference_Deadline_IST"
UPDATED_KEY = "Deadline_Updated_At_IST"

def _parse_ist_timestamp(raw):
    if not raw:
        return None
    value = datetime.fromisoformat(str(raw).strip())
    return (value.replace(tzinfo=IST) if value.tzinfo is None
            else value.astimezone(IST))

def read_portal_settings():
    """Uncached read: the saved deadline is the only source of portal status."""
    try:
        settings_ws = ss.worksheet("Settings")
    except gspread.WorksheetNotFound:
        # Missing settings or no configured deadline means the portal is CLOSED.
        return {"deadline": None, "updated_at": None, "error": None}
    values = {
        str(row[0]).strip().upper(): str(row[1]).strip()
        for row in settings_ws.get_all_values()
        if len(row) >= 2 and str(row[0]).strip()
    }
    deadline = _parse_ist_timestamp(values.get(DEADLINE_KEY.upper(), ""))
    updated_at = _parse_ist_timestamp(values.get(UPDATED_KEY.upper(), ""))
    return {"deadline": deadline, "updated_at": updated_at, "error": None}

@st.cache_data(ttl=15)
def get_portal_settings():
    try:
        return read_portal_settings()
    except Exception as exc:
        # Do not accept submissions when the deadline cannot be verified.
        return {"deadline": None, "updated_at": None, "error": str(exc)}

def is_portal_open(settings, now=None):
    if settings["error"] or settings["deadline"] is None:
        return False
    return (now if now is not None else datetime.now(IST)) < settings["deadline"]

def get_portal_mode():
    return is_portal_open(get_portal_settings())

def set_portal_deadline(deadline, expected=None):
    """Save the deadline and audit timestamp together; preserve all other rows."""
    if deadline.tzinfo is None:
        raise ValueError("Deadline must include its timezone.")
    with write_lock:
        # Prevent a stale confirmation from overwriting a more recent change.
        current = read_portal_settings()
        if expected is not None and (current["deadline"], current["updated_at"]) != expected:
            get_portal_settings.clear()
            raise ValueError("The deadline was changed in another session. Review the latest deadline and confirm again.")
        try:
            settings_ws = ss.worksheet("Settings")
        except gspread.WorksheetNotFound:
            settings_ws = ss.add_worksheet(title="Settings", rows=5, cols=2)
        rows = settings_ws.get_all_values()
        positions = {str(row[0]).strip().upper(): idx
                     for idx, row in enumerate(rows, 1)
                     if row and str(row[0]).strip()}
        values = {
            DEADLINE_KEY: deadline.astimezone(IST).isoformat(),
            UPDATED_KEY: datetime.now(IST).isoformat(timespec="microseconds"),
        }
        next_row = len(rows) + 1
        updates = []
        for key, value in values.items():
            row_no = positions.get(key.upper())
            if row_no is None:
                row_no = next_row
                next_row += 1
            updates.append({"range": f"A{row_no}:B{row_no}", "values": [[key, value]]})
        required_rows = next_row - 1
        if required_rows > settings_ws.row_count:
            settings_ws.add_rows(required_rows - settings_ws.row_count)
        settings_ws.batch_update(updates, value_input_option="RAW")
        get_portal_settings.clear()

def format_deadline(deadline):
    return deadline.astimezone(IST).strftime("%d %b %Y, %I:%M %p IST")

def countdown_text(deadline, now=None):
    seconds = max(0, math.ceil((deadline - (now if now is not None else datetime.now(IST))).total_seconds()))
    days, seconds = divmod(seconds, 86400)
    hours, seconds = divmod(seconds, 3600)
    minutes, seconds = divmod(seconds, 60)
    return f"{days:02d}d : {hours:02d}h : {minutes:02d}m : {seconds:02d}s"

def countdown_color(deadline, now=None):
    remaining = (deadline - (now if now is not None else datetime.now(IST))).total_seconds()
    if remaining <= 3600:
        return "#b91c1c"
    if remaining <= 86400:
        return "#b45309"
    return "#15803d"

def _render_deadline_countdown(initial_settings, initial_open):
    # The original refresh and deadline-control logic is unchanged.
    latest = get_portal_settings()
    now = datetime.now(IST)
    effective_open = is_portal_open(latest, now)
    if latest != initial_settings or effective_open != initial_open:
        st.rerun(scope="app")
    if latest["error"] or latest["deadline"] is None:
        return
    deadline = latest["deadline"]
    if effective_open:
        status = "SUBMISSIONS OPEN"
        status_class = ""
        counter = countdown_text(deadline, now)
        color = countdown_color(deadline, now)
        remaining = (deadline - now).total_seconds()
        warning = ("Final hour — submit before the deadline." if remaining <= 3600
                   else "Less than 24 hours remaining." if remaining <= 86400
                   else "")
    else:
        status = "SUBMISSION CLOSED"
        status_class = " closed"
        counter = "00d : 00h : 00m : 00s"
        color = "#b91c1c"
        warning = "Enter your Employee ID to access your existing submission and PDF receipt."
    updated_html = ""
    if latest["updated_at"] is not None:
        updated = latest["updated_at"].strftime("%d %b %Y, %I:%M:%S %p IST")
        updated_html = f"<div class='deadline-updated'>Last updated: {updated}</div>"
    warning_html = f"<div class='deadline-warning'>{warning}</div>" if warning else ""
    # Keep warning categories identical; use a darker background for
    # white text and clear contrast in the compact horizontal status bar.
    bar_color = {"#15803d": "#076850", "#b45309": "#a34b09",
                 "#b91c1c": "#a51d24"}.get(color, "#076850")
    st.markdown(
        f"<div class='deadline-strip' style='background:{bar_color}'>"
        f"<div class='deadline-row'>"
        f"<div class='deadline-status{status_class}'>{status}</div>"
        f"<div class='deadline-counter'>{counter}</div>"
        f"<div class='deadline-detail'>Closing: {format_deadline(deadline)}</div>"
        f"</div>{warning_html}{updated_html}</div>",
        unsafe_allow_html=True,
    )

# Existing Streamlit versions supporting st.dialog also support fragments.
# Fall back to a static countdown on older versions without a fragment API.
if hasattr(st, "fragment"):
    render_deadline_countdown = st.fragment(run_every=1)(_render_deadline_countdown)
else:
    render_deadline_countdown = _render_deadline_countdown

@st.cache_data(ttl=300)
def load_courses(sheet_name):
    data = ss.worksheet(sheet_name).get_all_values()
    if not data or len(data) < 2:
        return []
    return [str(row[0]).strip() for row in data[1:] if row and str(row[0]).strip()]

@st.cache_data(ttl=300)
def load_employees():
    data = ss.worksheet("Faculty List").get_all_values()
    if not data or len(data) < 2:
        return pd.DataFrame(columns=["EmpID", "Name", "Designation"])
    headers = [str(h).strip() for h in data[0]]
    df = pd.DataFrame(data[1:], columns=headers)
    emp_col = next(
        (c for c in df.columns if "emp" in str(c).lower() or "id" in str(c).lower()),
        df.columns[0],
    )
    df["EmpID"] = df[emp_col].astype(str).str.strip().str.upper()
    return df

@st.cache_data(ttl=15)
def get_all_responses():
    try:
        return ss.worksheet("Responses").get_all_values()
    except Exception:
        return []

def get_submitted_map():
    records = get_all_responses()
    return {
        str(row[0]).strip().upper(): row
        for row in records[1:]
        if row and str(row[0]).strip()
    }

b1_courses = load_courses("Basket1")
b2_courses = load_courses("Basket2")
employees = load_employees()

# -----------------------------
# PDF & EXCEL GENERATORS
# -----------------------------
def generate_pdf(emp_id, name, designation, b1, b2, timestamp):
    buffer = io.BytesIO()
    doc = SimpleDocTemplate(buffer, pagesize=A4)
    styles = getSampleStyleSheet()
    content = [
        Paragraph("<b>FACULTY COURSE PREFERENCE REPORT (WINTER 2026-2027)</b>", styles["Title"]),
        Spacer(1, 15),
    ]
    info_table = Table(
        [["Employee ID", emp_id], ["Name", name], ["Designation", designation], ["Submitted At", timestamp]],
        colWidths=[130, 340],
    )
    info_table.setStyle(TableStyle([
        ("GRID", (0, 0), (-1, -1), 0.5, colors.grey),
        ("BACKGROUND", (0, 0), (0, -1), colors.whitesmoke),
        ("FONTNAME", (0, 0), (0, -1), "Helvetica-Bold"),
        ("PADDING", (0, 0), (-1, -1), 6),
    ]))
    content.extend([info_table, Spacer(1, 18)])

    for title, courses, color_hex in [
        ("Basket 1 Preferences", b1, "#2563eb"),
        ("Basket 2 Preferences", b2, "#ec4899"),
    ]:
        content.append(Paragraph(f"<b>{title}</b>", styles["Heading2"]))
        t_data = [["Preference", "Course Name"]] + [
            [f"#{i}", Paragraph(c, styles["Normal"])] for i, c in enumerate(courses, 1)
        ]
        t = Table(t_data, colWidths=[80, 390])
        t.setStyle(TableStyle([
            ("GRID", (0, 0), (-1, -1), 0.5, colors.grey),
            ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor(color_hex)),
            ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
            ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold"),
            ("ALIGN", (0, 0), (0, -1), "CENTER"),
            ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
            ("PADDING", (0, 0), (-1, -1), 6),
        ]))
        content.extend([t, Spacer(1, 15)])

    doc.build(content)
    buffer.seek(0)
    return buffer

def style_and_export_excel(df, sheet_name):
    excel_buffer = io.BytesIO()
    with pd.ExcelWriter(excel_buffer, engine="openpyxl") as writer:
        df.to_excel(writer, index=False, sheet_name=sheet_name)
        ws = writer.sheets[sheet_name]
        header_fill = PatternFill(start_color="548235", end_color="548235", fill_type="solid")
        row_fill = PatternFill(start_color="E2EFDA", end_color="E2EFDA", fill_type="solid")
        thin_border = Border(
            left=Side(style="thin", color="BFBFBF"),
            right=Side(style="thin", color="BFBFBF"),
            top=Side(style="thin", color="BFBFBF"),
            bottom=Side(style="thin", color="BFBFBF"),
        )
        for cell in ws[1]:
            cell.fill = header_fill
            cell.font = Font(bold=True, color="FFFFFF")
            cell.border = thin_border
        for r_idx in range(2, len(df) + 2):
            for c_idx in range(1, len(df.columns) + 1):
                c = ws.cell(row=r_idx, column=c_idx)
                c.fill = row_fill
                c.border = thin_border
        for col in ws.columns:
            max_len = max(len(str(cell.value or "")) for cell in col)
            ws.column_dimensions[col[0].column_letter].width = max_len + 4
    excel_buffer.seek(0)
    return excel_buffer

def build_admin_excel(resp_records):
    long_rows = []
    for row in resp_records[1:]:
        if len(row) < 17:
            continue
        e_id, e_name, e_desig = row[0].strip(), row[1].strip(), row[2].strip()
        for prefix, courses in [("B1P", row[3:10]), ("B2P", row[10:17])]:
            for pref_num, course in enumerate(courses, 1):
                if str(course).strip():
                    long_rows.append({
                        "EmpID": e_id,
                        "Name": e_name,
                        "Designation": e_desig,
                        "Attribute": f"{prefix}{pref_num}",
                        "Value": str(course).strip(),
                    })
    export_df = pd.DataFrame(long_rows, columns=["EmpID", "Name", "Designation", "Attribute", "Value"])
    return export_df, style_and_export_excel(export_df, "Preferences")

# -----------------------------
# SIDEBAR: ADMIN DASHBOARD
# -----------------------------
with st.sidebar:
    st.markdown("<div class='admin-brand'>🔐 Coordinator Portal</div>", unsafe_allow_html=True)
    with st.expander("Admin Dashboard"):
        admin_pwd = st.text_input("Admin Password", type="password")
        if not admin_pwd:
            st.session_state.pop("pending_deadline_change", None)
        if admin_pwd:
            if admin_pwd == st.secrets.get("admin_password", "admin123"):
                st.success("Access Granted")
                settings = get_portal_settings()
                if settings["error"]:
                    st.error("Unable to read deadline settings. Submissions are temporarily blocked.")
                    st.session_state.pop("pending_deadline_change", None)
                else:
                    now_ist = datetime.now(IST)
                    initial_deadline = settings["deadline"] or (now_ist + timedelta(hours=1))
                    initial_deadline = initial_deadline.astimezone(IST)
                    hours = list(range(1, 13))
                    minutes = list(range(60))
                    with st.form("portal_deadline_form"):
                        st.markdown("**Preference Submission Deadline**")
                        closing_date = st.date_input(
                            "Closing Date", value=initial_deadline.date(),
                            format="DD/MM/YYYY"
                        )
                        time_col1, time_col2 = st.columns(2)
                        with time_col1:
                            closing_hour = st.selectbox(
                                "Hour", hours, index=(initial_deadline.hour % 12 or 12)-1,
                                format_func=lambda v: f"{v:02d}"
                            )
                        with time_col2:
                            closing_minute = st.selectbox(
                                "Minute", minutes, index=initial_deadline.minute,
                                format_func=lambda v: f"{v:02d}"
                            )
                        closing_period = st.radio(
                            "AM / PM", ["AM", "PM"], index=int(initial_deadline.hour >= 12),
                            horizontal=True
                        )
                        st.caption("Indian Standard Time (IST)")
                        review_deadline = st.form_submit_button(
                            "Save / Update Deadline", use_container_width=True
                        )
                    if review_deadline:
                        hour24 = (closing_hour % 12) + (12 if closing_period == "PM" else 0)
                        candidate = datetime(
                            closing_date.year, closing_date.month, closing_date.day,
                            hour24, closing_minute, tzinfo=IST
                        )
                        st.session_state["pending_deadline_change"] = {
                            "candidate": candidate,
                            "expected": (settings["deadline"], settings["updated_at"]),
                        }

                    review = st.session_state.get("pending_deadline_change")
                    if review is not None:
                        candidate = review["candidate"]
                        with st.container(border=True):
                            st.markdown("**Confirm deadline change**")
                            if settings["deadline"] is not None:
                                st.caption(f"Current: {format_deadline(settings['deadline'])}")
                            st.markdown(f"New deadline: **{format_deadline(candidate)}**")
                            if candidate > datetime.now(IST):
                                st.success("The portal will OPEN immediately and close at this deadline.")
                            else:
                                st.warning("This deadline has passed. Saving it will CLOSE submissions immediately.")
                            confirm_col, cancel_col = st.columns(2)
                            with confirm_col:
                                confirm_change = st.button("Confirm & Save", key="confirm_deadline_change",
                                                           type="primary", use_container_width=True)
                            with cancel_col:
                                cancel_change = st.button("Cancel", key="cancel_deadline_change",
                                                          use_container_width=True)
                            if confirm_change:
                                try:
                                    set_portal_deadline(candidate, expected=review["expected"])
                                except Exception as exc:
                                    st.session_state.pop("pending_deadline_change", None)
                                    st.error(f"Unable to save deadline: {exc}")
                                else:
                                    st.session_state.pop("pending_deadline_change", None)
                                    st.rerun()
                            elif cancel_change:
                                st.session_state.pop("pending_deadline_change", None)
                                st.rerun()

                    if settings["deadline"] is None:
                        st.error("Status: **CLOSED — DEADLINE NOT CONFIGURED**")
                    elif is_portal_open(settings):
                        st.success("Status: **ACCEPTING PREFERENCES**")
                    else:
                        st.error("Status: **CLOSED — DEADLINE REACHED**")
                    if settings["deadline"] is not None:
                        st.caption(f"Closing deadline: {format_deadline(settings['deadline'])}")
                    if settings["updated_at"] is not None:
                        st.caption("Last updated: " + settings["updated_at"].strftime(
                            "%d %b %Y, %I:%M:%S %p IST"
                        ))

                if st.button("🔄 Refresh Live Data", use_container_width=True):
                    get_all_responses.clear()
                    load_employees.clear()
                    get_portal_settings.clear()
                    st.rerun()

                resp_records = get_all_responses()
                raw_resp_ids = [str(r[0]).strip().upper() for r in resp_records[1:] if r and str(r[0]).strip()]
                faculty_set = set(employees["EmpID"])
                valid_submitted = set(raw_resp_ids) & faculty_set
                total_faculty = len(faculty_set)

                st.metric("Total Responses", f"{len(raw_resp_ids)} / {total_faculty}")
                if total_faculty > 0:
                    st.progress(min(len(valid_submitted) / total_faculty, 1.0))

                pending_df = employees[~employees["EmpID"].isin(valid_submitted)]
                st.markdown(f"**⏳ Pending Faculty ({len(pending_df)})**")
                if not pending_df.empty:
                    st.dataframe(pending_df[["EmpID", pending_df.columns[1]]], hide_index=True, use_container_width=True)
                else:
                    st.info("All faculty have submitted!")

                if len(resp_records) > 1:
                    export_df, excel_buffer = build_admin_excel(resp_records)
                    st.download_button(
                        "📊 Download All Responses (.xlsx)",
                        data=excel_buffer,
                        file_name="winter_2026_2027_responses.xlsx",
                        mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
                        use_container_width=True,
                    )

                    if not export_df.empty:
                        st.markdown("**📈 Course Demand Summary**")
                        p1_counts = export_df[export_df["Attribute"].isin(["B1P1", "B2P1"])].groupby("Value").size().rename("#1 Picks")
                        total_counts = export_df.groupby("Value").size().rename("Total Picks")
                        demand_df = (
                            pd.concat([p1_counts, total_counts], axis=1)
                            .fillna(0)
                            .astype(int)
                            .sort_values(by=["#1 Picks", "Total Picks"], ascending=False)
                            .reset_index()
                            .rename(columns={"Value": "Course"})
                        )
                        st.dataframe(demand_df, hide_index=True, use_container_width=True)
                        st.download_button(
                            "📥 Download Course Demand (.xlsx)",
                            data=style_and_export_excel(demand_df, "Course_Demand"),
                            file_name="winter_2026_2027_course_demand.xlsx",
                            mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
                            use_container_width=True,
                        )
            else:
                st.session_state.pop("pending_deadline_change", None)
                st.error("Incorrect Password")

# -----------------------------
# SUBMISSION & CONFIRMATION DIALOG
# -----------------------------
def submit_with_retry(emp_id, name, designation, b1, b2):
    response_sheet = ss.worksheet("Responses")
    with write_lock:
        for attempt in range(3):
            try:
                live_ids = [str(x).strip().upper() for x in response_sheet.col_values(1) if x]
                if emp_id in live_ids:
                    return False, "duplicate", None
                # Re-read Settings immediately before each attempted append.
                # A stale browser, cached status, or open confirmation dialog
                # cannot bypass a missing or expired deadline.
                live_settings = read_portal_settings()
                if not is_portal_open(live_settings):
                    return False, "closed", None
                timestamp = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
                response_sheet.append_row(
                    [f"'{emp_id}", name, designation, *b1, *b2, timestamp],
                    value_input_option="USER_ENTERED",
                )
                return True, "ok", timestamp
            except Exception as e:
                if attempt < 2:
                    time.sleep(1.5 * (attempt + 1))
                else:
                    return False, str(e), None

@st.dialog("Confirm Your Course Preferences", width="large")
def confirm_submission_dialog(emp_id, name, designation):
    st.markdown(f"**Employee:** {name} (`{emp_id}`) — *{designation}*")
    st.warning("⚠️ Once locked, preferences cannot be modified. Please verify your exact ranking:")
    c1, c2 = st.columns(2)
    with c1:
        st.markdown("**📘 Basket 1 Ranking**")
        for i, c in enumerate(st.session_state.b1, 1):
            st.markdown(f"**#{i}.** {c}")
    with c2:
        st.markdown("**📗 Basket 2 Ranking**")
        for i, c in enumerate(st.session_state.b2, 1):
            st.markdown(f"**#{i}.** {c}")
    st.divider()
    btn_confirm, btn_cancel = st.columns(2)
    with btn_confirm:
        if st.button("✅ Confirm & Lock Submission", type="primary", use_container_width=True):
            with st.spinner("Saving to Google Sheets..."):
                success, msg, timestamp = submit_with_retry(
                    emp_id, name, designation, st.session_state.b1, st.session_state.b2
                )
            if success:
                st.session_state.pdf_buffer = generate_pdf(
                    emp_id, name, designation, st.session_state.b1, st.session_state.b2, timestamp
                )
                st.session_state.submitted_emp = emp_id
                get_all_responses.clear()
                st.rerun(scope="app")
            elif msg == "duplicate":
                st.error("🚫 Preferences were already submitted for this Employee ID.")
            elif msg == "closed":
                st.error("🔒 The portal is closed or the submission deadline has been reached.")
            else:
                st.error(f"Submission failed after retries: {msg}")
    with btn_cancel:
        if st.button("✏️ Go Back & Edit", use_container_width=True):
            st.rerun()

# -----------------------------
# STATE & LIST ACTIONS
# -----------------------------
for key, default in [("b1", []), ("b2", []), ("pdf_buffer", None), ("submitted_emp", None), ("last_emp_id", "")]:
    if key not in st.session_state:
        st.session_state[key] = default

def add_course(basket_key, course):
    if course not in st.session_state[basket_key] and len(st.session_state[basket_key]) < 7:
        st.session_state[basket_key].append(course)

def remove_course(basket_key, index):
    if 0 <= index < len(st.session_state[basket_key]):
        st.session_state[basket_key].pop(index)

def clear_basket(basket_key):
    st.session_state[basket_key] = []

def move_item(basket_key, index, direction):
    items = list(st.session_state[basket_key])
    new_idx = index + direction
    if 0 <= new_idx < len(items):
        items[index], items[new_idx] = items[new_idx], items[index]
        st.session_state[basket_key] = items


EXACT_FACULTY_HTML = r'''<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>TRA Lab Course Preference System</title>
<style>
:root{--navy:#0a103b;--blue:#064bdc;--pink:#c60066;--green:#087651;--white:#fff;--shadow:0 2px 7px #3d439a25;--bg:#e0e3fb}
*{box-sizing:border-box}html,body{margin:0;padding:0;background:transparent;color:var(--navy);font-family:"Segoe UI",Arial,sans-serif;font-size:16px}button,input{font:inherit}button{cursor:pointer}button:disabled{cursor:not-allowed}button:focus-visible,input:focus-visible,summary:focus-visible{outline:3px solid #6f9fff;outline-offset:2px}
#app{padding:6px 10px 10px;max-width:1600px;margin:auto}
.header{text-align:center;padding:0 0 12px}.header h1{font-size:clamp(25px,3vw,44px);font-weight:850;letter-spacing:-.035em;line-height:1.12;margin:0 0 6px}.term{font-size:clamp(16px,1.6vw,22px);font-weight:700;color:#4b5571;display:flex;align-items:center;justify-content:center;gap:22px}.term::before,.term::after{content:"";width:10%;height:1px;background:#929abb}
.deadline{display:grid;grid-template-columns:minmax(190px,1fr) minmax(262px,1.2fr) minmax(230px,1fr);align-items:center;background:#006650;color:white;border-radius:12px;min-height:64px;padding:10px 15px;gap:12px;box-shadow:var(--shadow);margin-bottom:12px}.deadline.amber{background:#a1530b}.deadline.red{background:#a51d24}.status-cell{text-align:center}.status-badge{display:inline-block;background:#ecfff9;color:#075747;border-radius:999px;padding:7px 20px;font-size:clamp(13px,1.26vw,18px);font-weight:850;white-space:nowrap}.deadline.red .status-badge{background:#fff0ef;color:#9d2026}.deadline.amber .status-badge{background:#fff1d6;color:#81420c}.timer{text-align:center;font-size:clamp(25px,3.0vw,42px);font-variant-numeric:tabular-nums;font-weight:850;line-height:1.12;white-space:nowrap;border-left:1px solid #ffffffa0;border-right:1px solid #ffffffa0;padding:0 8px}.closing{text-align:center;font-size:clamp(13px,1.4vw,20px);font-weight:750;line-height:1.25}.deadline-note{grid-column:1/-1;text-align:center;font-size:12px;font-weight:650;opacity:.93;line-height:1.15}.deadline-note:empty{display:none}
.identity{display:grid;grid-template-columns:minmax(280px,1.08fr) minmax(210px,.85fr) minmax(220px,1.1fr);align-items:center;min-height:56px;background:#fff;border-radius:10px;padding:8px 16px;box-shadow:var(--shadow);border:1px solid #cbd3ef;margin-bottom:14px;gap:16px}.identity-label{display:flex;align-items:center;gap:12px;min-width:0}.identity-label label{font-weight:750;white-space:nowrap;font-size:clamp(14px,1.45vw,20px);display:flex;align-items:center;gap:9px}.identity input{width:100%;min-width:75px;outline:none;background:#e7ebfa;border:1px solid #c8d1e8;border-radius:7px;padding:7px 11px;color:#151d40;font-weight:800;font-size:18px}.identity-status{text-align:center;font-size:clamp(14px,1.45vw,20px);font-weight:800;color:#176d32;border-left:1px solid #b6bed3;border-right:1px solid #b6bed3;padding:4px 8px;white-space:normal}.identity-status.invalid{color:#ae2634}.identity-status.idle{color:#56647e}.identity-person{display:flex;align-items:center;justify-content:center;font-size:clamp(13px,1.35vw,18px);font-weight:750;gap:9px;min-width:0;overflow-wrap:anywhere;text-align:center}.icon{width:24px;height:24px;display:inline-block;flex:none;vertical-align:middle;stroke:currentColor;stroke-width:2.2;fill:none;stroke-linecap:round;stroke-linejoin:round}
/* Step 1: the employee ID is the ONLY input shown before verification. */
.login-card{width:min(100%,540px);margin:clamp(35px,9vh,105px) auto 35px;background:#fff;border:1px solid #cad4ee;border-radius:16px;box-shadow:0 5px 24px #3d439a26;padding:30px 34px;text-align:center}
.login-icon{display:grid;place-items:center;width:58px;height:58px;background:#e6edff;color:#124bd2;border-radius:14px;margin:0 auto 14px}.login-icon .icon{width:33px;height:33px}
.login-card label{display:block;text-align:left;font-size:20px;font-weight:800;color:#10193e;margin:0 0 8px}
.login-card input{width:100%;border:1.5px solid #aabce7;border-radius:8px;background:#f5f7ff;padding:12px 14px;font-size:19px;font-weight:650;color:#14234b;margin-bottom:12px}
.verify-btn{width:100%;border:0;border-radius:8px;background:#064bdc;color:#fff;font-size:18px;font-weight:800;padding:12px 16px}.verify-btn:hover:not(:disabled){background:#003db9}.verify-btn:disabled{opacity:.65}
.login-error{color:#a51d24;background:#fff0f0;border:1px solid #f1bfc4;border-radius:8px;padding:10px 12px;text-align:left;font-size:15px;font-weight:700;margin-top:13px}
.identity-id{background:#e7ebfa;border:1px solid #c8d1e8;border-radius:7px;padding:7px 11px;min-width:80px;overflow-wrap:anywhere;font-size:18px;font-weight:800;color:#151d40}
.change-id{border:1px solid #b9c9ec;background:#f4f6ff;color:#1649bb;border-radius:6px;padding:5px 8px;font-size:12px;font-weight:750;white-space:nowrap}
.identity-person{flex-wrap:wrap;justify-content:flex-start;gap:5px 9px;text-align:left}.identity-person .person-text{display:flex;flex-wrap:wrap;gap:3px 12px;align-items:center}.identity-person small{font-size:12px;font-weight:650;color:#586786}.identity-person b{font-weight:800}
@media(max-width:570px){.login-card{margin:35px auto;padding:22px 17px}.identity-label{flex-wrap:wrap}}
.stat-grid{display:grid;grid-template-columns:repeat(3,minmax(0,1fr));gap:22px;margin-bottom:8px}.stat{background:#075aca;border-radius:10px;display:flex;align-items:center;justify-content:space-between;padding:11px 20px;min-height:65px;color:#fff;box-shadow:var(--shadow);gap:12px}.stat.submitted{background:#159127}.stat.pending{background:#e78204}.stat-label{display:flex;align-items:center;gap:10px;font-size:clamp(14px,1.6vw,23px);font-weight:800}.stat .icon{width:30px;height:30px}.stat-value{border-left:1px solid #ffffffad;min-width:35%;text-align:center;font-size:clamp(28px,3.2vw,46px);line-height:1;font-weight:850;font-variant-numeric:tabular-nums}
.pending-wrap{background:white;border:1px solid #cbd3ef;border-radius:8px;box-shadow:var(--shadow);margin-bottom:15px;overflow:hidden}.pending-toggle{width:100%;text-align:left;border:0;background:#fff;color:#101838;padding:8px 16px;display:flex;align-items:center;gap:14px;font-size:clamp(14px,1.4vw,19px);font-weight:800;min-height:37px}.pending-toggle .chev{font-size:19px;transform:rotate(0);color:#1246a4}.pending-toggle[aria-expanded=true] .chev{transform:rotate(180deg)}.pending-content{padding:12px 16px;max-height:310px;overflow:auto;border-top:1px solid #e2e7f4}.pending-content table{width:100%;border-collapse:collapse;text-align:left;font-size:14px}.pending-content th,.pending-content td{padding:7px 9px;border-bottom:1px solid #e5e9f5}.pending-content th{position:sticky;top:0;background:#eef1fc;color:#13234b}.pending-content .tag{color:#a84e03;font-weight:800}.refresh{border:1px solid #aac0e8;background:#eff3ff;color:#1547b7;border-radius:6px;padding:7px 13px;margin-bottom:8px;font-weight:700}.notice{font-size:14px;background:#fff9e6;border:1px solid #e9d7a0;border-radius:8px;padding:11px 14px;margin-bottom:12px;color:#725009}
.basket{--accent:#064bde;--pale:#e7edff;--mid:#ccdcff;--panel:#f0f3ff;--edge:#b8c9f1;background:#fff;border:1px solid #cad1ee;border-radius:16px;padding:6px 8px 8px;box-shadow:var(--shadow);margin-bottom:13px}.basket.b2{--accent:#c50065;--pale:#fce4f1;--mid:#f8c7e2;--panel:#fff0f7;--edge:#edc7de}.basket-header{display:flex;align-items:center;gap:12px;padding:8px 18px;background:var(--accent);color:#fff;border-radius:9px;font-size:clamp(17px,1.85vw,25px);font-weight:850;min-height:40px;line-height:1.25;margin-bottom:6px}.basket-header .icon{width:27px;height:27px}.panels{display:grid;grid-template-columns:1fr 1fr;gap:21px}.panel{min-width:0;background:var(--panel);border:1px solid var(--edge);border-radius:11px;padding:7px 11px 9px}.panel-title{display:flex;align-items:center;justify-content:space-between;gap:7px;font-size:clamp(16px,1.7vw,22px);font-weight:850;line-height:1.2;margin:0 0 6px;min-height:25px}.panel-title span:first-child{min-width:0}.selected-chip{border-radius:999px;padding:5px 13px;background:var(--mid);color:var(--accent);font-size:clamp(12px,1.25vw,16px);font-weight:850;white-space:nowrap}.search-box{display:flex;align-items:center;background:#fff;border:1px solid #bdc5dc;border-radius:999px;padding:3px 11px;gap:8px;margin-bottom:7px;min-height:32px}.search-box .icon{width:18px;height:18px;color:#6d7587}.search-box input{width:100%;background:transparent;outline:none;border:0;color:#202940;font-size:15px;min-width:0;padding:3px 0}.course-list,.rank-list{height:117px;overflow-y:auto;scrollbar-width:thin;scrollbar-color:#aeb6c9 transparent;display:flex;flex-direction:column;gap:5px;padding:0 5px 0 0}.course-list::-webkit-scrollbar,.rank-list::-webkit-scrollbar{width:8px}.course-list::-webkit-scrollbar-thumb,.rank-list::-webkit-scrollbar-thumb{background:#aeb6c9;border-radius:8px}.course{width:100%;background:var(--pale);color:#151933;border:0;border-radius:5px;display:flex;text-align:left;align-items:flex-start;gap:13px;padding:6px 11px;min-height:31px;font-size:clamp(13px,1.35vw,18px);font-weight:700;line-height:1.28;flex-shrink:0}.course .plus{flex:0 0 24px;text-align:center;color:var(--accent);font-size:24px;font-weight:850;line-height:1}.course .name{flex:1;min-width:0;overflow-wrap:anywhere}.course:hover:not(:disabled){background:var(--mid);outline:1px solid var(--accent)}.course:disabled{opacity:.57}.rank-tools{display:flex;align-items:center;justify-content:space-between;gap:6px;margin-bottom:7px;font-size:12px;color:#65718d;min-height:27px}.rank-tools .clear{padding:4px 10px;border:1px solid var(--edge);background:#fff;border-radius:5px;color:var(--accent);font-weight:750;white-space:nowrap}.rank-tools .clear:disabled{opacity:.55}.rank-row{display:grid;grid-template-columns:minmax(0,1fr) 36px 36px 36px;align-items:stretch;gap:9px;min-height:32px;flex-shrink:0}.rank-name{display:flex;align-items:flex-start;background:var(--pale);border-radius:5px;gap:9px;min-width:0;font-size:clamp(13px,1.35vw,18px);font-weight:750;padding:5px 8px;line-height:1.25;overflow-wrap:anywhere}.rank-no{background:var(--mid);color:var(--accent);padding:2px 8px;border-radius:5px;font-weight:850;flex:0 0 auto;min-width:44px;text-align:center}.rank-act{border:1px solid var(--edge);background:#fff;border-radius:6px;color:var(--accent);font-size:22px;font-weight:850;line-height:1;min-height:31px;padding:2px}.rank-act.delete{color:#d12c25;border-color:#d99b9a}.rank-act:hover:not(:disabled){background:var(--mid)}.rank-act:disabled{opacity:.33}.rank-empty{color:#62718e;text-align:center;font-size:14px;padding:20px 6px}
.footer{display:flex;align-items:center;justify-content:space-between;gap:16px;background:#fff;border:1px solid #cbd3ef;border-radius:12px;box-shadow:var(--shadow);padding:10px 14px;min-height:62px}.footer-note{display:flex;align-items:center;gap:12px;font-size:clamp(14px,1.45vw,20px);font-weight:800}.footer-note .info-icon{display:grid;place-items:center;background:#0750dd;color:white;border-radius:50%;width:32px;height:32px;flex:none;font-family:Georgia,serif;font-size:22px}.footer-actions{display:flex;align-items:center;gap:8px;flex-wrap:wrap;justify-content:flex-end}.submit-btn,.pdf-btn{border:0;background:#13663e;color:#fff;font-weight:800;border-radius:9px;padding:12px 22px;font-size:clamp(14px,1.45vw,20px);white-space:normal;display:flex;align-items:center;justify-content:center;gap:8px}.submit-btn:disabled{background:#a0abbd;color:#f7f9ff}.pdf-btn{background:#0b6b4c}.submit-btn:hover:not(:disabled),.pdf-btn:hover{filter:brightness(1.08)}.locked-note{color:#12743b}.busy{opacity:.8;cursor:progress}.empty-msg{font-size:14px;color:#62718e;padding:7px 5px}
@media(min-width:1250px){.course-list,.rank-list{height:128px}.rank-row{grid-template-columns:minmax(0,1fr) 44px 44px 44px}.panel{padding:9px 15px 12px}.basket{padding:6px 8px 9px}.course{min-height:35px}.rank-act{min-height:34px}}
@media(max-width:850px){#app{padding:5px 4px 7px}.deadline{grid-template-columns:1fr 1fr;gap:7px}.deadline .timer{border-right:0;min-width:0}.deadline .closing{grid-column:1/-1}.identity{grid-template-columns:1fr 1fr;gap:8px}.identity-label{grid-column:1/-1}.identity-status{border:0;text-align:left}.identity-person{justify-content:flex-end}.stat-grid{gap:8px}.stat{padding:8px 10px;min-height:54px}.stat .icon{width:20px;height:20px}.stat-label{gap:5px}.panels{gap:10px}.rank-row{grid-template-columns:minmax(0,1fr) 28px 28px 28px;gap:4px}.rank-no{min-width:32px;padding:2px 4px}.rank-act{font-size:18px}.course{gap:5px;padding:6px}.course .plus{flex-basis:17px}.selected-chip{padding:5px 8px}.footer{flex-wrap:wrap}.footer-actions{width:100%}.submit-btn,.pdf-btn{flex:1}}
@media(max-width:570px){.header h1{font-size:25px}.term{font-size:16px;gap:8px}.deadline{display:flex;flex-direction:column;gap:7px}.deadline .timer{border:0;font-size:31px}.identity{grid-template-columns:1fr;padding:8px 10px}.identity-label{grid-column:1}.identity-status,.identity-person{justify-content:flex-start;text-align:left}.stat-grid{gap:5px}.stat{flex-direction:column;gap:4px;padding:7px 4px}.stat-value{border:0;font-size:28px}.stat-label{font-size:12px}.stat .icon{width:18px;height:18px}.panels{grid-template-columns:1fr;gap:8px}.basket-header{font-size:17px;padding:7px 10px}.course-list,.rank-list{height:128px}.rank-row{grid-template-columns:minmax(0,1fr) 34px 34px 34px;gap:6px}.footer{padding:8px}.footer-note{font-size:14px}}

/* V8 colour treatment applied to every faculty-facing state. */
.header h1{background:linear-gradient(100deg,#101d70 10%,#294cbd 52%,#8f146e 93%);color:#192b80;background-clip:text;-webkit-background-clip:text;-webkit-text-fill-color:transparent}
.term{color:#45538b}.term::before,.term::after{background:linear-gradient(90deg,#718cf2,#c958aa)}
.login-card{background:linear-gradient(145deg,#0e38b5 0%,#5845c7 59%,#a90a83 100%);border:1px solid #7b80e7;color:#fff;box-shadow:0 12px 38px #483cb748}
.login-icon{color:#fff;background:#ffffff27;border:1px solid #ffffff5a;box-shadow:0 3px 10px #162c962b}
.login-card label{color:#fff;font-weight:850}
.login-card input{background:#fff;color:#112353;border:2px solid #cad7ff;box-shadow:inset 0 1px 3px #182b7712}
.login-card input:focus{outline:3px solid #8ef0d0;outline-offset:1px}
.verify-btn{background:linear-gradient(100deg,#00935c,#007a91);color:#fff;box-shadow:0 4px 12px #16318f35;font-weight:850}
.verify-btn:hover:not(:disabled){background:linear-gradient(100deg,#007c4d,#006b80)}
.login-error{background:#fff0f2;color:#9c1542;border:1px solid #f1a9bc}
.deadline{background:linear-gradient(105deg,#00664e,#087d65,#006b75)}
.deadline.amber{background:linear-gradient(105deg,#a14a04,#bd6c08)}
.deadline.red{background:linear-gradient(105deg,#a51d24,#be3151)}
.status-badge{box-shadow:0 1px 3px #062f3d35}
.identity{background:linear-gradient(100deg,#f8f9ff,#ffffff 45%,#eaf4ff);border-color:#bccaf0}
.identity-id{background:#e0e9ff;border-color:#b1c6f6;color:#163ba4}
.change-id{background:#e4eaff;color:#2348c0;border-color:#b4c4f0}
.identity-status{color:#13833f}.identity-person{color:#132d79}
.stat{background:linear-gradient(105deg,#064aae,#0876e5)}
.stat.submitted{background:linear-gradient(105deg,#08762b,#16a644)}
.stat.pending{background:linear-gradient(105deg,#d26903,#f7950a)}
.pending-wrap{border-color:#c0c9f0;background:#fff}
.pending-toggle{background:linear-gradient(100deg,#f4f7ff,#fff 60%,#f8edfc);color:#18338b}
.pending-content th{background:#dce7ff;color:#24439c}
.pending-content tbody tr:nth-child(even){background:#f2f5ff}
.pending-content .tag{display:inline-block;background:#fff0d8;color:#9d5708;border-radius:999px;padding:3px 8px}
.refresh{background:linear-gradient(100deg,#dce8ff,#eee5ff);border-color:#aebfea;color:#2648aa}
.basket{background:#fff;border-color:#bfc9f0;box-shadow:0 3px 12px #424e9625}
.basket.b1 .basket-header{background:linear-gradient(100deg,#0950ce,#163bd9 80%,#4140d0)}
.basket.b2 .basket-header{background:linear-gradient(100deg,#b80061,#d40977 75%,#a90088)}
.basket.b1 .panel{background:linear-gradient(145deg,#eaf0ff,#f6f8ff)}
.basket.b2 .panel{background:linear-gradient(145deg,#fce8f2,#fff5fa)}
.basket.b1 .panel-title{color:#153a98}.basket.b2 .panel-title{color:#9c175c}
.basket.b1 .course,.basket.b1 .rank-name{background:#dfe8ff;color:#152c6e}
.basket.b2 .course,.basket.b2 .rank-name{background:#f9dfee;color:#641547}
.basket.b1 .course:hover:not(:disabled){background:#c7d8ff}
.basket.b2 .course:hover:not(:disabled){background:#f4c4e1}
.basket.b1 .selected-chip,.basket.b1 .rank-no{background:#bad1ff;color:#1545c4}
.basket.b2 .selected-chip,.basket.b2 .rank-no{background:#f7bedc;color:#ab115a}
.basket .rank-act.delete{background:#fff2f4;color:#c52c3e;border-color:#e2a9b2}
.footer{background:linear-gradient(100deg,#f2f6ff,#fff 55%,#f4ebff);border-color:#bfcbec}
.footer-note{color:#17347f}.footer-note.locked-note{color:#14783f}
.submit-btn,.pdf-btn{background:linear-gradient(100deg,#0e8b4d,#067a85)}
.submit-btn:disabled{background:#a0abbd;color:#fff}
.notice{background:#fff1da;border-color:#efc887;color:#8e480b}
/* V9: all selected ranks must be fully visible in both baskets.
   No nested scrolling, clipping or fixed height for Your Ranked Preferences.
   Keep Available Courses scrollable because that list can exceed seven. */
.panels{align-items:stretch}
.panel{display:flex;flex-direction:column;min-height:0;min-width:0}
.rank-list{
    height:auto !important;
    max-height:none !important;
    min-height:117px;
    overflow:visible !important;
    flex:0 0 auto;
    padding-right:0;
}
.rank-row{flex-shrink:0;min-height:34px}
.rank-name{min-height:34px;overflow:visible;overflow-wrap:anywhere;word-break:normal}
.rank-row .rank-act{height:auto;min-height:34px}
.course-list{
    flex:1 1 117px;
    min-height:117px;
    height:117px;
    overflow-y:auto;
}
@media(min-width:1250px){.rank-list{min-height:128px}.course-list{flex-basis:128px;min-height:128px;height:128px}}
@media(max-width:570px){.rank-list{min-height:128px}.course-list{flex-basis:128px;min-height:128px;height:128px}}
</style>
</head>
<body><main id="app" aria-live="off"></main>
<script>
"use strict";
const root=document.getElementById("app");
let payload=null,busy=false,serverOffset=0,seenExpiry=false,frameHeight=0;
let search={b1:"",b2:""},pendingOpen=false,oldEmp="",scrolls={b1:0,b2:0,r1:0,r2:0};
const esc=x=>String(x??"").replace(/[&<>"']/g,c=>({"&":"&amp;","<":"&lt;",">":"&gt;",'"':"&quot;","'":"&#39;"}[c]));
const glyphs={
 people:'<circle cx="8" cy="7" r="3"/><circle cx="17" cy="8" r="2.5"/><path d="M2 21v-3a6 6 0 0 1 12 0v3M15 14a5 5 0 0 1 7 4v3"/>',
 document:'<rect x="5" y="3" width="14" height="18" rx="2"/><path d="M8 8h8M8 12h8M8 16h4m1 2 2 2 5-5"/>',
 clock:'<circle cx="12" cy="12" r="10"/><path d="M12 6v7l5 3"/>',
 id:'<rect x="2" y="4" width="20" height="16" rx="2"/><circle cx="8" cy="9" r="2.5"/><path d="M4 16q4-5 8 0m3-6h5m-5 4h5"/>',
 cap:'<path d="m2 9 10-5 10 5-10 5zm4 3v6q6 4 12 0v-6m4-3v7"/>',
 basket:'<path d="M2 10h20l-3 11H5zm5 0 5-7 5 7M8 14v4m4-4v4m4-4v4"/>',
 search:'<circle cx="10" cy="10" r="6"/><path d="m15 15 6 6"/>',
 send:'<path d="m2 12 20-10-7 20-4-9zM11 13 22 2"/>'
};
function icon(name){return '<svg aria-hidden="true" class="icon" viewBox="0 0 24 24">'+glyphs[name]+'</svg>'}
function send(type,data={}){window.parent.postMessage({isStreamlitMessage:true,type,...data},"*")}
function setHeight(){const h=Math.ceil(root.getBoundingClientRect().height+4);if(h!==frameHeight){frameHeight=h;send("streamlit:setFrameHeight",{height:h})}}
function emit(action,details={}){if(busy)return;busy=true;root.setAttribute("aria-busy","true");send("streamlit:setComponentValue",{value:{nonce:(globalThis.crypto?.randomUUID?.()||Date.now()+"-"+Math.random()),action,...details},dataType:"json"})}
function remaining(){return payload?.deadline_epoch_ms ? Math.max(0,Math.ceil((payload.deadline_epoch_ms-(Date.now()+serverOffset))/1000)):0}
function formatTimer(n){const d=Math.floor(n/86400),h=Math.floor(n%86400/3600),m=Math.floor(n%3600/60),s=n%60;return [d,h,m,s].map((v,i)=>String(v).padStart(2,"0")+["d","h","m","s"][i]).join(" : ")}
function effectiveOpen(){return Boolean(payload?.portal_open&&remaining()>0)}
function canEdit(){return Boolean(payload?.verified&&!payload?.locked&&effectiveOpen())}
function stats(){if(!payload.verified)return "";if(!payload.stats)return '<div class="notice">Submission status is temporarily unavailable. <button class="refresh" id="refresh-status">Refresh</button></div>';
 const s=payload.stats;return '<div class="stat-grid">'+[['eligible','Eligible','people'],['submitted','Submitted','document'],['pending','Pending','clock']].map(([key,label,g])=>'<div class="stat '+key+'"><div class="stat-label">'+icon(g)+esc(label)+'</div><div class="stat-value">'+esc(s[key])+'</div></div>').join("")+'</div>'+
 '<div class="pending-wrap"><button type="button" class="pending-toggle" id="pending-toggle" aria-expanded="'+pendingOpen+'"><span class="chev">⌄</span>View Pending Faculty ('+esc(s.pending)+')</button>'+
 (pendingOpen?'<div class="pending-content"><button class="refresh" id="refresh-status">Refresh Submission Status</button>'+(!payload.pending.length?'<div>All eligible faculty have submitted!</div>':'<table><thead><tr><th>ERP ID</th><th>Faculty Name</th><th>Status</th></tr></thead><tbody>'+payload.pending.map(x=>'<tr><td>'+esc(x.erp)+'</td><td>'+esc(x.name)+'</td><td class="tag">Pending</td></tr>').join("")+'</tbody></table>')+'<div class="empty-msg">Only submission status is shared, not individual preferences.</div></div>':'')+'</div>'}
function courseRows(b){const list=payload.available[b]||[],query=search[b].toLowerCase(),full=(payload.ranks[b]||[]).length>=7;const matched=list.map((course,i)=>({course,i})).filter(x=>String(x.course).toLowerCase().includes(query));return matched.length?matched.map(x=>'<button type="button" class="course" data-course-index="'+x.i+'" '+(!canEdit()||full?"disabled":"")+'><span class="plus" aria-hidden="true">+</span><span class="name">'+esc(x.course)+'</span></button>').join(""):'<div class="empty-msg">No matching courses available.</div>'}
function ranks(b){const arr=payload.ranks[b]||[],disabled=canEdit()?"":" disabled";return arr.length?arr.map((course,i)=>'<div class="rank-row"><div class="rank-name"><span class="rank-no">#'+(i+1)+'</span><span>'+esc(course)+'</span></div><button class="rank-act" data-move="'+i+'" data-direction="-1" title="Move preference up" aria-label="Move preference '+(i+1)+' up" '+(i===0?"disabled":disabled)+'>↑</button><button class="rank-act" data-move="'+i+'" data-direction="1" title="Move preference down" aria-label="Move preference '+(i+1)+' down" '+(i===arr.length-1?"disabled":disabled)+'>↓</button><button class="rank-act delete" data-remove="'+i+'" title="Remove preference" aria-label="Remove preference '+(i+1)+'"'+disabled+'>×</button></div>').join(""):'<div class="rank-empty">Select courses from the left to build your ranked preferences.</div>'}
function basket(b,label){const n=(payload.ranks[b]||[]).length;return '<section class="basket '+b+'" aria-label="'+label+'"><div class="basket-header">'+icon("basket")+label+' – Click Any Course to Add (Pick 7)</div><div class="panels"><div class="panel"><div class="panel-title"><span>Available Courses</span></div><label class="search-box">'+icon("search")+'<input type="search" id="search-'+b+'" placeholder="Search courses..." value="'+esc(search[b])+'" aria-label="Search '+label+' courses" '+(!canEdit()?"disabled":"")+'></label><div class="course-list" id="courses-'+b+'">'+courseRows(b)+'</div></div><div class="panel"><div class="panel-title"><span>Your Ranked Preferences</span><span class="selected-chip">'+n+' / 7 selected</span></div><div class="rank-tools"><span>'+(payload.locked?"Submitted & locked":"Use ↑ / ↓ to change the ranking")+'</span><button type="button" class="clear" id="clear-'+b+'" '+(!canEdit()||!n?"disabled":"")+'>Clear</button></div><div class="rank-list" id="ranks-'+b+'">'+ranks(b)+'</div></div></div></section>'}
function footer(){const complete=payload.ranks.b1.length===7&&payload.ranks.b2.length===7;const locked=payload.locked;let note=locked?"Your preferences have been submitted & locked.":!payload.emp?"Enter your Employee ID to begin.":!payload.verified?"Enter a valid Employee ID.":!effectiveOpen()?"Submissions are closed.":complete?"Both baskets are ready. Review and submit your preferences.":"Select 7 courses in each basket to enable submission.";
 return '<footer class="footer"><div class="footer-note '+(locked?"locked-note":"")+'"><span class="info-icon">'+(locked?"✓":"i")+'</span><span>'+esc(note)+'</span></div><div class="footer-actions">'+(locked?(payload.pdf_base64?'<button class="pdf-btn" id="download-pdf">↓ Download PDF Report</button>':'<span class="empty-msg">PDF receipt temporarily unavailable.</span>'):'<button class="submit-btn" id="submit" '+(!canEdit()||!complete?"disabled":"")+'>'+icon("send")+' Review &amp; Submit Preferences</button>')+'</div></footer>'}
function rememberScroll(){for(const b of ["b1","b2"]){const c=document.getElementById("courses-"+b),r=document.getElementById("ranks-"+b);if(c)scrolls[b]=c.scrollTop;if(r)scrolls["r"+b.slice(1)]=r.scrollTop}}
function render(){
 if(!payload)return;
 rememberScroll();
 if(oldEmp!==payload.emp){search={b1:"",b2:""};pendingOpen=false;scrolls={b1:0,b2:0,r1:0,r2:0};oldEmp=payload.emp}
 const header='<header class="header"><h1>TRA Lab Course Preference System</h1><div class="term">Winter 2026–2027</div></header>';
 if(!payload.verified){
  root.innerHTML=header+'<section class="login-card"><div class="login-icon">'+icon("id")+'</div><form id="verify-form"><label for="employee">Employee ID</label><input id="employee" type="text" inputmode="text" autocomplete="off" placeholder="Enter Employee ID" value="'+esc(payload.emp)+'" required><button type="submit" class="verify-btn" id="verify-id">Verify Employee ID</button></form>'+(payload.emp?'<div class="login-error" role="alert">Invalid Employee ID. Please enter a valid Employee ID.</div>':'')+'</section>';
  const form=document.getElementById("verify-form");
  form?.addEventListener("submit",event=>{event.preventDefault();const input=document.getElementById("employee");const value=input.value.trim().toUpperCase();if(!value)return;document.getElementById("verify-id").disabled=true;emit("verify",{emp:value})});
  requestAnimationFrame(setHeight);return;
 }
 root.innerHTML=header+
 '<div class="deadline" id="deadline"><div class="status-cell"><span class="status-badge" id="portal-status"></span></div><div class="timer" id="timer"></div><div class="closing" id="closing"></div><div class="deadline-note" id="deadline-note"></div></div>'+
 '<div class="identity"><div class="identity-label"><label>'+icon("id")+'Employee ID</label><span class="identity-id">'+esc(payload.emp)+'</span><button type="button" class="change-id" id="change-id" title="Return to Employee ID verification">Change ID</button></div><div class="identity-status">✓ Employee verified</div><div class="identity-person">'+icon("cap")+'<div class="person-text"><span><small>Name:</small> <b>'+esc(payload.name)+'</b></span><span><small>Designation:</small> <b>'+esc(payload.designation)+'</b></span></div></div></div>'+
 stats()+(payload.message?'<div class="notice">'+esc(payload.message)+'</div>':'')+
 (payload.portal_open||payload.locked?basket("b1","Basket 1")+basket("b2","Basket 2"):(!payload.locked&&payload.verified?'<div class="notice">The submission window is closed. Please contact the TT Coordinator if assistance is required.</div>':""))+footer();
 tick(false);bind();for(const b of ["b1","b2"]){const c=document.getElementById("courses-"+b),r=document.getElementById("ranks-"+b);if(c)c.scrollTop=scrolls[b];if(r)r.scrollTop=scrolls["r"+b.slice(1)]}
 requestAnimationFrame(setHeight);
}
function tick(notify=true){if(!payload)return;const n=remaining(),open=effectiveOpen();const bar=document.getElementById("deadline"),badge=document.getElementById("portal-status"),timer=document.getElementById("timer"),close=document.getElementById("closing"),note=document.getElementById("deadline-note");if(!bar)return;
 bar.className="deadline "+(!open||n<=3600?"red":n<=86400?"amber":"");
 badge.textContent=open?"SUBMISSIONS OPEN":"SUBMISSION CLOSED";timer.textContent=formatTimer(n);
 close.textContent=payload.deadline_label?"Closing: "+payload.deadline_label:"Closing deadline not configured";
 let warning=payload.settings_error?"Portal settings temporarily unavailable.":!payload.deadline_epoch_ms?"The Coordinator has not configured the deadline.":!open?"Existing PDF receipts remain available.":n<=3600?"Final hour — submit before the deadline.":n<=86400?"Less than 24 hours remaining.":"";
 if(payload.updated_label)warning+=(warning?" · ":"")+"Last updated: "+payload.updated_label;
 if(note.textContent!==warning){note.textContent=warning;requestAnimationFrame(setHeight)}
 if(notify&&payload.portal_open&&!open&&!seenExpiry){seenExpiry=true;root.querySelectorAll(".course,.rank-act,.clear,.submit-btn").forEach(x=>x.disabled=true);emit("deadline_transition")}
}
function bind(){
 document.getElementById("change-id")?.addEventListener("click",()=>emit("verify",{emp:""}));
 document.getElementById("pending-toggle")?.addEventListener("click",()=>{pendingOpen=!pendingOpen;render()});
 document.getElementById("refresh-status")?.addEventListener("click",()=>emit("refresh"));
 for(const b of ["b1","b2"]){const input=document.getElementById("search-"+b),list=document.getElementById("courses-"+b),rank=document.getElementById("ranks-"+b);
 function bindCourses(){list?.querySelectorAll("button[data-course-index]").forEach(el=>el.addEventListener("click",()=>{if(!canEdit())return;const course=payload.available[b][Number(el.dataset.courseIndex)];emit("add",{basket:b,course})}))}
 if(input&&list){input.addEventListener("input",()=>{search[b]=input.value;list.innerHTML=courseRows(b);list.scrollTop=0;bindCourses()});bindCourses()}
 rank?.querySelectorAll("button[data-move]").forEach(el=>el.addEventListener("click",()=>{if(canEdit())emit("move",{basket:b,index:Number(el.dataset.move),direction:Number(el.dataset.direction)})}));
 rank?.querySelectorAll("button[data-remove]").forEach(el=>el.addEventListener("click",()=>{if(canEdit())emit("remove",{basket:b,index:Number(el.dataset.remove)})}));
 document.getElementById("clear-"+b)?.addEventListener("click",()=>{if(canEdit())emit("clear",{basket:b})});
 }
 document.getElementById("submit")?.addEventListener("click",()=>{if(canEdit()&&payload.ranks.b1.length===7&&payload.ranks.b2.length===7)emit("submit")});
 document.getElementById("download-pdf")?.addEventListener("click",()=>{if(!payload.pdf_base64)return;const raw=atob(payload.pdf_base64);const bytes=Uint8Array.from(raw,c=>c.charCodeAt(0));const url=URL.createObjectURL(new Blob([bytes],{type:"application/pdf"}));const a=document.createElement("a");a.href=url;a.download=(payload.emp.replace(/[^A-Za-z0-9_-]/g,"_")||"faculty")+"_preferences.pdf";document.body.append(a);a.click();a.remove();setTimeout(()=>URL.revokeObjectURL(url),1500)});
}
window.addEventListener("message",event=>{if(event.source!==window.parent||event.data?.type!=="streamlit:render")return;payload=event.data.args?.model;if(!payload)return;serverOffset=Number(payload.server_epoch_ms)-Date.now();busy=false;root.removeAttribute("aria-busy");seenExpiry=false;render()});
new ResizeObserver(setHeight).observe(root);
setInterval(()=>tick(true),1000);
send("streamlit:componentReady",{apiVersion:1});setHeight();
</script>
</body>
</html>
'''

# -----------------------------
# EXACT-STYLE FACULTY PRESENTATION (V6)
# -----------------------------
# The component is self-contained HTML/CSS/JS, written to a temporary directory
# on the Streamlit server. No separate frontend project, npm, or user upload is
# required. Google Sheets, reports, rules, and the admin sidebar stay in Python.
@st.cache_resource
def _exact_component_directory():
    folder = Path(tempfile.mkdtemp(prefix="score_faculty_gui_v9_"))
    (folder / "index.html").write_text(EXACT_FACULTY_HTML, encoding="utf-8")
    return str(folder)

def _faculty_identity(emp_id, master):
    if not emp_id:
        return None, None
    row = master[master["EmpID"] == emp_id]
    if row.empty:
        return None, None
    name_col = next((c for c in row.columns if "name" in str(c).lower()),
                    row.columns[1] if len(row.columns) > 1 else row.columns[0])
    designation_col = next((c for c in row.columns if "desig" in str(c).lower()),
                           row.columns[2] if len(row.columns) > 2 else row.columns[0])
    return str(row.iloc[0].get(name_col, "")), str(row.iloc[0].get(designation_col, ""))

def _faculty_status_model(master, records):
    if not records:
        return None, []
    faculty = master[master["EmpID"].ne("")].drop_duplicates(subset=["EmpID"]).copy()
    valid = set(faculty["EmpID"])
    submitted = {str(r[0]).strip().upper() for r in records[1:]
                 if r and str(r[0]).strip()} & valid
    pending = faculty[~faculty["EmpID"].isin(submitted)]
    fname = next((c for c in pending.columns if "name" in str(c).lower()),
                 pending.columns[1] if len(pending.columns) > 1 else "EmpID")
    rows = [{"erp": str(row["EmpID"]), "name": str(row[fname])}
            for _, row in pending.iterrows()]
    return {"eligible": len(faculty), "submitted": len(submitted),
            "pending": len(pending)}, rows

def _receipt_base64(buffer):
    if buffer is None:
        return ""
    raw = buffer.getvalue() if hasattr(buffer, "getvalue") else bytes(buffer)
    return base64.b64encode(raw).decode("ascii")

def _exact_faculty_model(settings, master, course_lists):
    """Only the selected employee's information and receipt are exposed.

    The employee-ID verification method, duplicate submission check, preference
    rules, PDF generator and Sheets settings all remain as in the prior app.
    """
    emp = str(st.session_state.last_emp_id).strip().upper()
    name, designation = _faculty_identity(emp, master)
    verified = name is not None
    if not verified:
        return {
            "emp": emp, "name": "", "designation": "", "verified": False,
            "locked": False, "stats": None, "pending": [],
            "ranks": {"b1": [], "b2": []}, "available": {"b1": [], "b2": []},
            "pdf_base64": "", "portal_open": False,
            "server_epoch_ms": int(datetime.now(IST).timestamp() * 1000),
            "deadline_epoch_ms": None, "deadline_label": "", "updated_label": "",
            "settings_error": False, "message": "",
        }
    records = get_all_responses() if emp else []
    record = get_submitted_map().get(emp) if emp else None
    just_submitted = bool(emp and st.session_state.submitted_emp == emp)
    locked = bool(record is not None or just_submitted)
    ranks = {"b1": list(st.session_state.b1), "b2": list(st.session_state.b2)}
    receipt = ""
    if record is not None and len(record) >= 17:
        # Original CSV/Google Sheets response column order is unchanged.
        ranks = {"b1": list(record[3:10]), "b2": list(record[10:17])}
        try:
            buffer = generate_pdf(
                emp, str(record[1] or name or ""), str(record[2] or designation or ""),
                ranks["b1"], ranks["b2"], record[17] if len(record) > 17 else "Recorded",
            )
            receipt = _receipt_base64(buffer)
        except Exception:
            # Do not expose backend exception details to the faculty interface.
            receipt = ""
    if not receipt and just_submitted and st.session_state.pdf_buffer is not None:
        receipt = _receipt_base64(st.session_state.pdf_buffer)
    stats, pending_rows = _faculty_status_model(master, records) if verified else (None, [])
    available = {
        b: [str(c) for c in course_lists[b] if c not in ranks["b1"] and c not in ranks["b2"]]
        for b in ("b1", "b2")
    }
    now = datetime.now(IST)
    deadline = settings["deadline"]
    updated_at = settings["updated_at"]
    return {
        "emp": emp, "name": name or "", "designation": designation or "",
        "verified": verified, "locked": locked, "stats": stats,
        "pending": pending_rows, "ranks": ranks, "available": available,
        "pdf_base64": receipt,
        "portal_open": is_portal_open(settings, now),
        "server_epoch_ms": int(now.timestamp() * 1000),
        "deadline_epoch_ms": int(deadline.timestamp() * 1000) if deadline else None,
        "deadline_label": format_deadline(deadline) if deadline else "",
        "updated_label": updated_at.strftime("%d %b %Y, %I:%M:%S %p IST") if updated_at else "",
        "settings_error": bool(settings["error"]),
        "message": st.session_state.pop("exact_gui_notice", ""),
    }

def _process_exact_event(event, model, course_lists):
    """Validate component events in Python before calling original handlers."""
    if not isinstance(event, dict):
        return
    nonce = event.get("nonce")
    if not isinstance(nonce, str) or not nonce or nonce == st.session_state.get("exact_last_nonce"):
        return
    st.session_state["exact_last_nonce"] = nonce
    action = event.get("action")
    if action == "verify":
        new_emp = str(event.get("emp", "")).strip().upper()
        if new_emp != st.session_state.last_emp_id:
            st.session_state.b1, st.session_state.b2, st.session_state.pdf_buffer = [], [], None
            st.session_state.last_emp_id = new_emp
        st.rerun()
        return
    if action == "refresh":
        get_all_responses.clear()
        load_employees.clear()
        get_portal_settings.clear()
        st.rerun()
        return
    if action == "deadline_transition":
        st.rerun()
        return

    # The presentation layer may disable controls, but the Python checks are
    # authoritative. The existing final submit_with_retry() still performs its
    # own uncached deadline and duplicate checks immediately before appending.
    if not model["verified"] or model["locked"] or not is_portal_open(get_portal_settings()):
        st.session_state["exact_gui_notice"] = "This Employee ID cannot edit preferences or the submission portal is closed."
        st.rerun()
        return
    if action == "submit":
        if len(st.session_state.b1) == 7 and len(st.session_state.b2) == 7:
            confirm_submission_dialog(model["emp"], model["name"], model["designation"])
        else:
            st.session_state["exact_gui_notice"] = "Select exactly 7 courses in each basket."
            st.rerun()
        return
    basket = event.get("basket")
    if basket not in ("b1", "b2"):
        st.rerun()
        return
    if action == "add":
        course = event.get("course")
        if isinstance(course, str) and course in course_lists[basket] and course not in st.session_state.b1 and course not in st.session_state.b2:
            add_course(basket, course)
    elif action == "clear":
        clear_basket(basket)
    elif action in ("move", "remove"):
        index = event.get("index")
        if type(index) is int and 0 <= index < len(st.session_state[basket]):
            if action == "remove":
                remove_course(basket, index)
            elif event.get("direction") in (-1, 1):
                move_item(basket, index, event["direction"])
    st.rerun()

def _monitor_exact_deadline(initial_settings, initial_open):
    """Retain auto-reopen/close across sessions without repainting each second.

    The component draws the countdown locally; only a shared Settings change
    or an effective open/close transition causes a whole-app rerun.
    """
    latest = get_portal_settings()
    if latest != initial_settings or is_portal_open(latest) != initial_open:
        st.rerun(scope="app")

if _USE_NATIVE:
    # -----------------------------
    # MAIN PORTAL UI
    # -----------------------------
    portal_settings = get_portal_settings()
    portal_is_open = is_portal_open(portal_settings)
    with st.container(border=True):
        emp_id = st.text_input("Enter Employee ID", placeholder="Type your Employee ID...").strip().upper()
        if st.session_state.last_emp_id != emp_id:
            st.session_state.b1, st.session_state.b2, st.session_state.pdf_buffer = [], [], None
            st.session_state.last_emp_id = emp_id
        name, designation = _faculty_identity(emp_id, employees)
        if name is None:
            if emp_id:
                st.error("Invalid Employee ID. Please enter a valid Employee ID.")
            st.stop()
        st.markdown(
            f"<div class='employee-verified'>"
            f"<span class='verified-status'>✓ Employee verified</span>"
            f"<span class='employee-name'>Name: {escape(str(name))}</span>"
            f"<span>Designation: {escape(str(designation))}</span></div>",
            unsafe_allow_html=True,
        )
    if portal_settings["error"]:
        st.error("SUBMISSIONS CLOSED — Portal settings are temporarily unavailable. Please try again later.")
    elif portal_settings["deadline"] is None:
        st.info("SUBMISSIONS CLOSED — The Coordinator has not yet configured the submission deadline. Existing receipts remain accessible.")
    render_deadline_countdown(portal_settings, portal_is_open)

    # Eligible faculty can see submission counts and the pending list, but not
    # anyone else's course rankings. This is intentionally before both st.stop()
    # branches so the list remains accessible even after submission or closure.
    if emp_id and name is not None:
        with st.container(border=True):
            records = get_all_responses()
            if not records:
                st.info("Submission status is temporarily unavailable. Please refresh.")
                with st.expander("Refresh Submission Status", expanded=False):
                    if st.button("Refresh Submission Status", key="faculty_refresh_status"):
                        get_all_responses.clear()
                        load_employees.clear()
                        st.rerun()
            else:
                faculty = employees[employees["EmpID"].ne("")].drop_duplicates(subset=["EmpID"]).copy()
                valid_ids = set(faculty["EmpID"])
                submitted_ids = {str(r[0]).strip().upper() for r in records[1:]
                                 if r and str(r[0]).strip()} & valid_ids
                pending = faculty[~faculty["EmpID"].isin(submitted_ids)]
                st.markdown(
                    "<div class='faculty-stat-row'>"
                    f"<div class='faculty-stat eligible'><span class='faculty-stat-label'>Eligible</span>"
                    f"<span class='faculty-stat-number'>{len(faculty)}</span></div>"
                    f"<div class='faculty-stat submitted'><span class='faculty-stat-label'>Submitted</span>"
                    f"<span class='faculty-stat-number'>{len(submitted_ids)}</span></div>"
                    f"<div class='faculty-stat pending'><span class='faculty-stat-label'>Pending</span>"
                    f"<span class='faculty-stat-number'>{len(pending)}</span></div></div>",
                    unsafe_allow_html=True,
                )
                if len(faculty):
                    st.progress(len(submitted_ids) / len(faculty))
                with st.expander(f"View Pending Faculty ({len(pending)})", expanded=False):
                    if pending.empty:
                        st.success("All eligible faculty have submitted!")
                    else:
                        faculty_name_col = next(
                            (col for col in pending.columns if "name" in str(col).lower()),
                            pending.columns[1] if len(pending.columns) > 1 else "EmpID",
                        )
                        pending_view = pd.DataFrame({
                            "ERP ID": pending["EmpID"],
                            "Faculty Name": pending[faculty_name_col],
                            "Status": "Pending",
                        })
                        st.dataframe(pending_view, hide_index=True, use_container_width=True)
                    st.caption("Only submission status is shared, not course preferences.")
                    if st.button("Refresh Submission Status", key="faculty_refresh_status"):
                        get_all_responses.clear()
                        load_employees.clear()
                        st.rerun()

    is_just_submitted = bool(emp_id and st.session_state.submitted_emp == emp_id)

    if emp_id and (not is_just_submitted or not portal_is_open):
        submitted_map = get_submitted_map()
        if emp_id in submitted_map:
            existing_row = submitted_map[emp_id]
            st.info("🔒 Preferences have already been submitted and locked for this Employee ID.")
            if len(existing_row) >= 17:
                saved_name = existing_row[1] or (name or "")
                saved_desig = existing_row[2] or (designation or "")
                saved_b1, saved_b2 = existing_row[3:10], existing_row[10:17]
                saved_ts = existing_row[17] if len(existing_row) > 17 else "Recorded"
                c_b1_view, c_b2_view = st.columns(2)
                with c_b1_view:
                    st.markdown("**📘 Your Submitted Basket 1 Ranking**")
                    for idx, c in enumerate(saved_b1, 1):
                        st.markdown(f"<div class='course-pill'><span class='rank-number'>#{idx}</span> <span class='course-title-text'>{escape(str(c))}</span></div>", unsafe_allow_html=True)
                with c_b2_view:
                    st.markdown("**📗 Your Submitted Basket 2 Ranking**")
                    for idx, c in enumerate(saved_b2, 1):
                        st.markdown(f"<div class='course-pill-b2'><span class='rank-number'>#{idx}</span> <span class='course-title-text'>{escape(str(c))}</span></div>", unsafe_allow_html=True)
                st.markdown("<br>", unsafe_allow_html=True)
                st.download_button(
                    "📄 Re-Download Submitted PDF Receipt",
                    data=generate_pdf(emp_id, saved_name, saved_desig, saved_b1, saved_b2, saved_ts),
                    file_name=f"{emp_id}_preferences.pdf",
                    mime="application/pdf",
                )
            st.stop()

    if not portal_is_open:
        if is_just_submitted and st.session_state.pdf_buffer:
            st.success("🎉 Your preferences have already been submitted & locked.")
            st.download_button(
                "📄 Download PDF Report",
                data=st.session_state.pdf_buffer,
                file_name=f"{emp_id}_preferences.pdf",
                mime="application/pdf",
            )
            st.stop()
        if emp_id and name is not None:
            st.error(
                "🙏 **Submission Window Closed:** We could not find a recorded preference for your Employee ID, and online submissions are now closed. "
                "Please contact the **TT Coordinator**, who will be happy to assist you."
            )
        st.stop()

    st.markdown("<br>", unsafe_allow_html=True)

    form_disabled = (name is None) or is_just_submitted
    available_b1 = [c for c in b1_courses if c not in st.session_state.b1 and c not in st.session_state.b2]
    available_b2 = [c for c in b2_courses if c not in st.session_state.b2 and c not in st.session_state.b1]

    # Each basket now has its own available-course and ranking panels.
    # All widget keys, actual course values, callbacks, and limits are unchanged.
    for b_key, b_title, css_cls, pill_cls, avail_list in [
        ("b1", "Basket 1 — Click any course to add (Pick 7)", "basket1", "course-pill", available_b1),
        ("b2", "Basket 2 — Click any course to add (Pick 7)", "basket2", "course-pill-b2", available_b2),
    ]:
        with st.container(border=True):
            st.markdown(f"<div class='{css_cls}'>{b_title}</div>", unsafe_allow_html=True)
            left_col, right_col = st.columns([1, 1], gap="medium")
            with left_col:
                st.markdown("<div class='basket-panel-heading'>Available Courses</div>", unsafe_allow_html=True)
                q = st.text_input(
                    f"Search {b_key}",
                    placeholder=f"Search Basket {b_key[-1]} courses...",
                    label_visibility="collapsed",
                    disabled=form_disabled,
                )
                filtered = [c for c in avail_list if q.lower() in c.lower()]
                is_full = len(st.session_state[b_key]) >= 7
                legacy_course_list = False
                try:
                    course_list = st.container(height=276, border=False, key=f"course_list_{b_key}")
                except TypeError:
                    course_list = st.container(height=276, border=False)
                    legacy_course_list = True
                with course_list:
                    if legacy_course_list:
                        st.markdown('<span class="course-list-alignment-anchor"></span>', unsafe_allow_html=True)
                    if not filtered:
                        st.caption("No matching courses available.")
                    else:
                        for idx, course in enumerate(filtered):
                            st.button(
                                f"➕  {course}",
                                key=f"add_{b_key}_{idx}_{course}",
                                disabled=(form_disabled or is_full),
                                on_click=add_course,
                                args=(b_key, course),
                                use_container_width=True,
                            )
                st.progress(
                    len(st.session_state[b_key]) / 7,
                    text=f"Basket {b_key[-1]}: {len(st.session_state[b_key])} / 7 selected",
                )

            with right_col:
                h_title, h_clear = st.columns([4, 1], gap="small")
                with h_title:
                    st.markdown(
                        f"<div class='rank-panel-heading'>"
                        f"<span class='basket-panel-heading'>Your Ranked Preferences</span>"
                        f"<span class='selected-count {b_key}'>{len(st.session_state[b_key])} / 7 selected</span></div>",
                        unsafe_allow_html=True,
                    )
                with h_clear:
                    st.button(
                        "Clear",
                        key=f"clear_{b_key}_btn",
                        disabled=(not st.session_state[b_key] or form_disabled),
                        on_click=clear_basket,
                        args=(b_key,),
                        use_container_width=True,
                    )
                if st.session_state[b_key]:
                    for idx, course in enumerate(st.session_state[b_key]):
                        c_text, c_up, c_down, c_del = st.columns([6.5, 1, 1, 1], gap="small")
                        with c_text:
                            st.markdown(
                                f"<div class='{pill_cls}'><span class='rank-number'>#{idx+1}</span>"
                                f"<span class='course-title-text'>{escape(str(course))}</span></div>",
                                unsafe_allow_html=True,
                            )
                        with c_up:
                            st.button("↑", key=f"{b_key}_up_{idx}", help="Move preference up",
                                      disabled=(idx == 0 or form_disabled), on_click=move_item,
                                      args=(b_key, idx, -1), use_container_width=True)
                        with c_down:
                            st.button("↓", key=f"{b_key}_dn_{idx}", help="Move preference down",
                                      disabled=(idx == len(st.session_state[b_key]) - 1 or form_disabled),
                                      on_click=move_item, args=(b_key, idx, 1), use_container_width=True)
                        with c_del:
                            st.button("×", key=f"{b_key}_del_{idx}", help="Remove preference",
                                      disabled=form_disabled, on_click=remove_course,
                                      args=(b_key, idx), use_container_width=True)
                else:
                    st.info(f"Choose courses from the left to build Basket {b_key[-1]}'s ranking.")

    st.markdown("<br>", unsafe_allow_html=True)

    with st.container(border=True):
        col_status, col_submit, col_download = st.columns([1.5, 1.25, 0.9], gap="medium")
        with col_submit:
            baskets_complete = len(st.session_state.b1) == 7 and len(st.session_state.b2) == 7
            submit_clicked = st.button(
                "Review & Submit Preferences", type="primary",
                disabled=(form_disabled or not baskets_complete), use_container_width=True,
            )
        if not form_disabled and not baskets_complete:
            with col_status:
                st.info("Select 7 courses in each basket to enable submission.")
        if submit_clicked:
            if len(st.session_state.b1) != 7 or len(st.session_state.b2) != 7:
                with col_status:
                    st.error("⚠️ Select exactly 7 courses in both baskets.")
            else:
                confirm_submission_dialog(emp_id, name, designation)
        if is_just_submitted and st.session_state.pdf_buffer:
            with col_status:
                st.success("🎉 Submitted & Locked!")
            with col_download:
                st.download_button(
                    "📄 Download PDF Report",
                    data=st.session_state.pdf_buffer,
                    file_name=f"{emp_id}_preferences.pdf",
                    mime="application/pdf",
                )
else:
    portal_settings = get_portal_settings()
    portal_is_open = is_portal_open(portal_settings)
    course_lists = {"b1": list(b1_courses), "b2": list(b2_courses)}
    gui_model = _exact_faculty_model(portal_settings, employees, course_lists)
    try:
        _exact_component = declare_component("score_faculty_gui_v9", path=_exact_component_directory())
        event = _exact_component(model=gui_model, key="score_exact_faculty_ui_v9", default=None)
    except Exception as exc:
        st.error("The custom interface could not be loaded. Add ?native=1 to the application URL to use the standard interface.")
        st.stop()
    _process_exact_event(event, gui_model, course_lists)
    if gui_model["verified"] and hasattr(st, "fragment"):
        st.fragment(run_every=15)(_monitor_exact_deadline)(portal_settings, portal_is_open)
