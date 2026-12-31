"""Regression coverage for adaptive dense poster composition."""
import copy
import unittest

import album


class AlbumLayoutTest(unittest.TestCase):
    def page(self, count, style):
        ratios=[(450,300),(300,450),(320,320),(640,360),(240,480)]
        assets={}
        slots=[]
        for i in range(count):
            key=str(i)
            w,h=ratios[i%len(ratios)]
            assets[key]=dict(width=w,height=h,people=i%3==0)
            slots.append(dict(id=key,lead=i==4,caption=''))
        return dict(style=style,slots=slots),assets

    def test_dense_layout_is_deterministic_and_complete(self):
        for count in (8,12,22):
            for style in range(9):
                page,assets=self.page(count,style)
                album.configure(page,assets)
                self.assertEqual([s['id'] for s in page['slots']],list(assets))
                self.assertEqual(sum(s['lead'] for s in page['slots']),1)
                self.assertGreaterEqual(album._predicted(page,assets)[0],56)
                self.assertEqual(sum(b['count'] for b in page['sections']),count)
                rects=[]
                for b in page['sections']:
                    x,y,w,h=b['box']
                    self.assertTrue(32<=x<x+w<=1048 and album.TOP<=y<y+h<=album.END)
                    for bx,by,bw,bh in rects:
                        self.assertTrue(x>=bx+bw or bx>=x+w or y>=by+bh or by>=y+h)
                    rects.append(b['box'])
                    for slot in page['slots'][b['start']:b['start']+b['count']]:
                        u,v,sw,sh=slot['box']
                        self.assertTrue(x<=u<u+sw<=x+w and y<=v<v+sh<=y+h)
                other=copy.deepcopy(page)
                album.rebalance(other,assets)
                self.assertEqual(page,other)

    def test_four_panel_candidate_and_old_recipe(self):
        self.assertIn((2,2),album._section_rows(4,4))
        self.assertEqual(album._section_rows(4,1),[(1,1,1,1)])
        page,assets=self.page(12,4)
        album.configure(page,assets)
        self.assertEqual(len(page['sections']),4)
        old=copy.deepcopy(page)
        old.pop('layout_revision')
        old.pop('layout_recipe')
        album.rebalance(old,assets)
        self.assertTrue(all(b['box'][0]==32 and b['box'][2]==1016 for b in old['sections']))

if __name__=='__main__':
    unittest.main()
