from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from PIL import Image
import discoveries
import nine
import report_planner


class ReportPlannerTest(unittest.TestCase):
    def test_supported_distinct_views_preview_and_apply(self):
        with TemporaryDirectory() as temp:
            root=Path(temp);src=root/'src';src.mkdir();notes={}
            # Fictional records for nine deliberately assigned pages.
            for i in range(18):
                name=f'{i:02}.png'
                Image.new('RGB',(290,250),(i*12,40,130)).save(src/name)
                n=i//2+1
                notes[name]=dict(page=n,date_month=f'2026-{(i%12)+1:02}',
                    city='示例城市甲' if n==4 else '',event='首次露营' if n==9 else '',
                    caption='和朋友一起吃饭' if n==6 else '给自己买礼物' if n==8 else '',
                    tags=['奖励自己'] if n==8 else [])
            # Explicit month-only format is authored into the ingested records.
            book=root/'book';nine.save(root/'notes.json',notes);nine.ingest(book,src,root/'notes.json')
            assets=nine.read(book/'assets.json')
            for i,a in enumerate(assets):
                a['date_month']=f'2026-{(i%12)+1:02}'
                if a['page']==8:a['visual_annotation']=dict(labels=['food'],confidence=.95)
            nine.save(book/'assets.json',assets);nine.plan(book)
            raw=(book/'board_plan.json').read_bytes()
            plan=report_planner.propose(book,focus='friends')
            self.assertEqual(len(plan['rows']),9);self.assertEqual(plan['photo_count'],18)
            matched=[r for r in plan['rows'] if r['proposal']]
            self.assertEqual(len(matched),len({r['kind'] for r in matched}))
            self.assertEqual(plan['rows'][0]['kind'],'archive')
            self.assertGreaterEqual(len(matched),6)
            for r in matched:self.assertTrue(r['local_ids'])
            self.assertEqual(report_planner.propose(book,focus='friends'),plan)
            sel=[r['page'] for r in matched[:2]]
            m,imgs,new=report_planner.preview(book,plan,sel)
            self.assertEqual(set(imgs),set(sel))
            self.assertEqual(raw,(book/'board_plan.json').read_bytes())
            old=nine.read(book/'board_plan.json')
            self.assertEqual([p['slots'] for p in old],[p['slots'] for p in new])
            for i in range(9):
                if i+1 not in sel:self.assertEqual(old[i],new[i])
            pages,_=report_planner.apply(book,m)
            self.assertEqual(pages,new)
            discoveries.validate_active(book,pages,assets)
            with self.assertRaisesRegex(ValueError,'已变化'):report_planner.apply(book,m)
            self.assertTrue(any(book.glob('draft-*.json')))

    def test_sparse_data_never_invents_story(self):
        with TemporaryDirectory() as temp:
            root=Path(temp);src=root/'src';src.mkdir()
            for i in range(9):Image.new('RGB',(200,180),(i*24,33,44)).save(src/f'{i}.png')
            book=root/'book';nine.ingest(book,src);nine.plan(book)
            p=report_planner.propose(book,focus='growth')
            kinds={r['kind'] for r in p['rows'] if r['proposal']}
            self.assertLessEqual(kinds,{'archive','color'})
            self.assertEqual(len(p['rows']),9)


if __name__=='__main__':unittest.main()
