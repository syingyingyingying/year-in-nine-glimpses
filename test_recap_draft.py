from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from PIL import Image,ImageDraw
import recap
import recap_draft
import nine

LINE='最好笑的不是夜景，是我们在车站分完一袋橘子。'

class DraftTest(unittest.TestCase):
    def test_working_draft_recovers_incomplete_input_and_relinks(self):
        with TemporaryDirectory() as t:
            p=Path(t);raw=dict(scope='trip',period_start='2026-0',timeline='还没写完',memories=[])
            pending=recap_draft.pending_answer('open',LINE,['0001'])
            recap_draft.write(p,raw,pending)
            loaded=recap_draft.read(p);self.assertEqual(loaded['story'],raw);self.assertEqual(loaded['pending'],pending)
            memories=[dict(title='',text=LINE,photo_ids=['0001']),dict(title='',text='另一件事',photo_ids=['0003'])]
            changed=recap_draft.change_links(memories,0,['0002'])
            self.assertEqual(changed[0]['text'],LINE);self.assertEqual(changed[0]['photo_ids'],['0002'])
            self.assertEqual(memories[0]['photo_ids'],['0001'])
            with self.assertRaises(ValueError):recap_draft.change_links(memories,0,['0003'])
            recap_draft.write(p,dict(raw,memories=changed),None)
            self.assertEqual(recap_draft.read(p)['story']['memories'],changed)
            self.assertIsNone(recap_draft.read(p)['pending'])
            self.assertEqual(list(p.iterdir()),[p/recap_draft.NAME])
    def test_same_day_not_event_proof_and_unlinked_quote(self):
        with TemporaryDirectory() as t:
            root=Path(t);src=root/'src';src.mkdir();notes={}
            for i in range(8):
                name=f'{i:02}.png';im=Image.new('RGB',(360,280),(30+i*26,90,130))
                ImageDraw.Draw(im).rectangle((i*9,10,i*9+30,260),fill='#f3efde');im.save(src/name)
                notes[name]=dict(date='2026-11-28',caption='不同照片'+str(i))
            p=recap.prepare(root/'project',src)
            rows=nine.read(p/'assets.json')
            for a in rows:a['date']='2026-11-28'
            nine.save(p/'assets.json',rows)
            raw=dict(scope='trip',timeline='11月28日：'+LINE)
            m,_=recap.preview(p,raw)
            self.assertEqual(m['matched_photo_count'],0)
            self.assertEqual(len(m['date_candidates']),8)
            self.assertIn('未关联照片',m['pages'][0]['subtitle'])
            self.assertEqual(m['selected'],8)
            raw=dict(scope='trip',memories=[dict(text=LINE,photo_ids=['0002'])])
            m,images=recap.preview(p,raw)
            self.assertEqual(m['match_basis'],{'0002':'owner_link'})
            self.assertEqual(m['story']['memories'][0]['text'],LINE)
            self.assertEqual(m['pages'][0]['slots'][0]['id'],'0002')
            self.assertTrue(all('0002' not in [s['id'] for s in q['slots']] for q in m['pages'][1:]))
            self.assertEqual(sum(len(q['slots']) for q in m['pages']),8)
            self.assertEqual(images[1].size,(1080,1920))

if __name__=='__main__':unittest.main()
