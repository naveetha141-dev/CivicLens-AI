import streamlit as st
import sqlite3
import os
import re
from datetime import datetime
from difflib import SequenceMatcher
from pathlib import Path

APP_DIR = Path(__file__).parent
DB_PATH = APP_DIR / "civiclens.db"
UPLOAD_DIR = APP_DIR / "uploads"
UPLOAD_DIR.mkdir(exist_ok=True)

st.set_page_config(page_title="CivicLens AI", page_icon="🏙️", layout="wide")

def connect():
    conn = sqlite3.connect(DB_PATH, check_same_thread=False)
    conn.row_factory = sqlite3.Row
    return conn

def init_db():
    with connect() as conn:
        conn.execute("""
        CREATE TABLE IF NOT EXISTS reports (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT,
            location TEXT NOT NULL,
            description TEXT NOT NULL,
            category TEXT NOT NULL,
            priority TEXT NOT NULL,
            status TEXT NOT NULL DEFAULT 'New',
            image_path TEXT,
            duplicate_of INTEGER,
            created_at TEXT NOT NULL
        )
        """)

def suggest_category(text):
    t = text.lower()
    rules = {
        "Road damage": ["pothole", "road", "crack", "damaged road", "pavement"],
        "Waste / Garbage": ["garbage", "waste", "trash", "dump", "rubbish"],
        "Streetlight": ["streetlight", "street light", "lamp", "dark road", "light not working"],
        "Water / Drainage": ["water", "drain", "sewage", "flood", "leak", "blocked"],
        "Other": []
    }
    for category, words in rules.items():
        if any(word in t for word in words):
            return category
    return "Other"

def suggest_priority(text, category):
    t = text.lower()
    urgent_words = ["accident", "danger", "injury", "open manhole", "electrical wire", "flood", "emergency"]
    if any(word in t for word in urgent_words):
        return "High"
    if category in ["Road damage", "Water / Drainage", "Streetlight"]:
        return "Medium"
    return "Low"

def similarity(a, b):
    clean = lambda s: re.sub(r"[^a-z0-9 ]", " ", s.lower()).strip()
    return SequenceMatcher(None, clean(a), clean(b)).ratio()

def find_duplicate(location, description):
    with connect() as conn:
        rows = conn.execute("SELECT id, location, description FROM reports").fetchall()
    for row in rows:
        same_place = similarity(location, row["location"]) >= 0.75
        similar_text = similarity(description, row["description"]) >= 0.68
        if same_place and similar_text:
            return row["id"]
    return None

init_db()
st.title("🏙️ CivicLens AI")
st.caption("Community issue reporting and review dashboard | BuildSetu 2026 MVP")
st.info("Prototype note: category and priority suggestions use transparent keyword rules; duplicate detection uses text similarity. These are baseline demonstrations, not trained AI models. A moderator makes the final decision.")

tab_report, tab_dashboard, tab_about = st.tabs(["📝 Submit a report", "📊 Moderator dashboard", "ℹ️ About"])

with tab_report:
    st.subheader("Report a community issue")
    with st.form("report_form", clear_on_submit=True):
        name = st.text_input("Your name (optional)")
        location = st.text_input("Location / landmark *", placeholder="Example: Near bus stop, Anna Nagar")
        description = st.text_area("Describe the issue *", placeholder="Explain what happened and why it needs attention.")
        photo = st.file_uploader("Upload a photo (optional)", type=["png", "jpg", "jpeg"])
        submitted = st.form_submit_button("Submit report", type="primary")
    if submitted:
        if not location.strip() or not description.strip():
            st.error("Please enter both location and description.")
        else:
            category = suggest_category(description)
            priority = suggest_priority(description, category)
            duplicate_id = find_duplicate(location, description)
            image_path = None
            if photo:
                safe_name = re.sub(r"[^a-zA-Z0-9_.-]", "_", photo.name)
                image_path = str(UPLOAD_DIR / f"{datetime.now().strftime('%Y%m%d%H%M%S%f')}_{safe_name}")
                with open(image_path, "wb") as f:
                    f.write(photo.getbuffer())
            with connect() as conn:
                conn.execute("""
                    INSERT INTO reports
                    (name, location, description, category, priority, status, image_path, duplicate_of, created_at)
                    VALUES (?, ?, ?, ?, ?, 'New', ?, ?, ?)
                """, (name.strip(), location.strip(), description.strip(), category, priority,
                      image_path, duplicate_id, datetime.now().strftime("%Y-%m-%d %H:%M")))
                report_id = conn.execute("SELECT last_insert_rowid()").fetchone()[0]
            st.success(f"Report #{report_id} submitted.")
            st.write(f"**Suggested category:** {category}")
            st.write(f"**Suggested priority:** {priority}")
            if duplicate_id:
                st.warning(f"Possible duplicate of report #{duplicate_id}. A moderator must confirm this.")
            else:
                st.caption("No likely duplicate was found in the current demo records.")

with tab_dashboard:
    st.subheader("Reports overview")
    with connect() as conn:
        rows = conn.execute("SELECT * FROM reports ORDER BY id DESC").fetchall()
    reports = [dict(r) for r in rows]
    if not reports:
        st.warning("No reports yet. Add a sample report using the first tab.")
    else:
        c1, c2, c3, c4 = st.columns(4)
        c1.metric("Total reports", len(reports))
        c2.metric("New", sum(r["status"] == "New" for r in reports))
        c3.metric("Verified", sum(r["status"] == "Verified" for r in reports))
        c4.metric("Resolved", sum(r["status"] == "Resolved" for r in reports))
        st.divider()
        for r in reports:
            with st.container(border=True):
                left, right = st.columns([3, 1])
                with left:
                    st.markdown(f"**Report #{r['id']} — {r['category']}**")
                    st.write(r["description"])
                    st.caption(f"Location: {r['location']} | Submitted: {r['created_at']}")
                    if r["duplicate_of"]:
                        st.warning(f"Possible duplicate of report #{r['duplicate_of']}")
                    if r["image_path"] and os.path.exists(r["image_path"]):
                        st.image(r["image_path"], width=220)
                with right:
                    st.write(f"**Priority:** {r['priority']}")
                    st.write(f"**Status:** {r['status']}")
                    new_status = st.selectbox(
                        "Update status",
                        ["New", "Verified", "Assigned", "Resolved"],
                        index=["New", "Verified", "Assigned", "Resolved"].index(r["status"]),
                        key=f"status_{r['id']}"
                    )
                    if st.button("Save status", key=f"save_{r['id']}"):
                        with connect() as conn:
                            conn.execute("UPDATE reports SET status=? WHERE id=?", (new_status, r["id"]))
                        st.success("Status updated. Refresh the page to see the latest list.")
        st.download_button(
            "Download reports as CSV",
            data=("id,name,location,description,category,priority,status,created_at\n" +
                  "\n".join(",".join('"' + str(r[k] or "").replace('"','""') + '"' for k in
                                    ["id","name","location","description","category","priority","status","created_at"])
                            for r in reports)).encode("utf-8"),
            file_name="civiclens_reports.csv",
            mime="text/csv"
        )

with tab_about:
    st.subheader("What this MVP demonstrates")
    st.markdown("""
    - Resident report form with optional photo upload.
    - Rule-based category and priority suggestions.
    - Possible duplicate flag using description and location similarity.
    - Moderator review and status updates: New, Verified, Assigned and Resolved.
    - SQLite storage and CSV export.

    **Planned next integrations:** speech-to-text for voice reports, a trained image classifier, stronger semantic duplicate matching, multilingual support, authentication and a hosted database.

    **Human review:** AI/rule suggestions are not final decisions. A moderator verifies reports and controls status changes.
    """)
    st.caption("Demo only. Do not upload sensitive personal information or exact private addresses.")
