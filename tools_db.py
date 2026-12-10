def change_subject(db, operation, name, syllabus=''):
    name=name.strip()
    if not name: raise ValueError('Subject name required')
    if operation=='remove_subject':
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
