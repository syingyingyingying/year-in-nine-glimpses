"""Check the actual exported image, including the edges of group portraits."""
import unittest
from tempfile import TemporaryDirectory
from pathlib import Path

from PIL import Image, ImageDraw, ImageOps
from nine import ingest, plan, poster, read, save


class EditorialTest(unittest.TestCase):
    def test_timeline_keeps_late_lead_and_every_edge(self):
        with TemporaryDirectory() as folder:
            root = Path(folder)
            album = root / 'input'
            project = root / 'book'
            album.mkdir()
            notes = {}
            for i in range(14):
                name = f'{i:02}.png'
                size = (220, 330) if i in (10, 12) else (450, 300)
                im = Image.new('RGB', size, (17*i, 60, 85))
                ImageDraw.Draw(im).rectangle((0, 0, size[0]-1, size[1]-1), outline='white', width=7)
                im.save(album / name)
                notes[name] = dict(page=i+1 if i<9 else 2, date=f'2024-02-{i+1:02}',
                                   priority=i, caption='照片')
            save(root/'notes.json', notes)
            ingest(project, album, root/'notes.json')
            plan(project)
            assets = {a['id']:a for a in read(project/'assets.json')}
            page = read(project/'board_plan.json')[1]
            canvas, report = poster(project, page, 2, assets)
            self.assertEqual([s['id'] for s in page['slots'] if s['lead']], ['0014'])
            self.assertEqual(page['slots'][0]['id'], '0002')
            self.assertTrue(report['lead_is_largest'])
            for cell in report['photos']:
                x,y,w,h = cell['pixels']
                with Image.open(project/'images'/(cell['id']+'.png')) as original:
                    fit = ImageOps.contain(original, (w,h), Image.Resampling.LANCZOS)
                    expected = original.resize((w,h), Image.Resampling.LANCZOS)
                    self.assertLessEqual(abs(fit.width-w)+abs(fit.height-h), 1)
                    self.assertEqual(expected.tobytes(),canvas.crop((x,y,x+w,y+h)).tobytes())
            page['slots'][0]['box'][1] = page['heading_y']
            with self.assertRaisesRegex(ValueError, 'photo in heading'):
                poster(project, page, 2, assets)
