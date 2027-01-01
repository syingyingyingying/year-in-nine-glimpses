"""Grouped story pages preserve all assigned images and actual metadata."""
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from PIL import Image
import nine
import narrative_layout
import aspect_export


class NarrativeLayoutTests(unittest.TestCase):
    def test_four_seasons_and_restore(self):
        with TemporaryDirectory() as tmp:
            root=Path(tmp);src=root/'source';src.mkdir();notes={}
            days=['2026-03-01','2026-01-02','2026-01-03','2026-01-04','2026-01-05','2026-01-06',
                  '2026-01-07','2026-01-08','2026-01-09','2026-06-01','2026-09-01','2026-12-01']
            for i in range(12):
                name=f'{i:02}.png'
                Image.new('RGB',(350,260),(i*19,80,100)).save(src/name)
                notes[name]=dict(page=1 if i>=9 else i+1,date=days[i],caption='照片'+str(i),event='活动'+str(i))
            book=root/'book';nine.save(root/'n.json',notes);nine.ingest(book,src,root/'n.json');nine.plan(book)
            baseline=nine.read(book/'board_plan.json');raw=(book/'board_plan.json').read_bytes()
            before=nine.render(book)
            op=dict(page=1,mode='seasons',hemisphere='north',headline=True)
            m,im,p=narrative_layout.preview(book,op)
            self.assertEqual((book/'board_plan.json').read_bytes(),raw)
            self.assertEqual([g['title'] for g in m['groups']],['春','夏','秋','冬'])
            self.assertEqual(sum(g['count'] for g in m['groups']),4)
            result=narrative_layout.apply(book,m)
            self.assertEqual(result[1:],baseline[1:])
            self.assertEqual({s['id']:s['caption'] for s in p['slots']},{s['id']:s['caption'] for s in baseline[0]['slots']})
            after=nine.render(book,auto=True)
            a=nine.read(before/'qa.json')['pages'];b=nine.read(after/'qa.json')['pages']
            self.assertNotEqual(a['01.png']['sha256'],b['01.png']['sha256'])
            self.assertEqual([a[f'{i:02}.png']['sha256'] for i in range(2,10)],[b[f'{i:02}.png']['sha256'] for i in range(2,10)])
            _,im,q=aspect_export.preview(book,1,'3:4')
            self.assertEqual(im.size,(1080,1440));self.assertEqual(len(q['photos']),4)
            rows=nine.read(book/'assets.json')
            rows[0]['date']='2026-10-01';nine.save(book/'assets.json',rows)
            with self.assertRaisesRegex(ValueError,'分组的.*依据已变化'):nine.render(book)
            # Explicit re-group / remove grouping is possible after correction.
            m,_,_=narrative_layout.preview(book,dict(page=1,mode='ungroup',headline=False))
            restored=narrative_layout.apply(book,m)
            self.assertNotIn('narrative_layout',restored[0])
            self.assertEqual({s['id'] for s in restored[0]['slots']},{s['id'] for s in baseline[0]['slots']})
            nine.render(book,auto=True)


if __name__=='__main__':unittest.main()
