"""Real multi-aspect export, original plan and old versions remain unchanged."""
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from PIL import Image
import nine
import album
import aspect_export


class AspectExportTest(unittest.TestCase):
    def test_independent_export_and_integrity(self):
        with TemporaryDirectory() as tmp:
            base=Path(tmp);src=base/'source';src.mkdir();notes={}
            for i in range(21):
                name=f'{i:02}.png'
                wh=[(400,260),(260,400),(300,300)][i%3]
                Image.new('RGB',wh,(11*i,70,100)).save(src/name)
                notes[name]=dict(page=1 if i<13 else i-11,date='2026-03-01',caption='照片'+str(i))
            nine.save(base/'notes.json',notes)
            root=base/'book';nine.ingest(root,src,base/'notes.json');nine.plan(root)
            pages=nine.read(root/'board_plan.json')
            pages[0]['frame_style']='stamp';pages[0]['title_font']='serif'
            pages[0]['sections'][0].update(title='第一组',note='相聚')
            pages[0]['footer']='明年见'
            pages[1]['credit']='摄影记录';pages[1]['note']={'text':'小心愿','box':[32,32,250,35]}
            # Preserve old master; note may be incompatible with old layout.
            nine.save(root/'board_plan.json',pages)
            originals={n:(root/n).read_bytes() for n in ('board_plan.json','assets.json')}
            old=root/'v0001';old.mkdir();(old/'keep.txt').write_text('previous export')
            basis,image,report=aspect_export.preview(root,1,'3:4')
            self.assertEqual(image.size,(1080,1440))
            self.assertIn('第一组',[t[0] for t in report['text']])
            self.assertIn('明年见',[t[0] for t in report['text']])
            out=aspect_export.export(root,'3:4',basis)
            data=nine.read(out/'qa.json')['pages']
            self.assertEqual(len(data),9)
            self.assertEqual(data['01.png']['photos'],report['photos'])
            self.assertIn('摄影记录',[t[0] for t in data['02.png']['text']])
            self.assertIn('小心愿',[t[0] for t in data['02.png']['text']])
            for i,p in enumerate(pages,1):
                rec=data[f'{i:02}.png']
                self.assertEqual([s['id'] for s in p['slots']],[r['id'] for r in rec['photos']])
                with Image.open(out/'png'/f'{i:02}.png') as im:self.assertEqual(im.size,(1080,1440))
                for r in rec['photos']:
                    x,y,w,h=r['pixels'];ow,oh=r['original_size'];pw,ph=r['photo_size']
                    self.assertTrue(0<=x<x+w<=1080 and 0<=y<y+h<=1440)
                    self.assertLessEqual(abs(pw/ow-ph/oh),1/ow+1/oh)
            for ratio,h in [('4:5',1350),('1:1',1080)]:
                _,im,rec=aspect_export.preview(root,2,ratio)
                self.assertEqual(im.size,(1080,h));self.assertEqual(len(rec['photos']),1)
            self.assertTrue((old/'keep.txt').exists())
            for name,raw in originals.items():self.assertEqual((root/name).read_bytes(),raw)
            pages[-1]['title']='已改';nine.save(root/'board_plan.json',pages)
            with self.assertRaisesRegex(ValueError,'草稿已变化'):
                aspect_export.export(root,'3:4',basis)
            pages[1]['slots'][0]=pages[0]['slots'][0]
            nine.save(root/'board_plan.json',pages)
            with self.assertRaisesRegex(ValueError,'blocked or duplicate'):
                aspect_export.export(root,'1:1')
            self.assertFalse((root/'ratios'/'1x1').exists())

    def test_dense_failure_does_not_drop_photos(self):
        # Explicitly ask too much of a square page: very narrow portraits
        # plus a long footer should fail rather than drop or stretch them.
        p=dict(style=1,slots=[],title='测试',subtitle='',bg='#fff8e8',ink='#243f39',accent='#a84332')
        assets={}
        for k in range(8):
            key=str(k);assets[key]=dict(width=40,height=3000)
            p['slots'].append(dict(id=key,caption='',lead=k==0))
        before=repr(p)
        with self.assertRaises(ValueError):aspect_export.candidates(p,assets,1080)
        self.assertEqual(repr(p),before)


if __name__=='__main__':unittest.main()
