# EduFlow AI — Dynamic routing
Deploy app.py and requirements.txt on Streamlit Community Cloud. Set GEMINI_API_KEY in Secrets; optionally set GEMINI_MODEL to an available Gemini model (default gemini-3.5-flash-lite, based on prior API error). Never commit secrets.

Three role-specific agents use the same LLM. The model selects one action at a time (read, save_subject, send). Python validates communication edges, executes SQLite tools and stops when Principal replies to Government or after 18 steps. Each agent has a separate inbox. Subject writes require an additional model authorization check; this is not a production security boundary. Records are fictional and session-local. No actual school actions. Temporary API errors retry twice. No guaranteed model availability or routing accuracy. No automatic rollback of partial writes.

Try: Give me the list of all teachers. / Collect teacher feedback. / Make French mandatory and teach a beginner lesson. / Conduct a mathematics assessment. The first request should read teachers and reply directly, without activating other agents. Actual behavior depends on the LLM.

Fixed edition: Principal executes explicit subject add/remove/update operations through tools_db.py. Removing a subject also removes matching timetable entries; teacher employment records remain unchanged. Unverified workflows roll back. Upload tools_db.py alongside app.py. Completion and authorization use Gemini checks, not production security controls.
