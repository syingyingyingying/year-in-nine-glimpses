"""Personal narrative cards must be grounded and stay current after edits."""
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from PIL import Image
import discoveries
import nine
import aspect_export
import studio


class DiscoveryTest(unittest.TestCase):
    def test_evidence_voice_seasons_and_stale_claim(self):
        with TemporaryDirectory() as tmp:
            folder=Path(tmp);src=folder/'src';src.mkdir()
            # Fictional metadata used solely for deterministic tests.
            days=['2026-01-01','2026-03-10','2026-03-20','2026-06-15','2026-07-20','2026-08-10',
                  '2026-09-07','2026-10-08','2026-12-04','2026-02-01','2026-06-17','2026-13-40']
            events=['团聚','学习','好友聚餐','毕业','旅行','进修','开学','第一次独旅','奖励自己','散步','毕业照','日期未知']
            captions=['和朋友跨年','白天做实验','晚上去聚餐','毕业快乐','旅行途中','开始新阶段','开学啦','第一次独旅','给自己买礼物','在公园散步','和同学拍照','无日期']
            notes={}
            for i in range(12):
                name=f'{i:02}.png'
                Image.new('RGB',(360,300),(i*18,80,120)).save(src/name)
                notes[name]=dict(page=i+1 if i<9 else 1,date=days[i],event=events[i],caption=captions[i],city='示例城市甲' if i<5 else '示例城市乙',
                                 tags=['首次独旅'] if i==7 else ['奖励自己'] if i==8 else [],priority=10 if i==2 else 0)
            book=folder/'book';nine.save(folder/'notes.json',notes);nine.ingest(book,src,folder/'notes.json')
            a=nine.read(book/'assets.json')
            a[1]['visual_annotation']=dict(labels=['study_work'],confidence=.95)
            a[2]['visual_annotation']=dict(labels=['food'],confidence=.95)
            nine.save(book/'assets.json',a);nine.plan(book)
            d=discoveries.build(book,focus='friends');k={c['kind']:c for c in d['cards']}
            self.assertTrue({'archive','places','seasons','month','first','contrast','reward','food','friendship','quote'}<=set(k))
            self.assertEqual(d['cards'][1]['kind'],'friendship')
            self.assertEqual(d['counts']['unknown_dates'],1)
            self.assertEqual([x['photo_count'] for x in d['seasons']],[2,4,2,3])
            self.assertIn('独旅',k['first']['subtitle'])
            self.assertIn('白天做实验',k['contrast']['subtitle'])
            self.assertIn('晚上去聚餐',k['contrast']['subtitle'])
            warm=discoveries.build(book,'warm','south')
            self.assertNotEqual(warm['cards'][0]['title'],d['cards'][0]['title'])
            self.assertEqual([x['photo_count'] for x in warm['seasons']],[2,3,2,4])
            self.assertEqual({x for c in d['cards'] for x in c['evidence_ids']}-{x['id'] for x in a},set())
            raw=(book/'board_plan.json').read_bytes()
            m,im,_=discoveries.preview(book,k['first']['id'],focus='friends')
            self.assertEqual((book/'board_plan.json').read_bytes(),raw)
            pages,i=discoveries.apply(book,m)
            self.assertEqual(pages[i]['insight']['id'],k['first']['id'])
            with self.assertRaisesRegex(ValueError,'草稿已变化'):discoveries.apply(book,m)
            # An unrelated edit doesn't invalidate this exact still-supported claim.
            a[0]['caption']='跨年了！'
            nine.save(book/'assets.json',a)
            discoveries.validate_active(book,pages,a)
            # Removing the source first-experience evidence blocks stale claims.
            a[7]['tags']=[];a[7]['event']='旅行'
            nine.save(book/'assets.json',a)
            with self.assertRaisesRegex(ValueError,'证据已变化'):nine.render(book)
            with self.assertRaisesRegex(ValueError,'证据已变化'):aspect_export.preview(book,i+1,'3:4')
            studio.edit_page(book,i,'手动写的标题','手动写的说明')
            self.assertNotIn('insight',nine.read(book/'board_plan.json')[i])

    def test_no_dates_no_fiction(self):
        with TemporaryDirectory() as t:
            root=Path(t);src=root/'s';src.mkdir()
            for i in range(9):Image.new('RGB',(200,180),(i*24,0,100)).save(src/f'{i}.png')
            book=root/'b';nine.ingest(book,src);nine.plan(book)
            r=discoveries.build(book)
            kinds={c['kind'] for c in r['cards']}
            self.assertFalse(kinds&{'places','seasons','month','first','contrast','reward','food','friendship'})
            self.assertEqual(r['counts']['unknown_dates'],9)
            self.assertNotIn('这一年',r['cards'][0]['title'])


if __name__=='__main__':unittest.main()
