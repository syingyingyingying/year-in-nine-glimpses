import unittest
from pathlib import Path
from tempfile import TemporaryDirectory
from PIL import Image
import nine,studio,vision,smart
class VisionExchange(unittest.TestCase):
    def test_cover_and_semantic_score(self):
        data=[]
        for i in range(36):
            tag=('person','food','nature','city','study_work','milestone')[i%6]
            data.append(dict(id=str(i),group=str(i),width=1000,height=700,priority=0,
                  people=False,page=0,caption='',date=None,exclude=False,
                  visual_annotation=dict(labels=[tag],confidence=.9)))
        buckets=smart.allocate(data)
        self.assertEqual(sum(len(b) for b in buckets),36)
        self.assertTrue(any('person' in smart.visual_labels(a) for a in buckets[0]))
        self.assertTrue(any('food' in smart.visual_labels(a) for a in buckets[7]))
        self.assertTrue(any('city' in smart.visual_labels(a) for a in buckets[3]))
    def test_pending_approval_hash_and_undo(self):
        with TemporaryDirectory() as td:
            r=Path(td);src=r/'photos';src.mkdir()
            for i in range(18):
                Image.new('RGB',(360+i*4,250),(i*13,55,110)).save(src/f'{i:02}.png')
            p=r/'book';studio.prepare_project(p,src)
            before=(p/'assets.json').read_bytes();plan=(p/'board_plan.json').read_bytes()
            records=vision.contact_sheets(p,r/'sheets')
            self.assertEqual(len(records),18);self.assertTrue((r/'sheets/contact-01.jpg').exists())
            payload=dict(format=vision.FORMAT,items=[dict(id=a['id'],hash=a['hash'],labels=['food' if i%3==0 else 'nature'],confidence=.85) for i,a in enumerate(records)])
            bad=dict(format=vision.FORMAT,items=[dict(payload['items'][0],hash='bad')])
            with self.assertRaises(ValueError):vision.validate(p,bad)
            duplicate=dict(format=vision.FORMAT,items=[payload['items'][0],payload['items'][0]])
            with self.assertRaises(ValueError):vision.validate(p,duplicate)
            f=r/'annotations.json';nine.save(f,payload)
            vision.save_suggestions(p,f)
            self.assertEqual((p/'assets.json').read_bytes(),before)
            self.assertEqual((p/'board_plan.json').read_bytes(),plan)
            result=vision.approve(p,f)
            self.assertEqual(result['annotated'],18)
            self.assertEqual(sum(len(x['slots']) for x in result['pages']),18)
            self.assertTrue(all(a.get('visual_annotation') for a in nine.read(p/'assets.json')))
            nine.render(p)
            import review
            review.restore(p,result['backup'])
            self.assertEqual(nine.read(p/'assets.json'),__import__('json').loads(before))
            self.assertEqual(nine.read(p/'board_plan.json'),__import__('json').loads(plan))
