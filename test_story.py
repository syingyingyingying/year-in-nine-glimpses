import unittest
from tempfile import TemporaryDirectory
from pathlib import Path
import copy
from PIL import Image
import nine, studio, story

class StoryTest(unittest.TestCase):
    def test_brief_approval_restore(self):
        with TemporaryDirectory() as td:
            root=Path(td);src=root/'photos';src.mkdir();notes={}
            for i in range(27):
                name=f'{i:02}.png'
                Image.new('RGB',(460+i*2,360),(i*9,60,140)).save(src/name)
                row=dict(page=i%9+1)
                if i<10:row.update(date='2026-01-02',tags=['出游'],city='海城')
                if i==0:row.update(event='第一次露营',caption='帐篷搭好啦')
                if i==11:row.update(date='2026-02-31')
                if i==12:row.update(date='2026-02-05',city='山城')
                if i==26:row.update(exclude=True)
                notes[name]=row
            nine.save(root/'notes.json',notes)
            project=root/'book';studio.prepare_project(project,src,root/'notes.json')
            assets_before=(project/'assets.json').read_bytes();p=nine.read(project/'board_plan.json')
            brief=story.build_brief(project)
            self.assertEqual(brief['totals']['selected'],26)
            self.assertEqual(brief['totals']['dated'],11)
            self.assertEqual(brief['totals']['unknown_dates'],15)
            self.assertEqual(brief['most_photographed_months'][0]['value'],'2026-01')
            self.assertEqual(brief['most_photographed_months'][0]['photo_count'],10)
            self.assertEqual(brief['first_experience_labels'][0]['value'],'第一次露营')
            self.assertEqual(len(brief['cities']),2)
            nine.render(project)
            draft=story.draft(project);story.validate(project,draft)
            corrupted=copy.deepcopy(draft);corrupted['pages'][0]['evidence_ids']=['bad']
            with self.assertRaises(ValueError):story.approve(project,corrupted,[1])
            self.assertEqual(nine.read(project/'board_plan.json'),p)
            draft['pages'][0]['title']='年度相册存档'
            draft['pages'][0]['subtitle']='26张照片，一年的记忆'
            result=story.approve(project,draft,[1]);self.assertEqual(result['changed_pages'],[1])
            changed=nine.read(project/'board_plan.json')
            self.assertEqual(changed[1:],p[1:])
            self.assertEqual(changed[0]['slots'],p[0]['slots'])
            self.assertEqual((project/'assets.json').read_bytes(),assets_before)
            with self.assertRaises(ValueError):story.approve(project,draft,[2])
            nine.render(project,1)
            a=nine.read(project/'v0001/qa.json')['pages'];b=nine.read(project/'v0002/qa.json')['pages']
            self.assertEqual([k for k in a if a[k]['sha256']!=b[k]['sha256']],['01.png'])
            story.restore(project,result['backup']);self.assertEqual(nine.read(project/'board_plan.json'),p)
            self.assertEqual((project/'assets.json').read_bytes(),assets_before)
            with self.assertRaises(ValueError):story.restore(project,result['backup'])
    def test_valid_date(self):
        self.assertEqual(story.valid_date({'date':'2026:12:03 12:33:09'}),'2026-12-03')
        self.assertIsNone(story.valid_date({'date':'2026-02-31'}))
        self.assertIsNone(story.valid_date({'date':'2026-12'}))
