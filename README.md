# EduFlow AI — Working MVP

## Business rule (implemented)
**Government → Principal → Teacher → Student**

- Government can send official messages/circulars to the Principal only.
- Government cannot send directly to teachers or students.
- Principal reviews government messages, uses AI to interpret them, then approves and forwards school instructions.
- Teachers receive principal instructions, generate/edit curriculum drafts, publish lessons, and answer student doubts.
- Students view published curriculum, ask the AI study assistant, and send doubts to teachers.

## Stack
- Python + Streamlit UI
- SQLite database
- PyPDF for text-based PDF extraction
- Google Gemini (`gemini-2.5-flash`) as the optional real LLM
- Transparent demo fallback if no API key is configured

## Run locally
```bash
python -m venv .venv
# Windows:
.venv\Scripts\activate
# macOS/Linux:
source .venv/bin/activate

pip install -r requirements.txt
streamlit run app.py
```

## Enable a real LLM (optional)
The app runs without an API key, but no-key mode is a clearly labelled template/demo fallback, **not a real AI model**.

1. Create a Gemini API key at https://aistudio.google.com/
2. Create `.streamlit/secrets.toml` in the project:
   ```toml
   GEMINI_API_KEY = "paste-your-key-here"
   ```
3. Restart the app.

Alternatively set the environment variable `GEMINI_API_KEY`. Never commit secrets to GitHub.

## Deploy (recommended for this codebase)
This is a Streamlit application. Deploy it on **Streamlit Community Cloud**, not Vercel:
1. Create a GitHub repository and upload these project files.
2. Open https://share.streamlit.io/ and create a new app.
3. Select the repository, branch and `app.py`.
4. In app settings → Secrets, add `GEMINI_API_KEY` if available.
5. Deploy and test all four demo roles.

### Why not Vercel?
Vercel is designed primarily for web frontends and serverless functions; it does not natively host a persistent Streamlit server. For a Vercel deployment, the project should be rebuilt with a Next.js frontend and a separately hosted Python API, plus managed database/storage. That is unnecessary complexity for this short MVP.

## Demo walkthrough
1. Select **Government** and send a circular/instruction.
2. Select **Principal**; open the government inbox; generate AI interpretation; review/edit it; approve and forward it to a teacher.
3. Select **Teacher** (choose the assigned teacher); view the instruction; generate curriculum; review and publish it.
4. Select **Student**; view the published curriculum; ask AI a question and/or send a doubt to a teacher.
5. Return to **Teacher**; answer the doubt.
6. Return to **Student**; view the teacher's answer.

## Important MVP limitations
- Sidebar role selection is demo access, not secure authentication.
- SQLite/local disk is suitable for a demo; hosted ephemeral storage is not durable production storage.
- No OCR for scanned PDFs.
- Sample teacher/student accounts are hardcoded.
- Before real school/government use: add secure authentication, role-based authorization, school/tenant isolation, PostgreSQL, persistent private file storage, audit trails, backups, consent/privacy controls and human approval policies.
