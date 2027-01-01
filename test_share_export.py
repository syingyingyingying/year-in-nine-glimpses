"""Share only verified posters, never source photos or project metadata."""
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
import zipfile
from PIL import Image,PngImagePlugin
import nine
import share_export


class ShareTest(unittest.TestCase):
    def test_variants_and_metadata(self):
        with TemporaryDirectory() as t:
            project=Path(t)/'book';p=project/'ratios'/'1x1'/'v0001';(p/'png').mkdir(parents=True)
            (project/'assets.json').write_text('PRIVATE data should never be shared')
            (p/'board_plan.json').write_text('PRIVATE draft')
            report={}
            for i in range(1,10):
                name=f'{i:02}.png';f=p/'png'/name
                Image.new('RGB',(1080,1080),(i*11,100,80)).save(f)
                report[name]={'sha256':nine.digest(f.read_bytes())}
            nine.save(p/'qa.json',dict(size=[1080,1080],ratio='1:1',pages=report))
            version='ratios/1x1/v0001'
            self.assertEqual(share_export.available(project)[0]['path'],version)
            m,im=share_export.preview(project,version)
            self.assertEqual(im.size,(810,810))
            out=share_export.export(project,version,'png',True,m['basis'])
            self.assertEqual({f.name for f in out.iterdir()},{'images','YING_9_images.zip'})
            with zipfile.ZipFile(out/'YING_9_images.zip') as z:
                self.assertEqual(z.namelist(),share_export.NAMES)
                self.assertEqual(z.read('01.png'),(p/'png'/'01.png').read_bytes())
            jpg=share_export.export(project,version,'jpg',True,m['basis'])
            self.assertNotEqual(out,jpg)
            with zipfile.ZipFile(jpg/'YING_9_images.zip') as z:
                self.assertEqual(z.namelist(),[f'{i:02}.jpg' for i in range(1,10)])
            with Image.open(jpg/'images'/'01.jpg') as im:
                self.assertEqual(im.size,(1080,1080))
                self.assertFalse(im.getexif())
            with self.assertRaises(ValueError):share_export.export(project,'../../other','png')
            f=p/'png'/'02.png';meta=PngImagePlugin.PngInfo();meta.add_text('secret','test metadata')
            Image.new('RGB',(1080,1080),'cyan').save(f,pnginfo=meta)
            report['02.png']['sha256']=nine.digest(f.read_bytes())
            nine.save(p/'qa.json',dict(size=[1080,1080],ratio='1:1',pages=report))
            with self.assertRaisesRegex(ValueError,'元数据'):
                share_export.export(project,version,'jpg')
            self.assertEqual(len(list((project/'share'/'1x1'/'v0001').glob('v*'))),2)
            # Invalid bytes detected by hash before PIL opens them.
            f.write_bytes(b'not a poster')
            with self.assertRaisesRegex(ValueError,'已被修改'):
                share_export.preview(project,version)


if __name__=='__main__':unittest.main()
