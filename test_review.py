import unittest
from tempfile import TemporaryDirectory
from pathlib import Path
from PIL import Image
import nine,studio,review,photo_insights

class ReviewWorkflow(unittest.TestCase):
    def test_signals(self):
        v=photo_insights.inspect(Image.new('RGB',(800,600),'#df2219'))
        self.assertEqual(v['orientation'],'横图');self.assertEqual(v['tone'],'红')
        self.assertGreater(v['saturation'],.7)
        dark=photo_insights.inspect(Image.new('RGB',(320,500),'black'))
        self.assertEqual(dark['tone'],'低饱和/中性')
        self.assertIn('短边不足400px',dark['flags'])
        self.assertEqual(dark['dark_fraction'],1)
        self.assertNotIn('people',v)

    def test_photo_caption_replan_and_rollback(self):
        with TemporaryDirectory() as td:
            r=Path(td);src=r/'photos';src.mkdir()
            for i in range(30):
                Image.new('RGB',(500+i*3,400),(i*8,60,140)).save(src/f'{i:02}.jpg')
            book=r/'book';pages=studio.prepare_project(book,src)
            asset=pages[2]['slots'][0]['id']
            ai=nine.read(book/'assets.json');original=next(a for a in ai if a['id']==asset)
            img=book/'images'/(asset+'.png');sha=nine.digest(img.read_bytes())
            self.assertTrue(original.get('visual'))
            nine.render(book)
            result=review.apply(book,asset,{'caption':'好久不见'})
            self.assertEqual(result['changed_pages'],[3])
            self.assertFalse(result['replanned'])
            p=nine.read(book/'board_plan.json')
            self.assertEqual(p[:2]+p[3:],pages[:2]+pages[3:])
            self.assertIn('好久不见',[x['caption'] for x in p[2]['slots']])
            nine.render(book,3)
            a=nine.read(book/'v0001/qa.json')['pages'];b=nine.read(book/'v0002/qa.json')['pages']
            self.assertEqual([k for k in a if a[k]['sha256']!=b[k]['sha256']],['03.png'])
            self.assertEqual(nine.digest(img.read_bytes()),sha)
            review.restore(book,result['backup'])
            self.assertEqual(nine.read(book/'board_plan.json'),pages)
            self.assertEqual(nine.read(book/'assets.json'),ai)
            olda=(book/'assets.json').read_bytes();oldp=(book/'board_plan.json').read_bytes()
            with self.assertRaises(ValueError):review.apply(book,asset,{'page':8})
            self.assertEqual((book/'assets.json').read_bytes(),olda)
            self.assertEqual((book/'board_plan.json').read_bytes(),oldp)
            count=review.analyze_existing(book)
            self.assertEqual(len(count),30)
            changed=review.apply(book,asset,{'page':8,'date':'2026-10-22','tags':'美食,聚餐','people':True},True)
            self.assertTrue(changed['replanned'])
            self.assertIn(asset,[s['id'] for s in changed['pages'][7]['slots']])
            self.assertEqual(sum(len(p['slots']) for p in changed['pages']),sum(len(p['slots']) for p in pages))
            self.assertEqual(nine.digest(img.read_bytes()),sha)
            with self.assertRaises(ValueError):review.apply(book,asset,{'date':'2026-02-31'},True)
            with self.assertRaises(ValueError):review.apply(book,asset,{'page':12},True)
            nine.render(book)
