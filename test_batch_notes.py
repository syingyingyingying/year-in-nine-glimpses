"""Batch real memories, including month precision without inventing a day."""
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from PIL import Image
import batch_notes
import date_info
import discoveries
import nine
import story


class BatchNotesTests(unittest.TestCase):
    def test_month_only_can_ground_story(self):
        with TemporaryDirectory() as t:
            folder=Path(t);src=folder/'source';src.mkdir();notes={}
            for i in range(12):
                name=f'{i:02}.png';Image.new('RGB',(360,260),(19*i,80,100)).save(src/name)
                notes[name]=dict(page=1 if i>=9 else i+1,caption='各自的说明'+str(i))
            notes['00.png'].update(date='2026-01-02',city='已有地点')
            notes['09.png'].update(date_month='2026-03',event='已有事件')
            book=folder/'book';nine.save(folder/'notes.json',notes)
            nine.ingest(book,src,folder/'notes.json');nine.plan(book)
            before=nine.read(book/'assets.json');plan_raw=(book/'board_plan.json').read_bytes()
            op=dict(ids=['0001','0010','0011','0012'],changes=dict(date_month='2026-07',city='示例地点',event='示例旅行',tags='第一次旅行,朋友'),replace=False)
            m,rows=batch_notes.preview(book,op)
            self.assertEqual(m['selected'],4);self.assertEqual(m['changed'],4)
            self.assertTrue(any(x['id']=='0001' and x['field']=='date_month' for x in m['conflicts']))
            self.assertEqual(nine.read(book/'assets.json'),before)
            a,p=batch_notes.apply(book,m)
            self.assertEqual((book/'board_plan.json').read_bytes(),plan_raw)
            self.assertEqual(a[0]['date'],'2026-01-02')
            self.assertEqual(a[0]['city'],'已有地点')
            self.assertEqual(a[9]['date_month'],'2026-03')
            self.assertEqual(a[9]['event'],'已有事件')
            self.assertIsNone(a[10]['date'])
            self.assertEqual(a[10]['date_month'],'2026-07')
            self.assertEqual(a[10]['caption'],before[10]['caption'])
            r=discoveries.build(book)
            self.assertEqual(r['counts']['dated'],1)
            self.assertEqual(r['counts']['month_only'],3)
            self.assertEqual(r['counts']['unknown_dates'],8)
            self.assertEqual([x['photo_count'] for x in r['seasons']],[1,2,0,1])
            with self.assertRaisesRegex(ValueError,'草稿已变化'):batch_notes.apply(book,m)
            op=dict(ids=['0001','0010'],changes=dict(date_month='2026-08'),replace=True)
            m,_=batch_notes.preview(book,op);a,_=batch_notes.apply(book,m)
            self.assertEqual(a[0]['date'],'2026-01-02')
            self.assertEqual(a[9]['date_month'],'2026-08')
            with self.assertRaises(ValueError):date_info.normalize_month('2026-13')


if __name__=='__main__':unittest.main()
