import io, re, zipfile
from PIL import Image, ImageOps
import numpy as np
import cv2

def natural(s):
    return [int(x) if x.isdigit() else x.lower() for x in re.split(r'(\d+)', s)]

def decode(data):
    if len(data)>25_000_000:
        raise ValueError('Image exceeds 25 MB')
    with Image.open(io.BytesIO(data)) as src:
        if src.width*src.height>35_000_000:
            raise ValueError('Image too large')
        return ImageOps.exif_transpose(src).convert('RGB')

def load_cbz(path):
    pages=[]
    with zipfile.ZipFile(path) as z:
        names=sorted((n for n in z.namelist() if n.lower().endswith(('.png','.jpg','.jpeg','.webp')) and not n.startswith('/') and not n.startswith('__MACOSX/')), key=natural)
        if len(names)>500:
            raise ValueError('Maximum 500 pages per CBZ')
        for n in names:
            if z.getinfo(n).file_size>25_000_000:
                raise ValueError('Oversized CBZ entry')
            pages.append((n,decode(z.read(n))))
    if not pages:
        raise ValueError('No comic pages found')
    return pages

def detect(im):
    a=cv2.cvtColor(np.asarray(im),cv2.COLOR_RGB2GRAY)
    mask=cv2.threshold(cv2.GaussianBlur(a,(3,3),0),215,255,cv2.THRESH_BINARY_INV)[1]
    mask=cv2.morphologyEx(mask,cv2.MORPH_CLOSE,np.ones((5,5),np.uint8))
    contours,_=cv2.findContours(mask,cv2.RETR_LIST,cv2.CHAIN_APPROX_SIMPLE)
    w,h=im.size
    boxes=[]
    for c in contours:
        x,y,bw,bh=cv2.boundingRect(c)
        if bw*bh<.012*w*h or bw<45 or bh<45 or (bw>.97*w and bh>.97*h):
            continue
        if bw<.12*w or bh<.1*h:
            continue
        boxes.append((x,y,x+bw,y+bh))
    boxes.sort(key=lambda b:(b[2]-b[0])*(b[3]-b[1]),reverse=True)
    chosen=[]
    for b in boxes:
        area=(b[2]-b[0])*(b[3]-b[1])
        overlap=lambda q:max(0,min(b[2],q[2])-max(b[0],q[0]))*max(0,min(b[3],q[3])-max(b[1],q[1]))
        if not any(overlap(q)/area>.82 for q in chosen):
            chosen.append(b)
    return sorted(chosen or [(0,0,w,h)],key=lambda b:(round(b[1]/max(1,h*.14)),-b[0]))[:80]

def score(ref, im):
    """Fallback score. Searches several crops for profile/close-up appearances."""
    def features(image):
        arr=cv2.cvtColor(np.asarray(image.resize((256,256))),cv2.COLOR_RGB2BGR)
        hsv=cv2.cvtColor(arr,cv2.COLOR_BGR2HSV)
        hist=cv2.calcHist([hsv],[0,1],None,[24,16],[0,180,0,256])
        cv2.normalize(hist,hist)
        gray=cv2.cvtColor(arr,cv2.COLOR_BGR2GRAY)
        _,desc=cv2.ORB_create(nfeatures=500).detectAndCompute(gray,None)
        return hist,desc
    h1,d1=features(ref)
    w,h=im.size
    crops=[im]
    if w>=120 and h>=120:
        crops.extend([
            im.crop((0,0,int(w*.65),h)),
            im.crop((int(w*.35),0,w,h)),
            im.crop((0,0,w,int(h*.7))),
            im.crop((0,int(h*.3),w,h)),
            im.crop((int(w*.15),int(h*.1),int(w*.85),int(h*.85))),
        ])
    best=0.0
    for candidate in crops:
        h2,d2=features(candidate)
        color=max(0,(cv2.compareHist(h1,h2,cv2.HISTCMP_CORREL)+1)/2)
        orb=0.0
        if d1 is not None and d2 is not None:
            pairs=cv2.BFMatcher(cv2.NORM_HAMMING).knnMatch(d1,d2,k=2)
            good=sum(1 for m in pairs if len(m)==2 and m[0].distance<.72*m[1].distance)
            orb=min(1.0,good/max(12,min(len(d1),len(d2))*0.2))
        best=max(best,.55*color+.45*orb)
    return round(best,4)

class SemanticMatcher:
    def __init__(self):
        import torch, open_clip
        self.torch=torch
        self.device='cuda' if torch.cuda.is_available() else 'cpu'
        self.model,_,self.preprocess=open_clip.create_model_and_transforms(
            'ViT-B-32', pretrained='laion2b_s34b_b79k', device=self.device
        )
        self.model.eval()

    def embed(self,image):
        with self.torch.no_grad():
            v=self.model.encode_image(self.preprocess(image).unsqueeze(0).to(self.device))
            return v/v.norm(dim=-1,keepdim=True)

    def similarity(self,reference_vectors,image):
        w,h=image.size
        crops=[image]
        if w>=120 and h>=120:
            crops += [
                image.crop((0,0,int(w*.65),h)),
                image.crop((int(w*.35),0,w,h)),
                image.crop((0,0,w,int(h*.7))),
                image.crop((0,int(h*.3),w,h)),
            ]
        return max(float((self.embed(crop)@v.T).item()) for crop in crops for v in reference_vectors)

def export(pages,path,mode='both',fmt='JPEG',quality=90,reference=None,threshold=.45,top_n=100,boxes_by_page=None,match_engine='classic',include_all_candidates=True):
    if mode not in ('both','pages','panels'):
        raise ValueError('Invalid mode')
    if fmt not in ('JPEG','PNG'):
        raise ValueError('Invalid format')
    quality=int(quality)
    if not 70<=quality<=100:
        raise ValueError('Invalid quality')
    if match_engine not in ('classic','semantic'):
        raise ValueError('Invalid matching engine')
    references=reference if isinstance(reference,(list,tuple)) else ([reference] if reference is not None else [])
    matcher=None
    ref_vectors=[]
    if references and match_engine=='semantic':
        matcher=SemanticMatcher()
        ref_vectors=[matcher.embed(ref) for ref in references]
    ext='jpg' if fmt=='JPEG' else 'png'
    matches=[]
    count=0

    def write(z,name,im,image_format):
        buf=io.BytesIO()
        im.save(buf,image_format,**({'quality':quality,'subsampling':0} if image_format=='JPEG' else {}))
        z.writestr(name,buf.getvalue())

    with zipfile.ZipFile(path,'w',zipfile.ZIP_DEFLATED) as z:
        for i,(page_name,im) in enumerate(pages,1):
            chapter=page_name.split('/')[0] if '/' in page_name else ''
            chapter=re.sub(r'[^a-zA-Z0-9._ -]','_',chapter).strip(' ._')[:80]
            prefix=f'chapters/{chapter}/' if chapter else ''
            if mode in ('both','pages'):
                write(z,f'{prefix}full_pages/page_{i:03}.{ext}',im,fmt)
                count+=1
            boxes=boxes_by_page[i-1] if boxes_by_page is not None else detect(im)
            for j,b in enumerate(boxes,1):
                x1,y1,x2,y2=map(int,b)
                if not (0<=x1<x2<=im.width and 0<=y1<y2<=im.height):
                    raise ValueError('Invalid panel box')
                crop=im.crop((x1,y1,x2,y2))
                if mode in ('both','panels'):
                    write(z,f'{prefix}panels/page_{i:03}/panel_{j:03}.{ext}',crop,fmt)
                    count+=1
                if references:
                    similarity=(matcher.similarity(ref_vectors,crop) if matcher else max(score(ref,crop) for ref in references))
                    if include_all_candidates or similarity>=threshold:
                        matches.append((similarity,i,j,crop))
        if references:
            matches.sort(key=lambda x:x[0],reverse=True)
            csv=['rank,page,panel,similarity_score,above_threshold']
            for rank,(similarity,i,j,crop) in enumerate(matches[:max(1,min(int(top_n),1000))],1):
                write(z,f'character_matches/match_{rank:03}_page_{i:03}_panel_{j:03}.png',crop,'PNG')
                csv.append(f'{rank},{i},{j},{similarity},{similarity>=threshold}')
                count+=1
            z.writestr('character_matches/match_scores.csv','\n'.join(csv)+'\n')
    return count
