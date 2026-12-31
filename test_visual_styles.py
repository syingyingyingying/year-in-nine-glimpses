from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from PIL import Image

import nine
import visual_styles
import style_editor
import photo_edit


class StyleTests(unittest.TestCase):
    def test_frame_preserves_all_image_pixels(self):
        im=Image.new('RGB',(203,179),'#346a95')
        for key in visual_styles.FRAMES:
            if key=='native':continue
            pad=visual_styles.PADDING[key]
            layer=visual_styles.frame(im,pad,key,'#ffaa44',2)
            self.assertEqual(layer.crop((pad,pad,pad+im.width,pad+im.height)).convert('RGB').tobytes(),im.tobytes())
            self.assertEqual(layer.size,(im.width+pad*2,im.height+pad*2))

    def test_preview_and_apply_only_selected_page(self):
        with TemporaryDirectory() as t:
            root=Path(t);src=root/'src';src.mkdir();notes={}
            for i in range(19):
                name=f'{i:02}.png'
                Image.new('RGB',(300+(i%2)*80,220+(i%3)*40),(i*11,90,100)).save(src/name)
                notes[name]=dict(page=1 if i<11 else i-9)
            nine.save(root/'notes.json',notes)
            p=root/'book';nine.ingest(p,src,root/'notes.json');nine.plan(p)
            before=nine.read(p/'board_plan.json')
            raw=(p/'board_plan.json').read_bytes()
            a=before[0]['slots'][0]['id']
            m,im,candidate=style_editor.preview(p,dict(page=1,frame='film',font='serif',photo=a))
            self.assertEqual(raw,(p/'board_plan.json').read_bytes())
            self.assertEqual(im.size,(1080,1920));self.assertTrue(m['actual_font'])
            self.assertEqual(candidate['slots'][0]['frame_style'],'film')
            after=style_editor.apply(p,m)
            self.assertEqual(after[1:],before[1:])
            self.assertEqual(photo_edit.assignments(before),photo_edit.assignments(after))
            with self.assertRaisesRegex(ValueError,'草稿已变化'):style_editor.apply(p,m)
            # Sparse page also supports the same controls, with no crop.
            m,_,q=style_editor.preview(p,dict(page=2,frame='stamp',font='sans'))
            self.assertEqual(q['frame_style'],'stamp')
            style_editor.apply(p,m)
            source=Path(nine.font(40,True).path)
            m,_,candidate=style_editor.preview(p,dict(page=2,font='custom',font_file=str(source)))
            self.assertEqual(candidate['title_font_sha'],nine.digest(source.read_bytes()))
            self.assertTrue(m['actual_font'])
            style_editor.apply(p,m)
            with self.assertRaisesRegex(ValueError,'有效'):
                style_editor.preview(p,dict(page=2,font='custom',font_file='missing.ttf'))

if __name__=='__main__':unittest.main()
