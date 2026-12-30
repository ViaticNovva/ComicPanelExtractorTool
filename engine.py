import io, zipfile, re
from PIL import Image, ImageOps
import numpy as np
import cv2

MAX_PAGES = 60
MAX_PIXELS = 35_000_000

def read_pages(name, data):
    ext = name.lower().rsplit('.', 1)[-1]
    if ext == 'cbz':
        with zipfile.ZipFile(io.BytesIO(data)) as z:
            entries = sorted((n for n in z.namelist() if n.lower().endswith(('.png','.jpg','.jpeg','.webp')) and not n.startswith('__MACOSX/') and not n.startswith('/')), key=natural_key)
            if len(entries) > MAX_PAGES: raise ValueError('Too many pages (maximum 60).')
            for n in entries:
                info=z.getinfo(n)
                if info.file_size > 20_000_000: raise ValueError('CBZ image exceeds 20 MB.')
                yield n, decode(z.read(n))
    elif ext == 'pdf':
        import fitz
        doc=fitz.open(stream=data,filetype='pdf')
        if len(doc)>MAX_PAGES: raise ValueError('Too many PDF pages (maximum 60).')
        for i,page in enumerate(doc):
            pix=page.get_pixmap(matrix=fitz.Matrix(1.5,1.5),alpha=False)
            yield f'page_{i+1:03}.png',decode(pix.tobytes('png'))
    elif ext in ('jpg','jpeg','png','webp'):
        yield name,decode(data)
    else: raise ValueError('Unsupported file type.')

def natural_key(s): return [int(x) if x.isdigit() else x.lower() for x in re.split(r'(\d+)',s)]

def decode(data):
    if len(data)>20_000_000: raise ValueError('Image exceeds 20 MB.')
    im=Image.open(io.BytesIO(data)); im.verify()
    im=Image.open(io.BytesIO(data))
    if im.width*im.height>MAX_PIXELS: raise ValueError('Image dimensions too large.')
    return ImageOps.exif_transpose(im).convert('RGB')

def detect(im, min_area=0.012):
    a=np.asarray(im)
    gray=cv2.cvtColor(a,cv2.COLOR_RGB2GRAY)
    blur=cv2.GaussianBlur(gray,(3,3),0)
    mask=cv2.threshold(blur,215,255,cv2.THRESH_BINARY_INV)[1]
    mask=cv2.morphologyEx(mask,cv2.MORPH_CLOSE,np.ones((5,5),np.uint8))
    contours,_=cv2.findContours(mask,cv2.RETR_LIST,cv2.CHAIN_APPROX_SIMPLE)
    w,h=im.size; boxes=[]
    for c in contours:
        x,y,bw,bh=cv2.boundingRect(c)
        pixel_area=bw*bh
        if pixel_area< w*h*min_area or bw<45 or bh<45: continue
        if bw>0.97*w and bh>0.97*h: continue
        if bw<0.12*w or bh<0.10*h: continue
        boxes.append([x,y,x+bw,y+bh])
    boxes.sort(key=lambda b:(b[2]-b[0])*(b[3]-b[1]),reverse=True)
    chosen=[]
    for b in boxes:
        if any(intersection(b,q)/max(1,area(b))>0.82 for q in chosen): continue
        chosen.append(b)
    if not chosen: chosen=[[0,0,w,h]]
    chosen.sort(key=lambda b:(round(b[1]/max(1,h*0.14)), -b[0]))
    return chosen[:80]

def area(b): return max(0,b[2]-b[0])*max(0,b[3]-b[1])
def intersection(a,b): return max(0,min(a[2],b[2])-max(a[0],b[0]))*max(0,min(a[3],b[3])-max(a[1],b[1]))

def make_zip(pages, boxes_by_page, mode='panels', image_format='jpeg', quality=90):
    if mode not in ('pages', 'panels', 'both'): raise ValueError('Invalid export mode.')
    if image_format not in ('jpeg', 'png'): raise ValueError('Invalid image format.')
    quality=int(quality)
    if not 70 <= quality <= 100: raise ValueError('Quality must be 70-100.')
    out=io.BytesIO()
    ext='jpg' if image_format=='jpeg' else 'png'
    def write_image(z, name, im):
        buf=io.BytesIO()
        if image_format=='jpeg': im.convert('RGB').save(buf,'JPEG',quality=quality,subsampling=0)
        else: im.save(buf,'PNG')
        z.writestr(name,buf.getvalue())
    with zipfile.ZipFile(out,'w',zipfile.ZIP_DEFLATED) as z:
        for i,(name,im) in enumerate(pages):
            w,h=im.size
            if mode in ('pages','both'):
                write_image(z,f'full_pages/page_{i+1:03d}.{ext}',im)
            if mode in ('panels','both'):
                for j,b in enumerate(boxes_by_page[i]):
                    if len(b)!=4: raise ValueError('Invalid panel rectangle.')
                    x1,y1,x2,y2=[int(v) for v in b]
                    if not (0<=x1<x2<=w and 0<=y1<y2<=h): raise ValueError('Panel rectangle outside image.')
                    write_image(z,f'panels/page_{i+1:03d}/panel_{j+1:03d}.{ext}',im.crop((x1,y1,x2,y2)))
    return out.getvalue()

def similarity(reference, candidate):
    """Heuristic visual matching, NOT character recognition."""
    def features(im):
        arr=cv2.cvtColor(np.asarray(im.resize((256,256))),cv2.COLOR_RGB2BGR)
        hsv=cv2.cvtColor(arr,cv2.COLOR_BGR2HSV)
        hist=cv2.calcHist([hsv],[0,1],None,[24,16],[0,180,0,256])
        cv2.normalize(hist,hist)
        gray=cv2.cvtColor(arr,cv2.COLOR_BGR2GRAY)
        orb=cv2.ORB_create(nfeatures=500)
        kp,des=orb.detectAndCompute(gray,None)
        return hist,des
    h1,d1=features(reference);h2,d2=features(candidate)
    color=max(0.0,(cv2.compareHist(h1,h2,cv2.HISTCMP_CORREL)+1)/2)
    orbscore=0.0
    if d1 is not None and d2 is not None:
        matches=cv2.BFMatcher(cv2.NORM_HAMMING).knnMatch(d1,d2,k=2)
        good=sum(1 for pair in matches if len(pair)==2 and pair[0].distance<0.72*pair[1].distance)
        orbscore=min(1.0,good/max(12,min(len(d1),len(d2))*0.20))
    return round(0.55*color+0.45*orbscore,4)

def matching_zip(pages,boxes_by_page,reference,top_n=20,minimum=0.45):
    top_n=max(1,min(100,int(top_n)))
    candidates=[]
    for i,(_,im) in enumerate(pages):
        for j,b in enumerate(boxes_by_page[i]):
            if len(b)!=4: continue
            x1,y1,x2,y2=map(int,b)
            if not (0<=x1<x2<=im.width and 0<=y1<y2<=im.height): continue
            crop=im.crop((x1,y1,x2,y2))
            score=similarity(reference,crop)
            if score>=minimum: candidates.append((score,i,j,crop))
    candidates.sort(key=lambda row:row[0],reverse=True)
    output=io.BytesIO()
    with zipfile.ZipFile(output,'w',zipfile.ZIP_DEFLATED) as z:
        lines=['rank,page,panel,similarity_score']
        for rank,(score,i,j,im) in enumerate(candidates[:top_n],1):
            buf=io.BytesIO();im.save(buf,'PNG')
            z.writestr(f'character_matches/match_{rank:03d}_page_{i+1:03d}_panel_{j+1:03d}.png',buf.getvalue())
            lines.append(f'{rank},{i+1},{j+1},{score}')
        z.writestr('character_matches/match_scores.csv','\n'.join(lines)+'\n')
    return output.getvalue(),min(top_n,len(candidates))
