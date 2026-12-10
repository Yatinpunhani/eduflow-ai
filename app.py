import os,json,time
import streamlit as st
from google import genai
from google.genai import types
from engine import database,rows,execute
from school import tick
st.set_page_config(page_title='EduFlow | School Operations',layout='wide')
def secret(k,default=''):
 try:return st.secrets.get(k,os.getenv(k,default))
 except Exception:return os.getenv(k,default)
if 'db' not in st.session_state:
 st.session_state.db=database(); st.session_state.school={}; st.session_state.feed=[]; st.session_state.report=''; st.session_state.evidence=[]
d=st.session_state.db
st.markdown('<style>.block-container{max-width:1300px;padding-top:2rem}[data-testid="stMetric"]{border:1px solid #64748b44;padding:16px;border-radius:10px}</style>',unsafe_allow_html=True)
st.caption('EDUFLOW / AUTONOMOUS OPERATIONS'); st.title('School Operations Center'); st.caption('Live scheduled simulation · Policy-driven AI orchestration')
with st.form('command'):
 policy=st.text_area('Government instruction',placeholder='Add French to your curriculum from class 6th to 8th only.'); run=st.form_submit_button('Execute policy',type='primary')
if run and policy.strip():
 st.session_state.evidence=[]; live=st.empty(); key=secret('GEMINI_API_KEY'); model=secret('GEMINI_MODEL','gemini-3.5-flash-lite')
 def emit(role,title,data):
  st.session_state.evidence.append((role,title,data)); live.info(f'{role} · {title}');
  with st.container(border=True):
   st.caption(role); st.write(title); st.write(data)
 def ask(role,prompt):
  if not key: raise ValueError('Missing GEMINI_API_KEY')
  client=genai.Client(api_key=key)
  for attempt in range(4):
   try:
    r=client.models.generate_content(model=model,contents=f'You are the {role}. Return requested JSON only. '+prompt,config=types.GenerateContentConfig(response_mime_type='application/json')); return json.loads(r.text)
   except Exception as e:
    code=getattr(e,'code',None)
    if attempt==3 or not (code in (429,500,502,503,504) or any(str(x) in str(e) for x in (429,500,502,503,504))): raise ValueError(f'Gemini {code or type(e).__name__}; model {model}. Check availability and quota.') from None
    live.warning(f'Gemini temporarily unavailable; retry {attempt+1}/3'); time.sleep(2**attempt)
 try: st.session_state.report=execute(d,policy,ask,emit)
 except Exception as e: st.session_state.report='Request failed; uncommitted changes reverted. '+str(e)[:250]
 live.empty()
if st.session_state.report: st.info('Principal → Government: '+st.session_state.report)
@st.fragment(run_every=4)
def campus():
 e=tick(d,st.session_state.school); feed=st.session_state.feed; feed.append(e); del feed[:-24]
 cols=st.columns(3)
 for col,role in zip(cols,('Principal','Teacher','Student')):
  with col.container(border=True): st.subheader(role); st.caption('ACTIVE · '+e['title'] if e['role']==role else 'Available')
 for col,t in zip(st.columns(4),('subjects','curriculum','sessions','timetable')): col.metric(t.title(),len(rows(d,t)))
 a,b=st.columns([3,2]);
 with a:
  st.subheader('Live classroom'); st.caption('Scheduled simulation · scripted activity, not live LLM output'); st.markdown('### '+e['title']); st.write(e['text'])
  for item in reversed(feed[-8:]):
   with st.container(border=True): st.caption(item['role']+' / '+item['title']); st.write(item['text'])
 with b:
  st.subheader('Current curriculum'); st.dataframe(rows(d,'curriculum'),hide_index=True); st.subheader('Timetable'); st.dataframe(rows(d,'timetable'),hide_index=True)
campus()
with st.expander('Latest policy execution evidence'):
 for role,title,data in st.session_state.evidence: st.caption(role+' / '+title); st.write(data)
st.caption('Fictional school · Browser-session simulation · Policy execution pauses scheduled activity · SQLite session-local')
