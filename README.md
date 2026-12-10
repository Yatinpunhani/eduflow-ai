# EduFlow AI
Three role-specific Gemini agents, orchestrated sequentially in Python. Government only supplies the principal's initial context. Teacher and student receive downstream outputs. Seven bounded calls demonstrate planning, consultation, teaching and feedback. The UI updates after each call. No external school database or authentication. The agents generate text; the Python workflow determines the next role.

Deploy app.py and requirements.txt to existing Streamlit Cloud repository. Set GEMINI_API_KEY in Secrets; optionally set GEMINI_MODEL to a model available to your account. Default is gemini-3.5-flash-lite, based on the prior error recommendation. Transient 503/429 errors retry twice. Live API and browser behavior have not been tested here. Never commit keys.
