import io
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
st.set_page_config(page_title="Faculty Preference System", layout="wide")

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
</style>
""",
    unsafe_allow_html=True,
)

st.markdown(
    "<div class='portal-title'>TRA Lab Course Preference System</div>"
    "<div class='portal-term'>Winter 2026–2027</div>",
    unsafe_allow_html=True,
)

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
    st.markdown("### 🔐 Coordinator Portal")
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

# -----------------------------
# MAIN PORTAL UI
# -----------------------------
portal_settings = get_portal_settings()
portal_is_open = is_portal_open(portal_settings)
if portal_settings["error"]:
    st.error("SUBMISSIONS CLOSED — Portal settings are temporarily unavailable. Please try again later.")
elif portal_settings["deadline"] is None:
    st.info("SUBMISSIONS CLOSED — The Coordinator has not yet configured the submission deadline. Existing receipts remain accessible.")
render_deadline_countdown(portal_settings, portal_is_open)

with st.container(border=True):
    col_emp, col_details = st.columns([1, 2], gap="large")
    with col_emp:
        emp_id = st.text_input("Enter Employee ID", placeholder="Type your Employee ID...").strip().upper()
    if st.session_state.last_emp_id != emp_id:
        st.session_state.b1, st.session_state.b2, st.session_state.pdf_buffer = [], [], None
        st.session_state.last_emp_id = emp_id

    with col_details:
        name, designation = None, None
        if emp_id:
            row = employees[employees["EmpID"] == emp_id]
            if not row.empty:
                name_col = next((c for c in row.columns if "name" in str(c).lower()), row.columns[1])
                desig_col = next((c for c in row.columns if "desig" in str(c).lower()), row.columns[2])
                name, designation = row.iloc[0].get(name_col, ""), row.iloc[0].get(desig_col, "")
                st.markdown(
                    f"<div class='employee-verified'>"
                    f"<span class='verified-status'>✓ Employee verified</span>"
                    f"<span class='employee-name'>{escape(str(name))}</span>"
                    f"<span>{escape(str(designation))}</span></div>",
                    unsafe_allow_html=True,
                )
            else:
                st.warning("⚠️ Invalid Employee ID")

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
