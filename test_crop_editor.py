"""Explicit crop, original pixel safety, reflow and multi-aspect regression."""
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

from PIL import Image,ImageDraw
import aspect_export
import crop_editor
import nine
import photo_crop


class CropTest(unittest.TestCase):
    def test_coordinate_validation(self):
        a={'width':600,'height':400}
        self.assertEqual(photo_crop.drag_to_box((50,25),(250,175),(300,200),(600,400)),[100,50,500,350])
        self.assertEqual(photo_crop.drag_to_box((400,300),(-20,-10),(300,200),(600,400)),[0,0,600,400])
        self.assertIsNone(photo_crop.validate(a,[0,0,600,400]))
        for invalid in ([-1,0,100,100],[10,10,5,50],[0,0,10,20],[0,0,601,400],[True,0,600,400],[0.5,0,600,400]):
            with self.assertRaises(ValueError):photo_crop.validate(a,invalid)

    def test_crop_preview_apply_reset(self):
        with TemporaryDirectory() as tmp:
            root=Path(tmp);src=root/'input';src.mkdir();notes={}
            for i in range(9):
                name=f'{i:02}.png'
                im=Image.new('RGB',(420,280),(20*i,80,100))
                d=ImageDraw.Draw(im);d.rectangle((60,40,320,240),fill=(230,80,i*7))
                d.rectangle((100,80,199,179),fill=(i*10,20,200))
                d.rectangle((110,90,130,140),fill='white')
                im.save(src/name);notes[name]=dict(page=i+1,date='2026-05-01',priority=10,
                    redact=[[100,80,200,180]] if i==0 else [])
            nine.save(root/'notes.json',notes)
            book=root/'book';nine.ingest(book,src,root/'notes.json');nine.plan(book)
            original_assets=(book/'assets.json').read_bytes();original_plan=(book/'board_plan.json').read_bytes()
            a0=nine.read(book/'assets.json')[0];source=book/'images'/(a0['id']+'.png')
            raw=source.read_bytes()
            old=nine.render(book);original_hashes={n:r['sha256'] for n,r in nine.read(old/'qa.json')['pages'].items()}
            op=dict(page=1,photo=a0['id'],box=[60,40,320,240])
            m,im,pages,assets=crop_editor.preview(book,op)
            self.assertEqual((book/'assets.json').read_bytes(),original_assets)
            self.assertEqual((book/'board_plan.json').read_bytes(),original_plan)
            p,rows=crop_editor.apply(book,m)
            self.assertEqual(p[1:],nine.read(old/'board_plan.json')[1:])
            self.assertEqual(rows[0]['crop_box'],op['box'])
            self.assertEqual(source.read_bytes(),raw)
            cur={a['id']:a for a in rows}
            canvas,q=nine.poster(book,p[0],1,cur)
            r=q['photos'][0];self.assertEqual(r['source_size'],[420,280]);self.assertEqual(r['crop_box'],op['box'])
            x,y,w,h=r['pixels']
            with Image.open(source) as original:
                expected=nine.protect(original.convert('RGB'),a0['redact']).crop(op['box']).resize((w,h),Image.Resampling.LANCZOS)
                self.assertEqual(canvas.crop((x,y,x+w,y+h)).tobytes(),expected.tobytes())
            v=nine.render(book,auto=True);hashes={n:r['sha256'] for n,r in nine.read(v/'qa.json')['pages'].items()}
            self.assertNotEqual(hashes['01.png'],original_hashes['01.png'])
            self.assertEqual([hashes[f'{i:02}.png'] for i in range(2,10)],[original_hashes[f'{i:02}.png'] for i in range(2,10)])
            _,alt,report=aspect_export.preview(book,1,'1:1')
            self.assertEqual(alt.size,(1080,1080));self.assertEqual(report['photos'][0]['crop_box'],op['box'])
            # Replanning preserves asset-level crop, unlike per-slot decorations.
            self.assertEqual(nine.build_plan(rows)[0]['slots'][0]['id'],a0['id'])
            with self.assertRaisesRegex(ValueError,'草稿已变化'):crop_editor.apply(book,m)
            m,_,_,_=crop_editor.preview(book,dict(page=1,photo=a0['id'],box=None))
            p,rows=crop_editor.apply(book,m)
            self.assertNotIn('crop_box',rows[0])
            self.assertEqual(source.read_bytes(),raw)
            restored=nine.render(book,auto=True)
            self.assertEqual(nine.read(restored/'qa.json')['pages']['01.png']['sha256'],original_hashes['01.png'])


if __name__=='__main__':unittest.main()
