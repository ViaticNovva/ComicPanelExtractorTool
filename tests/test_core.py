import unittest,io,zipfile,tempfile
from pathlib import Path
from PIL import Image,ImageDraw
from core import load_cbz,detect,export

class Tests(unittest.TestCase):
    def sample(self):
        im=Image.new('RGB',(800,1000),'white')
        d=ImageDraw.Draw(im)
        d.rectangle((40,50,365,450),outline='black',width=10)
        d.rectangle((435,50,760,450),outline='black',width=10)
        return im

    def test_detect(self):
        self.assertGreaterEqual(len(detect(self.sample())),2)

    def test_cbz_and_export(self):
        with tempfile.TemporaryDirectory() as tmp:
            src=Path(tmp)/'Comic 01.cbz'
            b=io.BytesIO()
            self.sample().save(b,'PNG')
            with zipfile.ZipFile(src,'w') as z:
                z.writestr('page1.png',b.getvalue())
            pages=load_cbz(src)
            self.assertEqual(len(pages),1)
            dst=Path(tmp)/'Comic 01.zip'
            n=export(pages,dst,'both','JPEG',90,self.sample(),0,5)
            with zipfile.ZipFile(dst) as z:
                names=z.namelist()
                self.assertTrue(any(x.startswith('full_pages/') for x in names))
                self.assertTrue(any(x.startswith('panels/') for x in names))
                self.assertTrue(any(x.startswith('character_matches/') for x in names))
                self.assertGreater(n,2)

class ManualBoxesTests(unittest.TestCase):
    def test_custom_box_used_in_export(self):
        with tempfile.TemporaryDirectory() as d:
            im=Image.new('RGB',(300,400),'white')
            target=Path(d)/'edited.zip'
            export([('page',im)],target,'panels','PNG',boxes_by_page=[[[10,20,110,220]]])
            with zipfile.ZipFile(target) as z:
                name=z.namelist()[0]
                self.assertEqual(Image.open(z.open(name)).size,(100,200))

class LargerBookTests(unittest.TestCase):
    def test_more_than_sixty_pages(self):
        with tempfile.TemporaryDirectory() as d:
            im=Image.new('RGB',(64,64),'white')
            b=io.BytesIO()
            im.save(b,'PNG')
            p=Path(d)/'large.cbz'
            with zipfile.ZipFile(p,'w') as z:
                for i in range(75):
                    z.writestr(f'page_{i:03}.png',b.getvalue())
            self.assertEqual(len(load_cbz(p)),75)

class ReferenceRecallTests(unittest.TestCase):
    def test_multiple_refs_rank_even_below_threshold(self):
        with tempfile.TemporaryDirectory() as d:
            im=Image.new('RGB',(240,260),'white')
            p=Path(d)/'matches.zip'
            export([('chapter/page.png',im)],p,'panels','PNG',reference=[im,im.copy()],threshold=1.0,top_n=10,boxes_by_page=[[[0,0,240,260]]])
            with zipfile.ZipFile(p) as z:
                self.assertTrue(any(n.endswith('.png') and 'character_matches' in n for n in z.namelist()))
                self.assertIn(b'above_threshold',z.read('character_matches/match_scores.csv'))

if __name__=='__main__':
    unittest.main()
