import re

def direct_removal(policy):
    match = re.fullmatch(r"\s*(?:please\s+)?(?:remove|delete|drop)\s+(?:the\s+subject\s+)?(.+?)\s+from\s+(?:(?:your|our|the)\s+)?(?:school(?:\s+curriculum)?|curriculum|subjects)(?:\s+completely)?[.!]?\s*", policy, re.I)
    return match.group(1).strip() if match else None

def remove_verified(db, name):
    row = db.execute("SELECT name FROM subjects WHERE name=?", (name,)).fetchone()
    if not row:
        raise ValueError("Subject not found: " + name)
    name = row[0]
    change_subject(db, "remove_subject", name)
    for table, column in (("subjects", "name"), ("timetable", "subject")):
        if db.execute(f"SELECT 1 FROM {table} WHERE {column}=? COLLATE NOCASE", (name,)).fetchone():
            raise ValueError("Removal verification failed")
    return name

def change_subject(db, operation, name, syllabus=''):
    name=name.strip()
    if not name: raise ValueError('Subject name required')
    if operation=='remove_subject':
        for table in ('grade_curriculum','classroom'):
            if db.execute('SELECT 1 FROM sqlite_master WHERE name=?',(table,)).fetchone(): db.execute(f'DELETE FROM {table} WHERE subject=?',(name,))
        db.execute('DELETE FROM timetable WHERE subject = ? COLLATE NOCASE',(name,))
        db.execute('DELETE FROM subjects WHERE name = ?',(name,))
        assert db.execute('SELECT 1 FROM subjects WHERE name=?',(name,)).fetchone() is None
        return 'Verified absent: '+name
    if operation not in ('add_subject','update_subject') or not syllabus.strip(): raise ValueError('Invalid operation or empty syllabus')
    if operation=='add_subject':
        db.execute('INSERT INTO subjects VALUES (?,?) ON CONFLICT(name) DO NOTHING',(name,syllabus))
    else:
        if not db.execute('UPDATE subjects SET syllabus=? WHERE name=?',(syllabus,name)).rowcount: raise ValueError('Subject does not exist')
    assert db.execute('SELECT 1 FROM subjects WHERE name=?',(name,)).fetchone()
    return 'Verified '+operation+': '+name
