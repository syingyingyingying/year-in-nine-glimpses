import copy
import unittest
from tempfile import TemporaryDirectory
from pathlib import Path
from PIL import Image
import nine, studio, vision, local_vision, review
from review_session import ReviewSession, asset_basis
from test_local_vision import DummyBackend

class BatchReviewTest(unittest.TestCase):
    def test_explicit_review_checkpoint_and_apply(self):
        with TemporaryDirectory() as td:
            r=Path(td);src=r/'photos';src.mkdir()
            for i in range(18):
                Image.new('RGB',(350+i*4,250),(i*13,40,120)).save(src/f'{i:02}.png')
            project=r/'book';studio.prepare_project(project,src)
            before=(project/'assets.json').read_bytes()
            plan=(project/'board_plan.json').read_bytes()
            payload=local_vision.predict(project,DummyBackend(),batch=2)
            s=ReviewSession(project,payload)
            ids=list(s.items)
            self.assertEqual(len(s.candidates('pending')),18)
            self.assertEqual(len(s.candidates(category='food')),9)
            with self.assertRaises(ValueError):s.approved_payload()
            with self.assertRaises(ValueError):s.accept_suggestions(ids[:2])
            self.assertEqual(s.decisions,{})
            s.accept_suggestions([ids[0],ids[2]])
            s.decide([ids[1]],['person','activity'])
            s.decide([ids[3]],[])
            self.assertEqual(s.candidates('accepted'),ids[:3])
            self.assertEqual(s.candidates('skipped'),[ids[3]])
            self.assertEqual(len(s.candidates('pending')),14)
            checkpoint=r/'checkpoint.json';nine.save(checkpoint,s.checkpoint())
            with self.assertRaises(ValueError):vision.approve(project,checkpoint)
            restored=ReviewSession(project,nine.read(checkpoint))
            self.assertEqual(restored.decisions,s.decisions)
            restored.reset([ids[2]])
            self.assertEqual(len(restored.candidates('pending')),15)
            self.assertEqual((project/'assets.json').read_bytes(),before)
            self.assertEqual((project/'board_plan.json').read_bytes(),plan)
            approved=restored.approved_payload()
            self.assertEqual({i['id'] for i in approved['items']},{ids[0],ids[1]})
            f=r/'approved.json';nine.save(f,approved)
            result=vision.approve(project,f)
            self.assertEqual(result['annotated'],2)
            self.assertEqual(sum(len(p['slots']) for p in result['pages']),18)
            a={a['id']:a for a in nine.read(project/'assets.json')}
            self.assertEqual(a[ids[1]]['visual_annotation']['labels'],['person','activity'])
            self.assertNotIn('visual_annotation',a[ids[3]])
            with self.assertRaises(ValueError):ReviewSession(project,payload)
            with self.assertRaises(ValueError):vision.approve(project,f)
            review.restore(project,result['backup'])
            self.assertEqual(nine.read(project/'assets.json'),__import__('json').loads(before))
            self.assertEqual(nine.read(project/'board_plan.json'),__import__('json').loads(plan))

    def test_invalid_checkpoint(self):
        with TemporaryDirectory() as td:
            r=Path(td);src=r/'photos';src.mkdir()
            for i in range(9):Image.new('RGB',(300+i*2,250),(i*20,30,100)).save(src/f'{i}.png')
            project=r/'book';studio.prepare_project(project,src)
            p=local_vision.predict(project,DummyBackend())
            bad=copy.deepcopy(p);bad['review_decisions']={'not-a-photo':['food']}
            with self.assertRaises(ValueError):ReviewSession(project,bad)
            s=ReviewSession(project,p);i=next(iter(s.items))
            with self.assertRaises(ValueError):s.decide([i],['unknown'])
            s.decide([i],['food'])
            (project/'images'/(i+'.png')).write_bytes(b'changed')
            with self.assertRaises(ValueError):s.approved_payload()
