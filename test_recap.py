from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from PIL import Image,ImageDraw
import nine
import recap


class RecapTest(unittest.TestCase):
    def make(self,root,count):
        src=root/'src';src.mkdir();notes={}
        for i in range(count):
            name=f'{i:02}.png';im=Image.new('RGB',(330,260),((i%6)*42,(i//6)*42,130));ImageDraw.Draw(im).rectangle((i*7,10,i*7+21,210),fill='#f2e7d0');im.save(src/name)
            notes[name]=dict(caption=f'原说明{i}')
            if i==0:notes[name].update(date='2026-06-12',event='一起看海')
            if i==1:notes[name]['date_month']='2026-06'
            if i==2:notes[name].update(date='2026-06-13',event='回到家')
        nine.save(root/'notes.json',notes);book=recap.prepare(root/'book',src,root/'notes.json');return book

    def test_interview_variable_number_and_preserve(self):
        with TemporaryDirectory() as temp:
            b=self.make(Path(temp),5);basis=recap.snapshot(b)[0]
            raw=dict(scope='trip',look='playful',count=3,title='旅行小记',
                 timeline='6月12日：一起看海\n6月13日：回到家\n记得好好生活',
                 highlights='跟朋友聊了很久',reflection='谢谢自己说走就走')
            m,images=recap.preview(b,raw)
            self.assertEqual(m['selected'],5);self.assertEqual(m['page_count'],3)
            self.assertEqual(m['matched_photo_count'],2) # month-only != exact day
            self.assertEqual(m['story']['timeline'],raw['timeline'])
            self.assertEqual(m['pages'][-1]['footer'],'「谢谢自己说走就走」')
            self.assertEqual(set(images),{1,2,3})
            self.assertEqual(recap.snapshot(b)[0],basis)
            out=recap.save(b,m)
            self.assertEqual(sorted(x.name for x in (out/'png').iterdir()),['01.png','02.png','03.png'])
            self.assertEqual(nine.read(out/'private_story.json')['story'],m['story'])
            self.assertFalse((b/'board_plan.json').exists())
            self.assertEqual(recap.snapshot(b)[0],basis)
            single,_=recap.preview(b,dict(raw,count=1))
            self.assertEqual(single['page_count'],1)
            self.assertEqual(single['selected'],5)
            self.assertIn('看海',single['pages'][0]['subtitle'])
            self.assertEqual(single['pages'][0]['footer'],'「谢谢自己说走就走」')
            with self.assertRaisesRegex(ValueError,'最多'):recap.preview(b,dict(raw,count=6))

    def test_existing_nine_plan_untouched_and_ambiguous_date(self):
        with TemporaryDirectory() as temp:
            b=self.make(Path(temp),12);nine.plan(b)
            a=nine.read(b/'assets.json');a[4]['date']='2025-06-12';nine.save(b/'assets.json',a)
            raw=(b/'board_plan.json').read_bytes()
            m,_=recap.preview(b,dict(scope='month',count=2,title='这段日子',
                timeline='6月12日：一起看海\n2026年6月13日：回到家',reflection='继续生活'))
            self.assertEqual(m['matched_photo_count'],1) # no guessed year
            self.assertEqual(m['selected'],12)
            self.assertEqual((b/'board_plan.json').read_bytes(),raw)
            recap.save(b,m);self.assertEqual((b/'board_plan.json').read_bytes(),raw)

    def test_optional_period_preserves_unknown_honestly(self):
        with TemporaryDirectory() as temp:
            b=self.make(Path(temp),5)
            raw=dict(scope='month',count=1,period_start='2026-06-12',period_end='2026-06-12',
                include_undated=False,title='一天的记录',timeline='6月12日：一起看海')
            m,_=recap.preview(b,raw)
            # One exact match plus a month-only overlap, no fabricated day.
            self.assertEqual(m['selected'],2);self.assertEqual(m['range_excluded'],3)
            self.assertEqual(m['matched_photo_count'],1)
            keep,_=recap.preview(b,dict(raw,include_undated=True))
            self.assertEqual(keep['selected'],4);self.assertEqual(keep['undated_kept'],2)

    def test_period_parser(self):
        rows=recap.timeline_entries('3-6月：毕业阶段\n2026-11-28：出发\n第1天：随便讲\n自由文字')
        self.assertEqual(rows[0]['period']['end'],6)
        self.assertEqual(rows[1]['period']['day'],28)
        self.assertIsNone(rows[2]['period']);self.assertIsNone(rows[3]['period'])
        prose=recap.timeline_entries('四月赏花，七月去海边，十月散步，十二月还在开花')
        self.assertEqual([r['period']['start'] for r in prose],[4,7,10,12])
        self.assertTrue(all(r['period']['day'] is None for r in prose))


if __name__=='__main__':unittest.main()
