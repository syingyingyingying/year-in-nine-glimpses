import unittest
import smart
from pathlib import Path
from tempfile import TemporaryDirectory
from PIL import Image
import nine,studio

def asset(i,**kw):
 a=dict(id=f'{i:04}',group=f'{i:04}',width=800,height=600,priority=0,people=False,
        exclude=False,page=0,date='',caption='',file=f'{i}.jpg')
 return a|kw
class SmartTest(unittest.TestCase):
 def test_theme_evidence_and_locks(self):
  data=[asset(1,caption='蛋糕和咖啡'),asset(2,caption='合照',people=True),
        asset(3,caption='海边旅行',city='厦门'),asset(4,caption='第一次毕业答辩'),
        asset(5,date='2026-03-15'),asset(6,date='2026-11-05'),asset(7,caption='日落雪景'),
        asset(8,caption='实验室运动反差'),asset(9,priority=40),
        asset(10,page=5),asset(11,page=8,group='0001'),asset(12,exclude=True)]
  b=smart.allocate(data);lookup={a['id']:i+1 for i,items in enumerate(b) for a in items}
  self.assertEqual(len(lookup),10)
  self.assertEqual(lookup['0010'],5)
  self.assertEqual(lookup['0011'],8)
  self.assertNotIn('0001',lookup);self.assertNotIn('0012',lookup)
  self.assertEqual(lookup['0002'],6);self.assertEqual(lookup['0003'],4)
  self.assertEqual(lookup['0004'],9);self.assertEqual(lookup['0005'],2);self.assertEqual(lookup['0006'],3)
  self.assertTrue(all(b))
  self.assertEqual(lookup['0008'],7)

 def test_studio_prepare_and_edit(self):
  with TemporaryDirectory() as td:
   r=Path(td);source=r/'photos';source.mkdir()
   for i in range(18):
    Image.new('RGB',(320+i*5,260),(i*13,70,130)).save(source/f'{i:02}.jpg')
   project=r/'project'
   pages=studio.prepare_project(project,source)
   self.assertEqual(len(pages),9);self.assertTrue(all(p['slots'] for p in pages))
   page=pages[0];lead=page['slots'][-1]['id']
   changed=studio.edit_page(project,0,'新标题','测试副标题',lead)
   self.assertEqual(changed[0]['title'],'新标题')
   self.assertEqual(next(s['id'] for s in changed[0]['slots'] if s['lead']),lead)
   self.assertEqual(changed[1:],pages[1:])
   self.assertTrue(list(project.glob('draft-*.json')))
   with self.assertRaises(ValueError):studio.prepare_project(project,source)
   nine.render(project)
   self.assertEqual(len(list((studio.latest_export(project)/'png').glob('*.png'))),9)
