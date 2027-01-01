from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from PIL import Image,ImageDraw
import aspect_export
import discoveries
import nine
import photo_edit
import story_style


class StoryStyleTest(unittest.TestCase):
    def test_semantic_profiles_render_and_undo(self):
        with TemporaryDirectory() as t:
            root=Path(t);src=root/'source';src.mkdir();notes={}
            for i in range(44):
                name=f'{i:02}.png';n=i//4+1 if i<36 else 5
                im=Image.new('RGB',(340,275),(i%6*42,(i//6)%8*31,120))
                ImageDraw.Draw(im).rectangle((i*5,22,i*5+24,230),fill='#f1eee1')
                im.save(src/name)
                x=dict(page=n,caption=f'示例{i:02}')
                if n==4:x.update(city='示例甲' if i%2 else '示例乙')
                if n==5:x.update(date_month=['2026-03','2026-06','2026-09','2026-12'][i%4])
                if n==6:x.update(event='聚餐' if i%2 else '出游',caption='和朋友一起玩')
                if n==9:x.update(event='第一次露营')
                notes[name]=x
            book=root/'book';nine.save(root/'notes.json',notes);nine.ingest(book,src,root/'notes.json')
            assets=nine.read(book/'assets.json')
            for a in assets:
                if a['page']==8:a['visual_annotation']=dict(labels=['food'],confidence=.95)
            nine.save(book/'assets.json',assets);nine.plan(book)
            pages=nine.read(book/'board_plan.json')
            report=discoveries.build(book);cards={c['kind']:c for c in report['cards']}
            expected={4:('places','airmail'),5:('seasons','season_album'),6:('friendship','memory_wall'),
                      8:('food','menu'),9:('first','quest_log')}
            for n,(kind,_) in expected.items():
                c=cards[kind];p=pages[n-1];p.update(title=c['title'],subtitle=c['subtitle'])
                p['insight']=dict(id=c['id'],source_basis=report['source_basis'],title=c['title'],subtitle=c['subtitle'],
                    evidence_ids=c['evidence_ids'],voice='playful',hemisphere='north',focus='balanced')
            pages[1]['style_pack']='minimal'
            nine.save(book/'board_plan.json',pages)
            raw=(book/'board_plan.json').read_bytes();asset_bytes=(book/'assets.json').read_bytes()
            plan=story_style.recommend(book)
            self.assertIsNone(plan['rows'][1]['pack'])
            for n,(kind,pack) in expected.items():self.assertEqual(plan['rows'][n-1]['pack'],pack)
            m,old,new,candidate=story_style.preview(book,plan,list(expected))
            self.assertEqual(set(m['affected']),set(expected),m['skipped'])
            self.assertEqual((book/'board_plan.json').read_bytes(),raw)
            for n,(kind,pack) in expected.items():
                self.assertEqual(candidate[n-1]['style_pack'],pack)
                self.assertEqual(candidate[n-1]['title'],pages[n-1]['title'])
                self.assertEqual(story_style._identity(candidate[n-1]),story_style._identity(pages[n-1]))
            self.assertEqual([g['title'] for g in m['details']['5']['groups']],['春','夏','秋','冬'])
            self.assertTrue(m['details']['4']['grouped'])
            self.assertEqual(len(m['details']['4']['groups']),2)
            self.assertEqual(story_style.apply(book,m)[0],candidate)
            self.assertEqual((book/'assets.json').read_bytes(),asset_bytes)
            _,im,q=aspect_export.preview(book,5,'3:4')
            self.assertEqual(im.size,(1080,1440));self.assertEqual(len(q['photos']),12)
            with self.assertRaisesRegex(ValueError,'变化'):story_style.apply(book,m)
            self.assertEqual(photo_edit.undo(book),pages)
            self.assertEqual((book/'board_plan.json').read_bytes(),raw)


if __name__=='__main__':unittest.main()
