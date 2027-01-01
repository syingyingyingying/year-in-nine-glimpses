from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from PIL import Image,ImageDraw
import album
import nine
import photo_edit
import story
import visual_qa


class VisualQATest(unittest.TestCase):
    def test_actual_render_improvement_and_undo(self):
        with TemporaryDirectory() as tmp:
            root=Path(tmp);src=root/'src';src.mkdir();notes={}
            for i in range(12):
                name=f'{i:02}.png'
                im=Image.new('RGB',(350,270),(i*20,80,130))
                ImageDraw.Draw(im).rectangle((i*8,8,i*8+19,60),fill='#e7e7db');im.save(src/name)
                notes[name]=dict(page=1 if i>=9 else i+1,caption='原说明' if i>=9 else '')
            book=root/'book';nine.save(root/'notes.json',notes);nine.ingest(book,src,root/'notes.json');nine.plan(book)
            assets,pages,_=story.state(book);byid={a['id']:a for a in assets}
            # Deliberate poor auto-layout fixture: one print sits in an
            # undersized box, within its legal section. No real user asset.
            album.configure(pages[0],byid)
            slot=next(s for s in pages[0]['slots'] if not s['lead'])
            x,y,w,h=slot['box'];slot['box']=[x,y,min(w,150),min(h,140)]
            nine.save(book/'board_plan.json',pages)
            raw=(book/'board_plan.json').read_bytes();a_raw=(book/'assets.json').read_bytes()
            report,images=visual_qa.scan(book)
            self.assertEqual(report['rendered_pages'],9)
            self.assertEqual(set(images),set(range(1,10)))
            self.assertEqual(raw,(book/'board_plan.json').read_bytes())
            m=report['pages'][0]['metrics']
            self.assertLess(m['min_photo_side'],120)
            self.assertGreater(m['measured_text_count'],0)
            self.assertIn('small' if not m['tiny_photo_ids'] else 'tiny',[f['code'] for f in report['pages'][0]['findings']])
            proposal,old,new,p=visual_qa.preview_fix(book,1)
            self.assertIsNotNone(proposal['mode'],proposal)
            self.assertGreaterEqual(proposal['after']['min_photo_side'],proposal['before']['min_photo_side']+12)
            self.assertEqual(visual_qa._identity(p),visual_qa._identity(pages[0]))
            self.assertEqual(raw,(book/'board_plan.json').read_bytes())
            after,_=visual_qa.apply(book,proposal)
            self.assertEqual(after[1:],pages[1:])
            self.assertEqual(a_raw,(book/'assets.json').read_bytes())
            with self.assertRaisesRegex(ValueError,'草稿已变化'):visual_qa.apply(book,proposal)
            self.assertEqual(photo_edit.undo(book),pages)
            self.assertEqual(raw,(book/'board_plan.json').read_bytes())

    def test_metrics_native_and_album_photographs(self):
        q={'photos':[{'id':'a','pixels':[0,0,100,180],'lead':True},
                     {'id':'b','pixels':[0,0,130,200],'photo_size':[70,150],'lead':False}],
           'coverage':.31,'lead_is_largest':True,'text':[['字',[0,0,25,26],26]],
           'text_quality':[{'role':'caption','size':26,'contrast':2.5}]}
        m=visual_qa.metrics(q)
        self.assertEqual(m['tiny_photo_ids'],['b'])
        self.assertEqual(m['low_contrast_count'],1)
        self.assertEqual(m['small_text_count'],1)
        self.assertEqual({r['code'] for r in visual_qa.findings(m)},{'tiny','space','text_size','contrast'})
        new=dict(m,coverage=.65,small_photo_ids=['a','b','c'])
        self.assertFalse(visual_qa._safe(m,new))


if __name__=='__main__':unittest.main()
