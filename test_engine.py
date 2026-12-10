import unittest
from engine import database,execute,rows
class Tests(unittest.TestCase):
 def setUp(self): self.d=database(); self.roles=[]
 def runplan(self,action,subject='',grades=None,**kw):
  def ask(role,p):
   self.roles.append(role)
   if role=='Principal': return dict(action=action,subject=subject,grades=grades or [],mandatory=True,**kw)
   if 'exactly one per grade' in p:return {'grades':[{'grade':g,'syllabus':'Basics'} for g in grades]}
   if 'lesson:string' in p:return dict(lesson='Lesson',question='Question',answer='Answer')
   if 'doubt:string' in p:return {'doubt':'Why?'}
   if 'clarification:string' in p:return {'clarification':'Explanation'}
   if 'response:string' in p:return {'response':'Answer'}
   if 'score:integer' in p:return {'score':8,'feedback':'Good'}
   raise ValueError('unexpected')
  return execute(self.d,'test',ask,lambda *a:None)
 def test_missing(self): self.assertIn('Not executed',self.runplan('assess','Physics')); self.assertEqual(self.roles,['Principal'])
 def test_remove(self): self.runplan('remove','English'); self.assertFalse(any(r['subject']=='English' for r in rows(self.d,'timetable')))
 def test_add(self): self.runplan('add','French',[6,7,8,9,10]); self.assertEqual([r['grade'] for r in rows(self.d,'sessions')],[6,7,8,9,10])
 def test_directory(self): self.runplan('list',table='teachers'); self.assertEqual(self.roles,['Principal'])
 def test_invalid_grade(self): self.assertRaises(ValueError,self.runplan,'add','French',[13])
 def test_duplicate(self): self.assertIn('Not executed',self.runplan('add','English',[6]))
 def test_assess(self): self.runplan('assess','Science',[6]); self.assertEqual(len(rows(self.d,'sessions')),1)
 def test_rollback(self):
  def ask(role,p):
   if role=='Principal':return dict(action='add',subject='French',grades=[6],mandatory=True)
   if 'exactly one per grade' in p:return {'grades':[{'grade':6,'syllabus':'Basics'}]}
   raise ValueError('failure')
  self.assertRaises(ValueError,execute,self.d,'test',ask,lambda *a:None); self.assertNotIn('French',[r['name'] for r in rows(self.d,'subjects')])
if __name__=='__main__':unittest.main()

class ResponseTests(unittest.TestCase):
 def test_arrays(self):
  from engine import normalize
  self.assertEqual(normalize([{'action':'add'}],'plan'),{'action':'add'})
  self.assertEqual(normalize([{'grade':1,'syllabus':'French greetings'}],'exactly one per grade')['grades'][0]['grade'],1)
  with self.assertRaises(ValueError): normalize(['bad'],'plan')
 def test_grade_one_array_workflow(self):
  d=database()
  def ask(role,p):
   if role=='Principal':return [{'action':'add','subject':'French','grades':[1],'mandatory':True}]
   if 'exactly one per grade' in p:return [{'grade':1,'syllabus':'Greetings'}]
   if 'lesson:string' in p:return [{'lesson':'Bonjour','question':'Say hello','answer':'Bonjour'}]
   if 'doubt:string' in p:return [{'doubt':'When?'}]
   if 'clarification:string' in p:return [{'clarification':'During the day'}]
   if 'response:string' in p:return [{'response':'Bonjour'}]
   return [{'score':10,'feedback':'Correct'}]
  execute(d,'Add french to class 1st only as mandatory subject',ask,lambda *a:None)
  self.assertEqual([r['grade'] for r in rows(d,'curriculum') if r['subject']=='French'],[1])
  self.assertEqual(len(rows(d,'sessions')),1)
