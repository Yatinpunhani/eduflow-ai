import json

def tick(d, state):
    """One scheduled simulation event; never calls the external API."""
    stages=('Teacher','Student','Teacher','Student','Teacher','Principal')
    phase=state.get('phase',0)
    if phase==0 or not state.get('lesson'):
        roster=[dict(r) for r in d.execute('SELECT t.*,c.syllabus FROM timetable t JOIN curriculum c ON c.subject=t.subject AND c.grade=t.grade ORDER BY t.period,t.grade')]
        if not roster: return {'role':'Principal','title':'School idle','text':'No scheduled classes.'}
        lesson=roster[state.get('cursor',0)%len(roster)]; state['lesson']=lesson; state['cursor']=state.get('cursor',0)+1; phase=0
    l=state['lesson']; s=l['subject']; g=l['grade']
    if not d.execute('SELECT 1 FROM curriculum WHERE subject=? AND grade=?',(s,g)).fetchone():
        state['phase']=0; state.pop('lesson',None); return tick(d,state)
    teacher=d.execute('SELECT name FROM teachers WHERE specialty=?',(s,)).fetchone() or d.execute("SELECT name FROM teachers WHERE specialty='Languages'").fetchone()
    name=teacher[0] if teacher else 'Unassigned faculty (simulation)'
    student=d.execute('SELECT name FROM students WHERE grade=?',(g,)).fetchone(); learner=student[0] if student else 'Simulated learner'
    texts=[f'{name} opens the lesson: {l["syllabus"]}.',f'{learner}: Could you explain the first concept with an example?',f'{name}: We will break the concept into smaller steps and practice an example from the syllabus.',f'{learner}: I understand the steps now; I will practice independently.',f'{name} → Principal: Grade {g} lesson completed; follow-up practice recommended.',f'Principal acknowledges the class report and advances the timetable.']
    state['phase']=(phase+1)%len(stages)
    return {'role':stages[phase],'title':f'Grade {g} · {s}','text':texts[phase]}
