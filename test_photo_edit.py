from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

from PIL import Image, ImageDraw
import nine
import photo_edit


class PhotoEditTest(unittest.TestCase):
    def fixture(self,root):
        src=root/'src';src.mkdir()
        notes={}
        for i in range(20):
            name=f'{i:02}.png'
            im=Image.new('RGB',(300+(i%3)*90,260+(i%2)*100),(i*12,90,120))
            ImageDraw.Draw(im).ellipse((8,8,80,80),fill='white')
            im.save(src/name)
            notes[name]={'caption':'照片'+str(i),'priority':i}
        nine.save(root/'notes.json',notes)
        p=root/'book'
        nine.ingest(p,src,root/'notes.json');nine.plan(p)
        return p
    def test_photo_edit_transactions(self):
        with TemporaryDirectory() as t:
            p=self.fixture(Path(t))
            original=(p/'board_plan.json').read_bytes()
            assets=(p/'assets.json').read_bytes()
            before=nine.read(p/'board_plan.json')
            nine.render(p)
            first,second=[i for i,x in enumerate(before) if len(x['slots'])>=2][:2]
            a=before[first]['slots'][0]['id'];b=before[second]['slots'][0]['id']
            op={'action':'swap','photo':a,'other':b}
            manifest,images,after=photo_edit.preview(p,op)
            self.assertEqual(original,(p/'board_plan.json').read_bytes())
            self.assertEqual(set(images),{first+1,second+1})
            self.assertEqual(set(photo_edit.assignments(before)),set(photo_edit.assignments(after)))
            revised=photo_edit.apply(p,manifest)
            self.assertEqual(revised,after)
            for i in range(9):
                if i not in (first,second):self.assertEqual(revised[i],before[i])
            nine.render(p,auto=True)
            self.assertEqual(nine.render(p,auto=True),p/'v0002')
            one=nine.read(p/'v0001/qa.json')['pages'];two=nine.read(p/'v0002/qa.json')['pages']
            self.assertEqual({k for k in one if one[k]['sha256']!=two[k]['sha256']},
                             {f'{i+1:02}.png' for i in (first,second)})
            with self.assertRaisesRegex(ValueError,'草稿已变化'):photo_edit.apply(p,manifest)
            photo_edit.undo(p)
            self.assertEqual(original,(p/'board_plan.json').read_bytes())
            move,_,_=photo_edit.preview(p,{'action':'move','photo':a,'page':second+1})
            photo_edit.apply(p,move);photo_edit.undo(p)
            self.assertEqual(original,(p/'board_plan.json').read_bytes())
            rem,_,_=photo_edit.preview(p,{'action':'remove','photo':a})
            photo_edit.apply(p,rem)
            add,_,_=photo_edit.preview(p,{'action':'add','photo':a,'page':first+1})
            photo_edit.apply(p,add);photo_edit.undo(p)
            # The removed asset remains available, with source metadata untouched.
            self.assertNotIn(a,photo_edit.assignments(nine.read(p/'board_plan.json')))
            cur=nine.read(p/'board_plan.json');other=cur[second]['slots'][0]['id']
            rep,_,_=photo_edit.preview(p,{'action':'replace','photo':other,'other':a})
            photo_edit.apply(p,rep);photo_edit.undo(p)
            cap,_,_=photo_edit.preview(p,{'action':'caption','photo':other,'caption':'新说明'})
            photo_edit.apply(p,cap);photo_edit.undo(p)
            photo_edit.undo(p)
            self.assertEqual(original,(p/'board_plan.json').read_bytes())
            self.assertEqual(assets,(p/'assets.json').read_bytes())
            self.assertEqual(len(list((p/'images').glob('*.png'))),20)
    def test_incremental_import(self):
        with TemporaryDirectory() as t:
            root=Path(t);p=self.fixture(root)
            plan=(p/'board_plan.json').read_bytes()
            source=root/'extra.png'
            im=Image.new('RGB',(200,280),'#cdffb0')
            ImageDraw.Draw(im).rectangle((10,10,180,260),outline='purple',width=20)
            im.save(source)
            duplicate=root/'src'/'00.png'
            unsupported=root/'x.txt';unsupported.write_text('not a photo')
            result=photo_edit.import_photos(p,[source,duplicate,unsupported])
            self.assertEqual(len(result['added']),1)
            self.assertEqual(len(result['skipped']),2)
            self.assertEqual(plan,(p/'board_plan.json').read_bytes())
            new=result['added'][0]
            self.assertNotIn(new,photo_edit.assignments(nine.read(p/'board_plan.json')))
            m,_,_=photo_edit.preview(p,{'action':'add','photo':new,'page':1})
            photo_edit.apply(p,m)
            self.assertIn(new,photo_edit.assignments(nine.read(p/'board_plan.json')))
            self.assertEqual(photo_edit.import_photos(p,[source])['added'],[])
            photo_edit.undo(p)
            self.assertEqual(plan,(p/'board_plan.json').read_bytes())
            self.assertEqual(len(nine.read(p/'assets.json')),21)
            self.assertTrue(source.is_file())

    def test_duplicate_and_empty_rejected(self):
        pages=[dict(slots=[dict(id=str(i),lead=True,caption='')]) for i in range(9)]
        assets={str(i):dict(id=str(i),exclude=False,page=0,group=str(i),hash=str(i),caption='') for i in range(10)}
        with self.assertRaisesRegex(ValueError,'最后一张'):photo_edit._make(pages,assets,{'action':'remove','photo':'0'})
        assets['9']['group']='0'
        with self.assertRaisesRegex(ValueError,'冲突'):photo_edit._make(pages,assets,{'action':'add','photo':'9','page':2})
        assets['1']['page']=2
        with self.assertRaisesRegex(ValueError,'冲突'):photo_edit._make(pages,assets,{'action':'swap','photo':'0','other':'1'})


if __name__=='__main__':unittest.main()
