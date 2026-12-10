import os
import sqlite3
from datetime import datetime
from pathlib import Path

import streamlit as st
from pypdf import PdfReader

DB_PATH = Path(os.getenv("EDUFLOW_DB_PATH", "eduflow.db"))
st.set_page_config(page_title="EduFlow AI", page_icon="🎓", layout="wide")

# -------------------- DATABASE --------------------
def get_db():
    conn = sqlite3.connect(DB_PATH, check_same_thread=False)
    conn.row_factory = sqlite3.Row
    return conn

def init_db():
    with get_db() as conn:
        conn.executescript("""
        CREATE TABLE IF NOT EXISTS government_messages (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            title TEXT NOT NULL,
            body TEXT NOT NULL,
            attachment_name TEXT,
            created_at TEXT NOT NULL,
            status TEXT DEFAULT 'New'
        );
        CREATE TABLE IF NOT EXISTS principal_instructions (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            government_message_id INTEGER,
            title TEXT NOT NULL,
            body TEXT NOT NULL,
            assigned_to TEXT NOT NULL,
            created_at TEXT NOT NULL
        );
        CREATE TABLE IF NOT EXISTS curricula (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            teacher TEXT NOT NULL,
            subject TEXT NOT NULL,
            grade TEXT NOT NULL,
            title TEXT NOT NULL,
            content TEXT NOT NULL,
            published INTEGER DEFAULT 0,
            created_at TEXT NOT NULL
        );
        CREATE TABLE IF NOT EXISTS doubts (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            student TEXT NOT NULL,
            teacher TEXT NOT NULL,
            subject TEXT NOT NULL,
            question TEXT NOT NULL,
            ai_answer TEXT,
            teacher_answer TEXT,
            status TEXT DEFAULT 'Open',
            created_at TEXT NOT NULL
        );
        """)
init_db()

def now():
    return datetime.now().strftime("%Y-%m-%d %H:%M")

def query(sql, params=()):
    with get_db() as conn:
        return conn.execute(sql, params).fetchall()

def run(sql, params=()):
    with get_db() as conn:
        conn.execute(sql, params)
        conn.commit()

# -------------------- AI PROVIDER --------------------
def ai_generate(prompt, task="general"):
    """
    Real LLM: Gemini if GEMINI_API_KEY is configured.
    No-key mode: transparent deterministic demo responses so the app remains runnable.
    """
    api_key = st.secrets.get("GEMINI_API_KEY", os.getenv("GEMINI_API_KEY", ""))
    if api_key:
        try:
            from google import genai
            client = genai.Client(api_key=api_key)
            response = client.models.generate_content(
                model=os.getenv("GEMINI_MODEL", "gemini-3.5-flash-lite"),
                contents=prompt
            )
            if response.text:
                return response.text.strip(), "Gemini LLM"
        except Exception as exc:
            st.warning(f"LLM request failed; switching to demo mode. Error: {exc}")

    if task == "government":
        return (
            "AI-ASSISTED GOVERNMENT CIRCULAR SUMMARY (DEMO MODE)\\n\\n"
            "Please review the source circular and confirm the following before issuing school instructions:\\n"
            "1. Identify the mandatory policy requirements.\\n"
            "2. Identify the grades, subjects and stakeholders affected.\\n"
            "3. Note effective dates, deadlines and reporting requirements.\\n"
            "4. Separate mandatory actions from recommendations.\\n"
            "5. Principal must verify the original circular before implementation.\\n\\n"
            "Extracted source excerpt:\\n" + prompt[:1000],
            "Demo fallback — no API key configured"
        )
    if task == "curriculum":
        return (
            "CURRICULUM DRAFT (DEMO MODE)\\n\\n"
            "Learning objectives:\\n"
            "• Explain the main concepts in the selected topic.\\n"
            "• Apply the concepts using age-appropriate examples.\\n"
            "• Demonstrate understanding through a short activity.\\n\\n"
            "Suggested 45-minute lesson:\\n"
            "1. Warm-up and prior knowledge (5 min)\\n"
            "2. Explain key concepts (15 min)\\n"
            "3. Guided activity and examples (15 min)\\n"
            "4. Recap and assessment (10 min)\\n\\n"
            "Assessment: 3 short questions and 1 practical/application task.\\n"
            "Teacher review is required before publishing.",
            "Demo fallback — no API key configured"
        )
    return (
        "DEMO STUDY ASSISTANT RESPONSE\\n\\n"
        "I received your question. Try breaking the topic into smaller parts, "
        "review the relevant lesson, and ask your teacher to verify the explanation. "
        "This response is a placeholder because no LLM API key is configured.\\n\\n"
        "Question: " + prompt[:500],
        "Demo fallback — no API key configured"
    )

def read_pdf(uploaded):
    reader = PdfReader(uploaded)
    return "\n".join(p.extract_text() or "" for p in reader.pages).strip()

# -------------------- SIDEBAR / DEMO ACCESS --------------------
st.title("🎓 EduFlow AI")
st.caption("Government → Principal → Teacher → Student | AI-assisted school workflow")

with st.sidebar:
    st.header("Demo role")
    role = st.selectbox("Sign in as", ["Government", "Principal", "Teacher", "Student"])
    if role == "Teacher":
        user = st.selectbox("Teacher", ["Anita Sharma", "Rahul Verma"])
    elif role == "Student":
        user = st.selectbox("Student", ["Aarav", "Diya"])
    else:
        user = role
    st.divider()
    has_key = bool(st.secrets.get("GEMINI_API_KEY", os.getenv("GEMINI_API_KEY", "")))
    st.caption("AI engine: " + ("Gemini" if has_key else "Demo fallback"))
    st.caption("Demo access only — add real authentication before production.")

# -------------------- GOVERNMENT: ONLY PRINCIPAL --------------------
if role == "Government":
    st.header("Government communication portal")
    st.info("Government can communicate with the Principal only. This portal has no teacher or student access.")
    st.write("Send official circulars, policy updates or implementation instructions to the Principal.")
    pdf = st.file_uploader("Attach government circular (PDF, optional)", type=["pdf"])
    extracted = ""
    attachment = ""
    if pdf:
        attachment = pdf.name
        try:
            extracted = read_pdf(pdf)
            if not extracted:
                st.warning("No selectable text found in this PDF. Scanned PDF OCR is not included in this MVP.")
        except Exception as e:
            st.error(f"Unable to read PDF: {e}")
    body = st.text_area("Government instruction / circular text", value=extracted, height=180,
                        placeholder="Enter the official instruction to be communicated to the Principal...")
    if st.button("Send to Principal", type="primary", disabled=not body.strip()):
        run("INSERT INTO government_messages(title,body,attachment_name,created_at) VALUES(?,?,?,?)",
            ("Government instruction", body.strip(), attachment, now()))
        st.success("Instruction sent to the Principal. No other role is notified directly.")

    st.subheader("Previously sent communications")
    messages = query("SELECT * FROM government_messages ORDER BY id DESC")
    if messages:
        for m in messages:
            with st.expander(f"#{m['id']} · {m['title']} · {m['created_at']}"):
                st.write(m["body"])
                if m["attachment_name"]:
                    st.caption("Attachment: " + m["attachment_name"])
    else:
        st.caption("No government communications sent yet.")

# -------------------- PRINCIPAL: RECEIVES GOVERNMENT ONLY --------------------
elif role == "Principal":
    st.header("Principal dashboard")
    st.info("Your government inbox is the only point of contact with the Government. You decide how instructions are implemented within the school.")
    st.subheader("Government inbox")
    messages = query("SELECT * FROM government_messages ORDER BY id DESC")
    if messages:
        for m in messages:
            with st.expander(f"Government message #{m['id']} · {m['created_at']}", expanded=True):
                st.write(m["body"])
                if m["attachment_name"]:
                    st.caption("Attachment: " + m["attachment_name"])
                if st.button("Generate AI interpretation", key=f"gov_ai_{m['id']}"):
                    summary, engine = ai_generate(
                        "Analyze this official education circular. Summarize obligations, affected stakeholders, deadlines, and actions for a school principal. Do not invent missing facts.\\n\\n" + m["body"],
                        "government"
                    )
                    st.session_state[f"gov_summary_{m['id']}"] = summary
                    st.session_state[f"gov_engine_{m['id']}"] = engine
                if f"gov_summary_{m['id']}" in st.session_state:
                    st.caption(st.session_state.get(f"gov_engine_{m['id']}", ""))
                    st.text_area("Review AI interpretation", key=f"gov_summary_{m['id']}", height=150)
                    with st.form(f"principal_instruction_{m['id']}"):
                        title = st.text_input("School instruction title", f"Implementation of government instruction #{m['id']}")
                        assigned = st.selectbox("Forward to", ["All teachers", "Anita Sharma", "Rahul Verma"], key=f"assignee_{m['id']}")
                        details = st.text_area("Instruction for teacher(s)", value=st.session_state[f"gov_summary_{m['id']}"], key=f"details_{m['id']}", height=130)
                        submit = st.form_submit_button("Approve and forward to teacher(s)")
                        if submit:
                            run("INSERT INTO principal_instructions(government_message_id,title,body,assigned_to,created_at) VALUES(?,?,?,?,?)",
                                (m["id"], title, details, assigned, now()))
                            st.success("Principal-approved instruction forwarded to the selected teacher(s).")
    else:
        st.warning("Your inbox is empty. Send a message from the Government role to see the workflow.")

    st.subheader("Instructions already forwarded")
    forwarded = query("SELECT * FROM principal_instructions ORDER BY id DESC")
    if forwarded:
        for item in forwarded:
            with st.expander(f"{item['title']} → {item['assigned_to']}"):
                st.write(item["body"])
                st.caption(item["created_at"])
    else:
        st.caption("No school instructions forwarded yet.")

# -------------------- TEACHER: PRINCIPAL ONLY + STUDENTS --------------------
elif role == "Teacher":
    st.header(f"Teacher workspace — {user}")
    st.subheader("Instructions from Principal")
    instructions = query("SELECT * FROM principal_instructions WHERE assigned_to IN (?, 'All teachers') ORDER BY id DESC", (user,))
    if instructions:
        for item in instructions:
            with st.expander(item["title"], expanded=True):
                st.write(item["body"])
                st.caption("Received: " + item["created_at"])
    else:
        st.info("No instructions received. The Principal must approve and forward instructions first.")

    st.subheader("AI curriculum builder")
    with st.form("make_curriculum"):
        subject = st.selectbox("Subject", ["Science", "Mathematics", "English", "Social Science", "Computer Science"])
        grade = st.selectbox("Class", ["Class 6", "Class 7", "Class 8", "Class 9", "Class 10"])
        topic = st.text_input("Chapter / topic", "Introduction to ecosystems")
        constraints = st.text_area("Learning outcomes / principal instructions (optional)")
        generate = st.form_submit_button("Generate curriculum draft")
    if generate:
        prompt = f"Create a structured, age-appropriate lesson plan for {grade}, {subject}, topic {topic}. Learning outcomes and constraints: {constraints}. Include objectives, lesson sequence, activity, and assessment. Do not claim official curriculum compliance unless the provided instructions support it."
        draft, engine = ai_generate(prompt, "curriculum")
        st.session_state["curriculum_draft"] = draft
        st.session_state["curriculum_info"] = (subject, grade, topic, engine)
    if "curriculum_draft" in st.session_state:
        subject, grade, topic, engine = st.session_state["curriculum_info"]
        st.caption(engine + " · Teacher review required")
        edited = st.text_area("Review and edit curriculum", value=st.session_state["curriculum_draft"], height=230, key="curriculum_edited")
        if st.button("Publish curriculum to students", type="primary"):
            run("INSERT INTO curricula(teacher,subject,grade,title,content,published,created_at) VALUES(?,?,?,?,?,1,?)",
                (user, subject, grade, topic, edited, now()))
            del st.session_state["curriculum_draft"]
            st.success("Curriculum published for students.")

    st.subheader("Student doubts assigned to you")
    doubts = query("SELECT * FROM doubts WHERE teacher=? ORDER BY id DESC", (user,))
    if not doubts:
        st.caption("No student doubts assigned.")
    for d in doubts:
        with st.expander(f"{d['student']} · {d['subject']} · {d['status']}"):
            st.write("**Student question:** " + d["question"])
            if d["ai_answer"]:
                st.write("**AI suggested response:** " + d["ai_answer"])
            answer = st.text_area("Teacher response", value=d["teacher_answer"] or "", key=f"teacher_reply_{d['id']}")
            if st.button("Save response for student", key=f"save_reply_{d['id']}"):
                run("UPDATE doubts SET teacher_answer=?, status='Answered' WHERE id=?", (answer, d["id"]))
                st.success("Teacher response saved.")

# -------------------- STUDENT: LEARNING + TEACHER DOUBTS --------------------
else:
    st.header(f"Student learning space — {user}")
    st.subheader("Published curriculum")
    lessons = query("SELECT * FROM curricula WHERE published=1 ORDER BY id DESC")
    if lessons:
        for lesson in lessons:
            with st.expander(f"{lesson['grade']} · {lesson['subject']} · {lesson['title']}", expanded=True):
                st.caption("Teacher: " + lesson["teacher"])
                st.write(lesson["content"])
    else:
        st.info("No curriculum published yet.")

    st.subheader("Ask AI or send a doubt to your teacher")
    with st.form("ask_doubt"):
        subject = st.selectbox("Subject", ["Science", "Mathematics", "English", "Social Science", "Computer Science"])
        teacher = st.selectbox("Teacher", ["Anita Sharma", "Rahul Verma"])
        question = st.text_area("Your question", placeholder="Explain photosynthesis in simple words...")
        c1, c2 = st.columns(2)
        ask = c1.form_submit_button("Ask AI")
        send = c2.form_submit_button("Send to teacher")
    if ask and question.strip():
        response, engine = ai_generate(
            "Answer this student's question in simple, age-appropriate language. If uncertain, say so and encourage asking the teacher.\\n\\n" + question,
            "doubt"
        )
        st.markdown("**AI study assistant** · " + engine)
        st.write(response)
        st.caption("AI responses are learning support, not official academic assessment.")
    if send and question.strip():
        run("INSERT INTO doubts(student,teacher,subject,question,created_at) VALUES(?,?,?,?,?)",
            (user, teacher, subject, question, now()))
        st.success(f"Your doubt has been sent to {teacher}.")

    st.subheader("Your teacher responses")
    my_doubts = query("SELECT * FROM doubts WHERE student=? ORDER BY id DESC", (user,))
    if my_doubts:
        for d in my_doubts:
            with st.expander(f"{d['subject']} · {d['status']}"):
                st.write("**Your question:** " + d["question"])
                st.write("**Teacher response:** " + (d["teacher_answer"] or "Waiting for teacher response."))
