"""Real self-contained style bundles, selection, and non-destructive fallback."""
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from PIL import Image
import nine
import pack_editor
import style_packs
import visual_styles
import typography
import aspect_export


class PackTests(unittest.TestCase):
    def test_defaults_and_override(self):
        p=dict(style=0,style_pack='cinema')
        self.assertEqual(visual_styles.frame_choice(p),'film')
        p['frame_style']='white'
        self.assertEqual(visual_styles.frame_choice(p),'white')
        self.assertEqual(visual_styles.frame_choice(p,{'frame_style':'stamp'}),'stamp')
        self.assertEqual(typography.options(p,'title')['color'],style_packs.PACKS['cinema']['palette'][1])
        p['text_styles']={'title':dict(color='#ABCDEF',font='serif')}
        self.assertEqual(typography.options(p,'title')['color'],'#ABCDEF')
        self.assertEqual(typography.options(p,'title')['font'],'serif')
        self.assertEqual(typography.options(p,'title')['align'],'center')

    def test_preview_apply_restore_and_ratios(self):
        with TemporaryDirectory() as t:
            root=Path(t);src=root/'src';src.mkdir();notes={}
            for i in range(12):
                name=f'{i:02}.png'
                Image.new('RGB',(350,260),(i*19,80,100)).save(src/name)
                notes[name]=dict(page=i+1 if i<9 else 1,caption='晴天' if i>8 else '',date='2026-03-01')
            nine.save(root/'n.json',notes);book=root/'book'
            nine.ingest(book,src,root/'n.json');nine.plan(book)
            p=nine.read(book/'board_plan.json');p[0]['slots'][0]['frame_style']='fine'
            nine.save(book/'board_plan.json',p);raw=(book/'board_plan.json').read_bytes()
            old=nine.render(book);m,images=pack_editor.compare(book,0)
            self.assertEqual(raw,(book/'board_plan.json').read_bytes())
            self.assertIn('minimal',images);self.assertIn('cinema',images)
            self.assertGreaterEqual(len(images),5)
            changed=pack_editor.apply(book,m,'cinema')
            self.assertEqual(changed[1:],p[1:]);self.assertEqual(changed[0]['slots'],p[0]['slots'])
            self.assertEqual(changed[0]['style_pack'],'cinema')
            with self.assertRaisesRegex(ValueError,'草稿已变化'):pack_editor.apply(book,m,'minimal')
            out=nine.render(book,auto=True);a=nine.read(old/'qa.json')['pages'];b=nine.read(out/'qa.json')['pages']
            self.assertNotEqual(a['01.png']['sha256'],b['01.png']['sha256'])
            self.assertEqual([a[f'{i:02}.png']['sha256'] for i in range(2,10)],[b[f'{i:02}.png']['sha256'] for i in range(2,10)])
            _,im,q=aspect_export.preview(book,1,'1:1');self.assertEqual(im.size,(1080,1080));self.assertEqual(len(q['photos']),4)
            self.assertEqual(q['photos'][0]['border'],visual_styles.PADDING['fine'])
            m,_=pack_editor.compare(book,0);p2=pack_editor.apply(book,m,'native')
            self.assertEqual(p2,p)


if __name__=='__main__':unittest.main()
