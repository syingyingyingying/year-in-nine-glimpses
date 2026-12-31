import copy
import unittest
from tempfile import TemporaryDirectory
from pathlib import Path
from PIL import Image
import nine,studio,local_vision,vision

class DummyBackend:
    def classify(self,images):
        outputs=[]
        for i,im in enumerate(images):
            s={k:.05 for k in local_vision.PROMPTS}
            s['food']=.99 if i%2==0 else .25
            s['nature']=.10 if i%2==0 else .20
            outputs.append(s)
        return outputs

class LocalVisionTest(unittest.TestCase):
    def test_pending_and_abstention(self):
        with TemporaryDirectory() as td:
            root=Path(td);src=root/'photos';src.mkdir()
            for i in range(18):Image.new('RGB',(450+i*2,320),(i*13,60,140)).save(src/f'{i:02}.jpg')
            book=root/'book';studio.prepare_project(book,src)
            initial=(book/'assets.json').read_bytes(),(book/'board_plan.json').read_bytes()
            payload=local_vision.predict(book,DummyBackend(),batch=2)
            self.assertEqual(len(payload['items']),18)
            self.assertEqual(payload['items'][0]['labels'],['food'])
            self.assertEqual(payload['items'][1]['labels'],['unknown'])
            self.assertEqual(initial,((book/'assets.json').read_bytes(),(book/'board_plan.json').read_bytes()))
            nine.save(root/'suggestions.json',payload)
            self.assertEqual(len(vision.validate(book,payload)),18)
            result=vision.approve(book,root/'suggestions.json')
            self.assertEqual(result['annotated'],18)
            with self.assertRaises(ValueError):local_vision.predict(book,DummyBackend())
    def test_threshold_and_validation(self):
        s={k:.1 for k in local_vision.PROMPTS};s['food']=.9;s['unknown']=.95
        self.assertEqual(local_vision.decide(s)[0],['unknown'])
        s['unknown']=.1
        self.assertEqual(local_vision.decide(s)[0],['food'])
        s['food']=float('nan')
        with self.assertRaises(ValueError):local_vision.decide(s)
