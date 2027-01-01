from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from PIL import Image,ImageDraw
import discoveries
import nine
import photo_edit
import story
import story_replan


class StoryReplanTest(unittest.TestCase):
    def make(self,root):
        src=root/'src';src.mkdir();notes={}
        # Each page contains a mix of unrelated groups. Metadata is fictional.
        for i in range(36):
            name=f'{i:02}.png';n=i//4+1
            im=Image.new('RGB',(330,270),((i%6)*43,(i//6)*43,120))
            ImageDraw.Draw(im).rectangle((i*5,20,i*5+32,250),fill='#eeeedd')
            im.save(src/name)
            notes[name]=dict(page=n,caption=f'测试照片{i:02}',priority=0)
            if i%4==1:notes[name].update(caption='和朋友一起玩',event='朋友相聚')
            if i%4==2:notes[name].update(caption='海边的风',city='示例地点')
            if i%4==3:notes[name].update(caption='给自己买礼物',tags=['奖励自己'])
        book=root/'book';nine.save(root/'notes.json',notes);nine.ingest(book,src,root/'notes.json')
        nine.plan(book);assets=nine.read(book/'assets.json')
        # Preserve one explicit locked and one priority asset on page two.
        p=nine.read(book/'board_plan.json');ids=[s['id'] for s in p[1]['slots'] if not s['lead']]
        for a in assets:
            if a['id']==ids[0]:continue
            a['page']=0
            if a['id']==ids[1]:a['priority']=9
            if int(a['id'])%4==1:a['visual_annotation']=dict(labels=['food'],confidence=.99)
        # Page 9 is a deliberately protected manual footer.
        p[8]['footer']='手工留念';nine.save(book/'board_plan.json',p)
        nine.save(book/'assets.json',assets)
        return book

    def test_swap_apply_integrity_and_undo(self):
        with TemporaryDirectory() as t:
            b=self.make(Path(t));assets,old,basis=story.state(b)
            raw=(b/'board_plan.json').read_bytes();first=(b/'assets.json').read_bytes()
            plan,after=story_replan.propose(b,[2,3,4,5,6,7,8],focus='friends')
            self.assertGreater(plan['moved'],0)
            other,other_pages=story_replan.propose(b,plan['selected'],focus='daily')
            self.assertNotEqual(photo_edit.assignments(after),photo_edit.assignments(other_pages))
            self.assertGreater(other['evidence_score_gain'],0)
            self.assertEqual([len(p['slots']) for p in old],[len(p['slots']) for p in after])
            a=photo_edit.assignments(old);z=photo_edit.assignments(after)
            self.assertEqual(set(a),set(z))
            for row in assets:
                if row['page'] or row['priority'] or old[a[row['id']][0]]['slots'][a[row['id']][1]]['lead']:
                    self.assertEqual(a[row['id']][0],z[row['id']][0])
            self.assertEqual(old[0],after[0]);self.assertEqual(old[8],after[8])
            report,_,ims,pages=story_replan.preview(b,plan['selected'],focus='friends')
            self.assertEqual(raw,(b/'board_plan.json').read_bytes())
            self.assertEqual(set(ims),set(report['plan']['affected']))
            self.assertGreater(report['plan']['moved'],0)
            after=pages
            self.assertEqual(story_replan.apply(b,report)[0],after)
            self.assertEqual(first,(b/'assets.json').read_bytes())
            discoveries.validate_active(b,after,{a['id']:a for a in assets})
            with self.assertRaisesRegex(ValueError,'已变化'):story_replan.apply(b,report)
            self.assertEqual(photo_edit.undo(b),old)
            self.assertEqual(raw,(b/'board_plan.json').read_bytes())
            with self.assertRaisesRegex(ValueError,'手工'):story_replan.propose(b,[2,9])

    def test_no_unsupported_and_no_lock_violation(self):
        with TemporaryDirectory() as t:
            b=self.make(Path(t));a,p,_=story.state(b)
            # All photos explicitly locked; do not invent movable content.
            locations=photo_edit.assignments(p)
            for item in a:item['page']=locations[item['id']][0]+1
            nine.save(b/'assets.json',a)
            with self.assertRaisesRegex(ValueError,'没有可移动'):story_replan.propose(b,[2,3])


if __name__=='__main__':unittest.main()
