from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from PIL import Image,ImageDraw
import nine
import recap
import recap_interview


class InterviewTest(unittest.TestCase):
    def make(self,root):
        src=root/'src';src.mkdir();notes={}
        for i in range(8):
            name=f'{i:02}.png';im=Image.new('RGB',(340,260),(i*28,100,125));ImageDraw.Draw(im).rectangle((i*8,10,i*8+24,250),fill='#e3eded');im.save(src/name)
            notes[name]=dict(caption='原说明'+str(i))
            if i<2:notes[name]['date_month']='2026-03'
            if i in (2,3):notes[name]['city']='示例地点'
        p=root/'book';nine.save(root/'notes.json',notes);recap.prepare(p,src,root/'notes.json')
        return p
    def test_questions_and_explicit_links(self):
        with TemporaryDirectory() as t:
            p=self.make(Path(t));before=recap.snapshot(p)[0]
            options=recap_interview.prompts(p,dict(scope='year'))
            date=[x for x in options['prompts'] if x['kind']=='time'][0]
            self.assertEqual(date['group_size'],2)
            self.assertIn('2026-03',date['title'])
            self.assertTrue(any(x['kind']=='open' for x in options['prompts']))
            # No date known for selected photos; their association comes from
            # the user, not guessed by image classification.
            raw=dict(scope='free',count=3,title='自己的故事',
                memories=[dict(title='',text='这天和朋友说了很多话',photo_ids=['0005','0006']),
                          dict(title='',text='这是我想留住的小事',photo_ids=['0007','0008'])])
            m,_=recap.preview(p,raw)
            self.assertEqual(m['selected'],8);self.assertEqual(m['owner_link_count'],4)
            self.assertEqual(m['match_basis'],{k:'owner_link' for k in ('0005','0006','0007','0008')})
            self.assertEqual(m['story']['memories'],raw['memories'])
            self.assertEqual(set(k for d in m['details'] for k in d['matched_photo_ids']),{'0005','0006','0007','0008'})
            out=recap.save(p,m)
            self.assertEqual(len(list((out/'png').glob('*.png'))),3);self.assertEqual(recap.snapshot(p)[0],before)
            self.assertEqual(nine.read(out/'private_story.json')['story']['memories'],raw['memories'])
            next_prompt=recap_interview.prompts(p,raw)
            self.assertTrue(all(k not in m['match_basis'] for q in next_prompt['prompts'] for k in q['photo_ids']))
            with self.assertRaisesRegex(ValueError,'只能指定'):
                recap.normalize_input(dict(raw,memories=raw['memories']+[raw['memories'][0]]))
    def test_story_heading_sets_design_before_incidental_word(self):
        self.assertEqual(recap._design('吃得挺好呀｜一场旅行里的小事',[],'auto',[]),'menu')

    def test_all_undated_links_make_two_separate_stories(self):
        with TemporaryDirectory() as t:
            p=self.make(Path(t));rows=nine.read(p/'assets.json')
            for a in rows:a['date']=None;a.pop('date_month',None)
            nine.save(p/'assets.json',rows)
            # Intentionally interleave identifiers, to catch accidental ID-based
            # grouping that ignores the user's explicitly associated memories.
            first=['0008','0006','0004','0002'];second=['0007','0005','0003','0001']
            raw=dict(scope='trip',count=2,memories=[dict(title='前一段',text='走走看看',photo_ids=first),
                dict(title='后一段',text='好好吃饭',photo_ids=second)])
            m,_=recap.preview(p,raw)
            self.assertEqual(m['owner_link_count'],8)
            self.assertEqual([set(d['matched_photo_ids']) for d in m['details']],[set(first),set(second)])
            self.assertEqual([set(s['id'] for s in page['slots']) for page in m['pages']],[set(first),set(second)])
            self.assertEqual(m['pages'][1]['title'],'后一段')
            self.assertEqual(m['pages'][1]['subtitle'],'好好吃饭')

    def test_confirmed_story_drives_cover_style_and_hero(self):
        with TemporaryDirectory() as t:
            p=self.make(Path(t));rows=nine.read(p/'assets.json')
            # The generic travel title and an unrelated favorite must not
            # hide the photo the owner explicitly selected to tell the story.
            for a in rows:
                if a['id']=='0008':a['priority']=100;a['people']=True
            nine.save(p/'assets.json',rows)
            raw=dict(scope='trip',count=1,title='三天旅行手记',
                memories=[dict(title='咖啡时间',text='这里的咖啡意外好喝',photo_ids=['0002'])])
            m,_=recap.preview(p,raw)
            page=m['pages'][0]
            self.assertEqual(page['title'],'三天旅行手记')
            self.assertEqual(page['style_pack'],'menu')
            self.assertIn('主图回忆',page['subtitle'])
            self.assertTrue(m['details'][0]['metrics']['hero_is_largest'])
            self.assertEqual(m['details'][0]['design_basis'],'story')
            self.assertEqual(page['story_hero'],'0002')
            self.assertEqual([s['id'] for s in page['slots'] if s['lead']],['0002'])
            self.assertEqual(m['selected'],8)
            self.assertEqual(m['story']['memories'],raw['memories'])

    def test_unlinked_words_do_not_determine_photo_style(self):
        with TemporaryDirectory() as t:
            p=self.make(Path(t));rows=nine.read(p/'assets.json')
            for a in rows:a['caption']='家人合照'
            nine.save(p/'assets.json',rows)
            m,_=recap.preview(p,dict(scope='trip',count=1,title='旅行手记',
                memories=[dict(title='咖啡时间',text='这里的咖啡意外好喝',photo_ids=[])]))
            self.assertIn('未关联照片',m['pages'][0]['subtitle'])
            self.assertEqual(m['pages'][0]['style_pack'],'memory_wall')
            self.assertEqual(m['details'][0]['design_basis'],'photo_notes')
            self.assertEqual(m['matched_photo_count'],0)

    def test_single_photo_visual_and_repeated_story(self):
        food=dict(visual_annotation=dict(confidence=.9,labels=['food']))
        self.assertEqual(recap._design_choice('',[food],'auto',[]),('menu','visual'))
        ambiguous=dict(visual_annotation=dict(confidence=.9,labels=['food','person']))
        self.assertEqual(recap._design_choice('',[ambiguous],'auto',[]),('scrapbook','fallback'))
        self.assertEqual(recap._design_choice('咖啡',[food],'auto',['menu']),('menu','story'))
        self.assertIsNone(recap._word_design('firstly a friendship'))

    def test_filtered_links_remain_as_words(self):
        with TemporaryDirectory() as t:
            p=self.make(Path(t))
            raw=dict(scope='month',count=1,period_start='2026-03',include_undated=False,
                     memories=[dict(title='自己的话',text='这事我想记住',photo_ids=['0008'])])
            m,_=recap.preview(p,raw)
            self.assertEqual(m['selected'],2);self.assertEqual(m['owner_link_count'],0)
            self.assertEqual(m['missing_memory_ids'],['0008'])
            self.assertEqual(m['story']['memories'][0]['text'],'这事我想记住')
            self.assertEqual(m['matched_photo_count'],0)

if __name__=='__main__':unittest.main()
