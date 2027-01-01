"""Local contextual stickers, collision avoidance, reset, and compact layouts."""
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from PIL import Image
import nine
import stickers
import sticker_editor
import aspect_export


class StickerTests(unittest.TestCase):
    def test_assets_and_no_space(self):
        for i,k in enumerate(stickers.KINDS):
            im=stickers.artwork(k,72,i)
            self.assertEqual(im.size,(72,72))
            self.assertTrue(im.getchannel('A').getbbox())
        report=dict(photos=[dict(pixels=[0,0,1080,1080])],text=[])
        with self.assertRaisesRegex(ValueError,'留白不足'):
            stickers.position(dict(edition=3),report,(1080,1080),dict(kind='heart',anchor='auto',size=48),[])

    def test_preview_apply_remove_and_aspect(self):
        with TemporaryDirectory() as t:
            folder=Path(t);src=folder/'src';src.mkdir();notes={}
            for i in range(10):
                name=f'{i:02}.png'
                Image.new('RGB',(390,250),(20*i,50,110)).save(src/name)
                notes[name]=dict(page=1 if i>=9 else i+1,date='2026-04-01')
            book=folder/'book';nine.save(folder/'n.json',notes)
            nine.ingest(book,src,folder/'n.json');nine.plan(book)
            p=nine.read(book/'board_plan.json');p[0]['style_pack']='airmail';nine.save(book/'board_plan.json',p)
            rootfile=(book/'board_plan.json').read_bytes()
            old=nine.render(book);a=nine.read(old/'qa.json')['pages']
            m,im,q=sticker_editor.preview(book,dict(page=1,action='add',sticker=dict(kind='plane',anchor='ll',size=72)))
            self.assertEqual(rootfile,(book/'board_plan.json').read_bytes())
            new=sticker_editor.apply(book,m)
            self.assertEqual(new[1:],p[1:]);self.assertEqual(new[0]['slots'],p[0]['slots'])
            with self.assertRaisesRegex(ValueError,'草稿已变化'):sticker_editor.apply(book,m)
            out=nine.render(book,auto=True);b=nine.read(out/'qa.json')['pages']
            self.assertEqual([a[f'{i:02}.png']['sha256'] for i in range(2,10)],[b[f'{i:02}.png']['sha256'] for i in range(2,10)])
            self.assertNotEqual(a['01.png']['sha256'],b['01.png']['sha256'])
            rec=b['01.png'];st=rec['stickers'][0]
            for r in stickers.blocked_rects(new[0],rec,(1080,1920)):
                self.assertFalse(stickers.rect_intersects(st['box'],r))
            _,img,r=aspect_export.preview(book,1,'1:1')
            self.assertEqual(img.size,(1080,1080));self.assertEqual(r['stickers'][0]['kind'],'plane')
            m,_,_=sticker_editor.preview(book,dict(page=1,action='remove',index=0))
            restored=sticker_editor.apply(book,m);self.assertEqual(restored,p)
            out=nine.render(book,auto=True)
            self.assertEqual(nine.read(out/'qa.json')['pages']['01.png']['sha256'],a['01.png']['sha256'])


if __name__=='__main__':unittest.main()
