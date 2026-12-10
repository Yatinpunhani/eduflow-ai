import os,json,time
import streamlit as st
from google import genai
from google.genai import types
from engine import database,rows,execute
st.set_page_config(page_title='EduFlow | Operations',layout='wide')
def secret(k,default=''):
 try:return st.secrets.get(k,os.getenv(k,default))
 except Exception:return os.getenv(k,default)
if 'db' not in st.session_state: st.session_state.db=database()
d=st.session_state.db
st.markdown('<style>.block-container{max-width:1250px;padding-top:2rem}[data-testid="stMetric"]{border:1px solid #64748b44;padding:16px;border-radius:10px}</style>',unsafe_allow_html=True)
st.caption('EDUFLOW / POLICY OPERATIONS'); st.title('School Operations Center'); st.caption('Controlled agent execution · Transactional records · Simulation environment')
with st.form('command'):
 policy=st.text_area('Government instruction',placeholder='Introduce French as mandatory for grades 6–10.'); run=st.form_submit_button('Execute policy',type='primary')
status=st.columns(3); slots=[x.empty() for x in status]; metrics=st.empty(); records=st.empty(); st.subheader('Execution evidence'); feed=st.container(); final=st.empty(); events=[]; started=time.monotonic(); active=set()
def render(role=None,title=''):
 for r,s in zip(('Principal','Teacher','Student'),slots):
  with s.container(border=True): st.subheader(r); st.caption(title if r==role else ('Participated' if r in active else 'Standby'))
 with metrics.container():
  for c,t in zip(st.columns(4),('subjects','curriculum','sessions','timetable')): c.metric(t.title(),len(rows(d,t)))
 with records.container():
  st.caption('CURRENT SCHOOL RECORDS (during execution, changes may be staged)'); st.dataframe(rows(d,'curriculum'),hide_index=True,use_container_width=True)
def emit(role,title,data):
 active.add(role); events.append((role,title)); render(role,title)
 with feed:
  with st.container(border=True):
   st.caption(f'{len(events):03} / {role.upper()} / +{time.monotonic()-started:.1f}s'); st.markdown('**'+title+'**')
   if isinstance(data,list): st.dataframe(data,hide_index=True,use_container_width=True)
   elif isinstance(data,dict): st.json(data)
   else: st.write(data)
render()
if run and policy.strip():
 key=secret('GEMINI_API_KEY'); model=secret('GEMINI_MODEL','gemini-3.5-flash-lite')
 if not key: final.error('Configure GEMINI_API_KEY in Secrets.')
 else:
  client=genai.Client(api_key=key)
  def ask(role,prompt):
   for attempt in range(3):
    try:
     response=client.models.generate_content(model=model,contents='You are the '+role+' in a fictional school. Follow your role and return only requested JSON. '+prompt,config=types.GenerateContentConfig(response_mime_type='application/json')); obj=json.loads(response.text)
     if not isinstance(obj,dict): raise ValueError('Model returned invalid JSON object')
     return obj
    except Exception as e:
     if attempt==2 or not any(x in str(e) for x in ('429','500','502','503','504')): raise
     time.sleep(2**attempt)
  try:
   result=execute(d,policy,ask,emit); render(); final.info('Principal → Government: '+result)
  except Exception as e:
   render(); final.error('Principal → Government: Request failed. Uncommitted changes reverted. '+(str(e)[:240] if isinstance(e,ValueError) else type(e).__name__+' — check model, quota and configuration.'))
st.caption('Fictional data · Session-local SQLite · Simulated learning outcomes · Not a production system')
