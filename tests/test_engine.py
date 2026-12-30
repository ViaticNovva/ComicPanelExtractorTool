import io, unittest, zipfile
from PIL import Image, ImageDraw
from engine import read_pages, detect, make_zip, matching_zip

class EngineTests(unittest.TestCase):
    def sample(self):
        im=Image.new('RGB',(800,1000),'white')
        d=ImageDraw.Draw(im)
        d.rectangle((40,50,365,450),outline='black',width=10)
        d.rectangle((435,50,760,450),outline='black',width=10)
        d.rectangle((40,530,760,950),outline='black',width=10)
        return im

    def test_detect(self):
        boxes=detect(self.sample())
        self.assertGreaterEqual(len(boxes),3)

    def test_zip(self):
        im=self.sample()
        z=make_zip([('page.png',im)],[[[0,0,400,500]]],image_format='png')
        with zipfile.ZipFile(io.BytesIO(z)) as f:
            self.assertEqual(f.namelist(),['panels/page_001/panel_001.png'])
            self.assertEqual(Image.open(f.open(f.namelist()[0])).size,(400,500))

    def test_both_jpeg(self):
        im=self.sample()
        data=make_zip([('comic.cbz',im)],[[[0,0,400,500]]],mode='both',image_format='jpeg',quality=85)
        with zipfile.ZipFile(io.BytesIO(data)) as z:
            self.assertEqual(z.namelist(),['full_pages/page_001.jpg','panels/page_001/panel_001.jpg'])
            self.assertEqual(Image.open(z.open('full_pages/page_001.jpg')).size,(800,1000))
            self.assertEqual(Image.open(z.open('panels/page_001/panel_001.jpg')).size,(400,500))

    def test_pages_only(self):
        z=make_zip([('x',self.sample())],[[]],mode='pages')
        with zipfile.ZipFile(io.BytesIO(z)) as f:
            self.assertEqual(f.namelist(),['full_pages/page_001.jpg'])

    def test_character_matches(self):
        im=self.sample()
        data,count=matching_zip([('x',im)],[[[40,50,365,450]]],im.crop((40,50,365,450)),top_n=5,minimum=0)
        self.assertEqual(count,1)
        with zipfile.ZipFile(io.BytesIO(data)) as z:
            self.assertTrue(any(n.endswith('.png') for n in z.namelist()))
            self.assertIn('character_matches/match_scores.csv',z.namelist())

    def test_cbz(self):
        b=io.BytesIO()
        self.sample().save(b,'PNG')
        out=io.BytesIO()
        with zipfile.ZipFile(out,'w') as z:
            z.writestr('page1.png',b.getvalue())
        self.assertEqual(len(list(read_pages('test.cbz',out.getvalue()))),1)

    def test_invalid_box(self):
        with self.assertRaises(ValueError):
            make_zip([('a',self.sample())],[[[-1,0,50,50]]])

if __name__=='__main__':
    unittest.main()
