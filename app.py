import io, os, socket, ipaddress, secrets, time
from urllib.parse import urlparse, urljoin
import requests
from bs4 import BeautifulSoup
from fastapi import FastAPI, UploadFile, File, HTTPException
from fastapi.responses import HTMLResponse, StreamingResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel
from PIL import Image
from engine import read_pages, detect, make_zip, matching_zip, decode

app=FastAPI(title='Comic Panel Studio',docs_url=None,redoc_url=None)
app.mount('/static',StaticFiles(directory=os.path.join(os.path.dirname(__file__),'static')),name='static')
SESSIONS={}
MAX_UPLOAD=120_000_000

def cleanup():
    now=time.time()
    for key,val in list(SESSIONS.items()):
        if now-val['created']>3600: del SESSIONS[key]

def valid_url(url):
    p=urlparse(url)
    if p.scheme not in ('http','https') or not p.hostname or p.username or p.password: raise ValueError('Only public HTTP(S) URLs are supported.')
    if p.port not in (None,80,443): raise ValueError('Unsupported URL port.')
    host=p.hostname
    try: addresses=socket.getaddrinfo(host,p.port or (443 if p.scheme=='https' else 80),type=socket.SOCK_STREAM)
    except socket.gaierror: raise ValueError('Cannot resolve host.')
    if not addresses or any(not ipaddress.ip_address(a[4][0]).is_global for a in addresses): raise ValueError('Private or local addresses are blocked.')

def get_public(url):
    s=requests.Session(); s.trust_env=False
    for _ in range(5):
        valid_url(url)
        r=s.get(url,timeout=12,allow_redirects=False,headers={'User-Agent':'ComicPanelStudio/0.1'},stream=True)
        if r.status_code in (301,302,303,307,308):
            loc=r.headers.get('location')
            if not loc: raise ValueError('Invalid redirect.')
            url=urljoin(url,loc); r.close(); continue
        r.raise_for_status()
        typ=r.headers.get('content-type','').split(';')[0].lower()
        if typ not in ('text/html','image/png','image/jpeg','image/webp'): raise ValueError('URL must return HTML or an image.')
        size=0; chunks=[]
        for part in r.iter_content(65536):
            size+=len(part)
            if size>20_000_000: raise ValueError('Remote response exceeds 20 MB.')
            chunks.append(part)
        return url,typ,b''.join(chunks)
    raise ValueError('Too many redirects.')

def import_url(url):
    resolved,typ,data=get_public(url)
    if typ.startswith('image/'):
        return [(resolved.rsplit('/',1)[-1].split('?')[0] or 'remote.png',data)]
    soup=BeautifulSoup(data,'html.parser')
    candidates=[]
    for img in soup.find_all('img'):
        src=img.get('data-src') or img.get('data-original') or img.get('src')
        if not src: continue
        u=urljoin(resolved,src)
        if u not in candidates and urlparse(u).hostname==urlparse(resolved).hostname: candidates.append(u)
    found=[]
    for u in candidates[:40]:
        try:
            _,t,d=get_public(u)
            if t.startswith('image/'):
                im=Image.open(io.BytesIO(d))
                if im.width>=350 and im.height>=350: found.append((f'remote_{len(found)+1:03}.png',d))
        except Exception: continue
        if len(found)>=20: break
    if not found: raise ValueError('No accessible comic-page images found. Try direct image URLs or file upload.')
    return found

def prepare(items):
    cleanup()
    if len(SESSIONS)>=12: raise ValueError('Too many active sessions. Try again later.')
    pages=[]
    for name,data in items:
        for page in read_pages(name,data):
            pages.append(page)
            if len(pages)>60: raise ValueError('Maximum 60 pages per job.')
    if not pages: raise ValueError('No valid pages found.')
    sid=secrets.token_urlsafe(20)
    SESSIONS[sid]={'created':time.time(),'pages':pages}
    return {'session':sid,'pages':[{'index':i,'name':name,'width':im.width,'height':im.height,'boxes':detect(im)} for i,(name,im) in enumerate(pages)]}

@app.get('/',response_class=HTMLResponse)
def home():
    return open(os.path.join(os.path.dirname(__file__),'static','index.html'),encoding='utf-8').read()

@app.post('/api/upload')
async def upload(files:list[UploadFile]=File(...)):
    if len(files)>60: raise HTTPException(400,'Maximum 60 files.')
    items=[]; total=0
    for f in files:
        data=await f.read(MAX_UPLOAD+1)
        total+=len(data)
        if total>MAX_UPLOAD: raise HTTPException(413,'Upload exceeds 120 MB.')
        items.append((os.path.basename(f.filename or 'image.png'),data))
    try: return prepare(items)
    except Exception as e: raise HTTPException(400,str(e))

class URLInput(BaseModel):
    url:str
@app.post('/api/url')
def url_import(inp:URLInput):
    try: return prepare(import_url(inp.url))
    except Exception as e: raise HTTPException(400,str(e))

@app.get('/api/image/{sid}/{index}')
def image(sid:str,index:int):
    session=SESSIONS.get(sid)
    if not session or not 0<=index<len(session['pages']): raise HTTPException(404,'Session expired.')
    buf=io.BytesIO();session['pages'][index][1].save(buf,'JPEG',quality=88)
    return StreamingResponse(io.BytesIO(buf.getvalue()),media_type='image/jpeg')

class ExportInput(BaseModel):
    session:str
    boxes:list[list[list[int]]]
    mode:str="panels"
    image_format:str="jpeg"
    quality:int=90
@app.post('/api/export')
def export(inp:ExportInput):
    session=SESSIONS.get(inp.session)
    if not session: raise HTTPException(404,'Session expired.')
    if len(inp.boxes)!=len(session['pages']) or sum(map(len,inp.boxes))>1000: raise HTTPException(400,'Invalid panel count.')
    try: data=make_zip(session['pages'],inp.boxes,inp.mode,inp.image_format,inp.quality)
    except Exception as e: raise HTTPException(400,str(e))
    return StreamingResponse(io.BytesIO(data),media_type='application/zip',headers={'Content-Disposition':'attachment; filename="extracted_panels.zip"'})

@app.post('/api/reference/{sid}')
async def reference(sid:str, file:UploadFile=File(...)):
    session=SESSIONS.get(sid)
    if not session: raise HTTPException(404,'Session expired.')
    if not (file.filename or '').lower().endswith(('.png','.jpg','.jpeg','.webp')):
        raise HTTPException(400,'Reference must be PNG, JPEG or WEBP.')
    try:
        data=await file.read(10_000_001)
        if len(data)>10_000_000: raise ValueError('Reference image too large.')
        session['reference']=decode(data)
        return {'ok':True,'width':session['reference'].width,'height':session['reference'].height}
    except Exception as e: raise HTTPException(400,str(e))

class MatchInput(BaseModel):
    session:str
    boxes:list[list[list[int]]]
    top_n:int=20
    minimum:float=0.45

@app.post('/api/matches')
def matches(inp:MatchInput):
    session=SESSIONS.get(inp.session)
    if not session: raise HTTPException(404,'Session expired.')
    if 'reference' not in session: raise HTTPException(400,'Upload a character reference image first.')
    if len(inp.boxes)!=len(session['pages']) or sum(map(len,inp.boxes))>1000: raise HTTPException(400,'Invalid panel count.')
    if not 0<=inp.minimum<=1: raise HTTPException(400,'Minimum score must be 0-1.')
    try: data,count=matching_zip(session['pages'],inp.boxes,session['reference'],inp.top_n,inp.minimum)
    except Exception as e: raise HTTPException(400,str(e))
    return StreamingResponse(io.BytesIO(data),media_type='application/zip',headers={'Content-Disposition':'attachment; filename="character_matches_png.zip"','X-Match-Count':str(count)})
