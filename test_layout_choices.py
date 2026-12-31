"""Test the comparison/apply entry points with synthetic photos."""
import copy
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

from PIL import Image, ImageDraw

import layout_choices
import nine


class LayoutChoicesTest(unittest.TestCase):
    def fixture(self,root):
        source=root/'source'; source.mkdir()
        project=root/'project'
        notes={}
        for i in range(20):
            name=f'{i:02}.png'
            im=Image.new('RGB',[(260,360),(390,260),(320,320)][i%3],(i*11,70,100))
            ImageDraw.Draw(im).rectangle((2,2,im.width-3,im.height-3),outline='white',width=5)
            im.save(source/name)
            notes[name]={'page':1 if i<12 else i-10,'priority':i,'caption':'图'+str(i),'people':i%3==0}
        nine.save(root/'notes.json',notes)
        nine.ingest(project,source,root/'notes.json')
        nine.plan(project)
        return project

    def test_compare_apply_preserves_other_pages_and_rejects_stale_choices(self):
        with TemporaryDirectory() as t:
            root=Path(t);project=self.fixture(root)
            original=(project/'board_plan.json').read_bytes()
            assets=(project/'assets.json').read_bytes()
            pages=nine.read(project/'board_plan.json')
            manifest,images=layout_choices.compare(project,0)
            self.assertEqual(original,(project/'board_plan.json').read_bytes())
            self.assertEqual(assets,(project/'assets.json').read_bytes())
            self.assertGreaterEqual(len(images),2)
            self.assertEqual(len(images),len({nine.digest(im.tobytes()) for im in images.values()}))
            selected=next(k for k in images if k!='current')
            for choice in manifest['choices'].values():
                self.assertEqual(layout_choices.photo_identity(choice['page']),layout_choices.photo_identity(pages[0]))
            altered=copy.deepcopy(manifest);altered['choices'][selected]['page']['title']='不应应用'
            with self.assertRaisesRegex(ValueError,'不一致'):
                layout_choices.apply(project,altered,selected)
            self.assertEqual(original,(project/'board_plan.json').read_bytes())
            revised=layout_choices.apply(project,manifest,selected)
            self.assertEqual(revised[1:],pages[1:])
            self.assertEqual(revised[0],manifest['choices'][selected]['page'])
            self.assertEqual(assets,(project/'assets.json').read_bytes())
            self.assertIn(original,[p.read_bytes() for p in project.glob('draft-*.json')])
            with self.assertRaisesRegex(ValueError,'草稿已变化'):
                layout_choices.apply(project,manifest,selected)

    def test_manual_note_not_discarded(self):
        p={'note':{'text':'自定义注释'},'slots':[{},{}]}
        with self.assertRaisesRegex(ValueError,'保留原版式'):
            layout_choices._layout(p,{},'gallery')


if __name__=='__main__':
    unittest.main()
