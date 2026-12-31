import unittest
from tempfile import TemporaryDirectory
from nine import (Path,Image,zipfile,ingest,plan,read,save,render,digest,protect,poster)

class Workflow(unittest.TestCase):
    def test_album(self):
        with TemporaryDirectory() as temp:
            folder=Path(temp)
            root=folder/'private'
            archive=folder/'album.zip'
            with zipfile.ZipFile(archive,'w') as z:
                for i in range(13):
                    im=Image.new('RGB',(300,200),(i*18,55,123))
                    exif=Image.Exif()
                    exif[274]=6
                    exif[36867]='2025:02:12 08:44:10'
                    im.save(folder/'a.jpg',exif=exif)
                    z.write(folder/'a.jpg',f'{i:02}.jpg')
                z.write(folder/'a.jpg','repeat.jpg')
                z.writestr('bad.jpg',b'abc')
            before=digest(archive.read_bytes())
            ingest(root,archive)
            assets=read(root/'assets.json')
            self.assertEqual(len(read(root/'errors.json')),1)
            self.assertEqual(assets[0]['width'],200)
            self.assertTrue(assets[0]['date'].startswith('2025'))
            self.assertEqual(assets[-1]['group'],assets[-2]['group'])
            assets[0]['exclude']=True
            assets[1]['redact']=[[0,0,100,100]]
            save(root/'assets.json',assets)
            plan(root)
            pages=read(root/'board_plan.json')
            ids=[s['id'] for p in pages for s in p['slots']]
            self.assertEqual(len(ids),12)
            self.assertNotIn('0001',ids)
            render(root)
            render(root)
            def hashes(i):
                return [p['sha256'] for p in read(root/f'v{i:04}/qa.json')['pages'].values()]
            self.assertEqual(hashes(1),hashes(2))
            pages[3]['title']='改稿'
            save(root/'board_plan.json',pages)
            render(root,4)
            self.assertEqual([i for i,(a,b) in enumerate(zip(hashes(2),hashes(3)),1) if a!=b],[4])
            self.assertEqual(read(root/'v0003/qa.json')['pages']['04.png']['text'][1][0],'改稿')
            self.assertEqual(before,digest(archive.read_bytes()))
            pages[1]['slots'][0]=pages[0]['slots'][0]
            save(root/'board_plan.json',pages)
            with self.assertRaises(ValueError):
                render(root)
            pages[0]['title']='太长'*50
            with self.assertRaises(ValueError):
                poster(root,pages[0],1,{})
            pages[0]['title']=chr(0x378)
            with self.assertRaises(ValueError):
                poster(root,pages[0],1,{})

    def test_zip_and_mask(self):
        with TemporaryDirectory() as t:
            folder=Path(t)
            with zipfile.ZipFile(folder/'a.zip','w') as z:
                z.writestr('../escape.png',b'x')
            with self.assertRaises(ValueError):
                ingest(folder/'project',folder/'a.zip')
            im=Image.new('RGB',(120,120),'red')
            im.paste('black',(0,0,50,50))
            protect(im,[[0,0,100,100]])
            self.assertEqual(len(im.crop((0,0,100,100)).getcolors()),1)
            self.assertEqual(im.getpixel((105,105)),(255,0,0))
