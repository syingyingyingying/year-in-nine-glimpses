"""Independent font roles, alignment, preview/revert and multi-aspect checks."""
import unittest
from tempfile import TemporaryDirectory
from pathlib import Path
from PIL import Image
import nine
import type_editor
import typography
import aspect_export


class TypeTest(unittest.TestCase):
    def test_roles_and_compatibility(self):
        with TemporaryDirectory() as tmp:
            root=Path(tmp);src=root/'input';src.mkdir();notes={}
            for i in range(11):
                name=f'{i:02}.png'
                Image.new('RGB',(360,240),(20*i,55,120)).save(src/name)
                notes[name]=dict(page=i+1 if i<9 else 1,caption='好天气' if i>=9 else '',date='2026-03-01')
            nine.save(root/'notes.json',notes)
            book=root/'book';nine.ingest(book,src,root/'notes.json');nine.plan(book)
            raw=(book/'board_plan.json').read_bytes()
            old=nine.render(book);before=nine.read(old/'qa.json')['pages']
            spec=dict(font='serif',color='#6E202D',size_pct=95,align='center')
            op=dict(page=1,role='title',spec=spec)
            m,im,p=type_editor.preview(book,op)
            self.assertEqual(raw,(book/'board_plan.json').read_bytes())
            self.assertEqual(m['actual'][0]['color'],spec['color'])
            self.assertEqual(m['actual'][0]['align'],'center')
            self.assertTrue(m['actual'][0]['actual_font'])
            pages=type_editor.apply(book,m)
            self.assertEqual(pages[1:],nine.read(old/'board_plan.json')[1:])
            self.assertEqual(pages[0]['slots'],nine.read(old/'board_plan.json')[0]['slots'])
            with self.assertRaisesRegex(ValueError,'草稿已变化'):type_editor.apply(book,m)
            custom=str(Path(nine.font(32).path).resolve())
            for role,s in [('subtitle',dict(font='custom',font_file=custom,color='#145C63',align='right',size_pct=95)),
                           ('caption',dict(font='sans',color='#72384B',align='center',size_pct=100)),
                           ('label',dict(font='serif',color='#274C66',align='left',size_pct=90))]:
                m,_,_=type_editor.preview(book,dict(page=1,role=role,spec=s))
                self.assertTrue(m['actual'])
                pages=type_editor.apply(book,m)
            self.assertEqual(set(pages[0]['text_styles']),{'title','subtitle','caption','label'})
            out=nine.render(book,auto=True)
            q=nine.read(out/'qa.json')['pages']
            self.assertNotEqual(before['01.png']['sha256'],q['01.png']['sha256'])
            self.assertEqual([before[f'{i:02}.png']['sha256'] for i in range(2,10)],[q[f'{i:02}.png']['sha256'] for i in range(2,10)])
            self.assertEqual({r['role'] for r in q['01.png']['typography']},{'title','subtitle','caption','label'})
            _,im,rep=aspect_export.preview(book,1,'3:4')
            self.assertEqual(im.size,(1080,1440));self.assertTrue(any(r['role']=='caption' for r in rep['typography']))
            style=dict(font='default',color='#FFFF00',align='center',size_pct=135)
            m,_,_=type_editor.preview(book,dict(page=1,role='title',spec=style))
            self.assertTrue(m['warnings'])
            with self.assertRaises(ValueError):type_editor.preview(book,dict(page=1,role='title',spec={'color':'wrong'}))
            for role in ('title','subtitle','caption','label'):
                m,_,_=type_editor.preview(book,dict(page=1,role=role,spec=None))
                type_editor.apply(book,m)
            current=nine.render(book,auto=True)
            self.assertEqual(nine.read(current/'qa.json')['pages']['01.png']['sha256'],before['01.png']['sha256'])


if __name__=='__main__':unittest.main()
