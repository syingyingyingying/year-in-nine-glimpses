from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from PIL import Image
import nine
import studio
import workbench


class WorkbenchTest(unittest.TestCase):
    def test_actual_versions_and_freshness(self):
        with TemporaryDirectory() as t:
            root=Path(t);src=root/'src';src.mkdir();notes={}
            for i in range(12):
                name=f'{i:02}.png';Image.new('RGB',(330,260),(i*20,80,130)).save(src/name)
                notes[name]=dict(page=i+1 if i<9 else 1,date_month='2026-03' if i==0 else '',exclude=i==11)
            book=root/'book';nine.save(root/'notes.json',notes);nine.ingest(book,src,root/'notes.json');nine.plan(book)
            r=workbench.inspect(book)
            self.assertEqual(r['imported'],12);self.assertEqual(r['selected'],11)
            self.assertEqual(r['month_only'],1);self.assertEqual(r['unknown_month'],10)
            self.assertTrue(r['ready_to_preview']);self.assertEqual(r['versions'][0]['status'],'missing')
            v=nine.render(book)
            r=workbench.inspect(book)
            self.assertEqual(r['versions'][0]['status'],'current')
            self.assertTrue(r['versions'][0]['verified']);self.assertEqual(r['next_step'],'share')
            a=nine.read(book/'assets.json')
            next(x for x in a if x['exclude'])['caption']='未选图片说明'
            nine.save(book/'assets.json',a)
            self.assertEqual(workbench.export_state(book,v.name),'current')
            studio.edit_page(book,1,'改过的标题','改过的副标题')
            r=workbench.inspect(book)
            self.assertEqual(r['versions'][0]['status'],'stale')
            self.assertTrue(r['versions'][0]['verified'])
            self.assertNotEqual(r['next_step'],'share')
            v2=nine.render(book,auto=True)
            self.assertEqual(workbench.export_state(book,v2.name),'current')
            p=v2/'png'/'01.png';p.write_bytes(b'broken')
            r=workbench.inspect(book)
            self.assertEqual(r['versions'][0]['status'],'invalid');self.assertFalse(r['versions'][0]['verified'])
            self.assertNotEqual(r['next_step'],'share')
            src_image=book/'images'/(nine.read(book/'board_plan.json')[0]['slots'][0]['id']+'.png')
            src_image.rename(src_image.with_suffix('.missing'))
            r=workbench.inspect(book)
            self.assertFalse(r['ready_to_preview']);self.assertEqual(r['next_step'],'repair')


if __name__=='__main__':unittest.main()
