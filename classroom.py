import re, json

def parse(policy):
    m=re.search(r'\b(?:add|introduce|make)\s+(.+?)\s+(?:as\s+)?(?:a\s+)?mandatory\s+subject\s+(?:from|for)\s+class(?:es)?\s*(\d+)(?:st|nd|rd|th)?\s*(?:to|-)\s*(?:class\s*)?(\d+)',policy,re.I)
    if not m: return None
    name,a,b=m.group(1).strip(),int(m.group(2)),int(m.group(3))
    if not 1<=a<=b<=12: raise ValueError('Invalid grade range')
    return name.title(),a,b

def setup(db):
    db.execute('CREATE TABLE IF NOT EXISTS grade_curriculum(subject TEXT COLLATE NOCASE, grade INTEGER, syllabus TEXT, PRIMARY KEY(subject,grade))')
    db.execute('CREATE TABLE IF NOT EXISTS classroom(subject TEXT COLLATE NOCASE, grade INTEGER, transcript TEXT, PRIMARY KEY(subject,grade))')
    db.commit()

def run_classroom(db, plan, ask_role, emit):
    name,a,b=plan
    db.execute('SAVEPOINT classroom_run')
    try:
        emit('Principal','Policy approved',f'{name} mandatory for classes {a}–{b} only. Teacher, prepare grade-specific curriculum.')
        curriculum=ask_role('Teacher',f'Principal requests mandatory {name} for grades {a} through {b}. Return JSON object with key grades, an array of objects with integer grade and nonempty syllabus (topics and learning objectives). Exactly one per requested grade.')
        rows=curriculum['grades']
        if sorted(x['grade'] for x in rows)!=list(range(a,b+1)) or any(not isinstance(x['syllabus'],str) or not x['syllabus'].strip() for x in rows): raise ValueError('Teacher returned incomplete curriculum')
        emit('Teacher','Curriculum prepared',rows)
        db.execute('INSERT INTO subjects VALUES (?,?) ON CONFLICT(name) DO UPDATE SET syllabus=excluded.syllabus',(name,f'Mandatory for classes {a}–{b}'))
        db.execute('DELETE FROM grade_curriculum WHERE subject=?',(name,))
        db.execute('DELETE FROM classroom WHERE subject=?',(name,))
        db.executemany('INSERT INTO grade_curriculum VALUES (?,?,?)',[(name,x['grade'],x['syllabus']) for x in rows])
        emit('Principal','Curriculum saved',f'Verified grade-specific records for classes {a}–{b}.')
        for row in sorted(rows,key=lambda x:x['grade']):
            g=row['grade']; context=f'{name}, class {g}, syllabus: {row["syllabus"]}'
            lesson=ask_role('Teacher',context+' Create an introductory lesson. JSON: {"lesson":"actual teaching content", "question":"one assessment question", "answer":"correct answer"}.')
            for k in ('lesson','question','answer'):
                if not isinstance(lesson[k],str) or not lesson[k].strip(): raise ValueError('Missing lesson content')
            emit('Teacher',f'Class {g} · Classroom board',lesson['lesson'])
            student=ask_role('Student',context+' You are a simulated learner. Teacher lesson: '+lesson['lesson']+' Assessment: '+lesson['question']+'. Return JSON {"doubt":"a genuine question or empty string if none", "response":"your answer to assessment"}.')
            if not all(isinstance(student[k],str) for k in ('doubt','response')) or not student['response'].strip(): raise ValueError('Missing student response')
            emit('Student',f'Class {g} · Student doubt',student['doubt'] or 'No doubt raised by simulated student.')
            emit('Teacher',f'Class {g} · Assessment question',lesson['question'])
            emit('Student',f'Class {g} · Assessment answer',student['response'])
            feedback=ask_role('Teacher',json.dumps({'lesson':lesson,'student':student})+' Return JSON {"clarification":"answer the doubt or say none", "feedback":"evaluate student answer", "score": integer from 0 to 10}.')
            if not isinstance(feedback['score'],int) or not 0<=feedback['score']<=10 or not all(isinstance(feedback[k],str) and feedback[k].strip() for k in ('clarification','feedback')): raise ValueError('Invalid assessment')
            emit('Teacher',f'Class {g} · Doubt resolution',feedback['clarification'])
            emit('Teacher',f'Class {g} · Assessment result',f'{feedback["score"]}/10 — {feedback["feedback"]}')
            db.execute('INSERT INTO classroom VALUES (?,?,?)',(name,g,json.dumps({'lesson':lesson,'student':student,'feedback':feedback},ensure_ascii=False)))
        for table in ('grade_curriculum','classroom'):
            if [x[0] for x in db.execute(f'SELECT grade FROM {table} WHERE subject=? ORDER BY grade',(name,))]!=list(range(a,b+1)): raise ValueError('Grade verification failed')
        db.execute('RELEASE classroom_run')
        return f'{name} is mandatory for classes {a}–{b} only. Curriculum, introductory lessons and simulated assessments completed for {b-a+1} grades.'
    except Exception:
        db.execute('ROLLBACK TO classroom_run'); db.execute('RELEASE classroom_run'); raise
