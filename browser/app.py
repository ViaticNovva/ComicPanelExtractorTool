import io, secrets, tempfile
from pathlib import Path
from fastapi import FastAPI, UploadFile, File, HTTPException
from fastapi.responses import HTMLResponse, StreamingResponse
from pydantic import BaseModel
from core import load_cbz, decode, detect, export

app=FastAPI(title='Comic Panel Studio Browser')
SESSIONS={}

@app.get('/',response_class=HTMLResponse)
def home():
    return (Path(__file__).parent/'index.html').read_text(encoding='utf-8')

@app.post('/upload')
async def upload(files:list[UploadFile]=File(...)):
    if len(files)>30:
        raise HTTPException(400,'Maximum 30 source files')
    try:
        pages=[]
        total=0
        for file in files:
            data=await file.read(500_000_001)
            total+=len(data)
            if total>500_000_000:
                raise ValueError('Total upload exceeds 500 MB')
            name=Path(file.filename or 'comic').name
            if name.lower().endswith('.cbz'):
                with tempfile.TemporaryDirectory() as d:
                    p=Path(d)/'upload.cbz'
                    p.write_bytes(data)
                    pages.extend((f'{Path(name).stem}/{n}',im) for n,im in load_cbz(p))
            else:
                pages.append((name,decode(data)))
            if len(pages)>500:
                raise ValueError('Maximum 500 pages per job')
        output_name=Path(files[0].filename or 'comic').stem if len(files)==1 else 'comic_collection'
        sid=secrets.token_urlsafe(20)
        SESSIONS[sid]={
            'pages':pages,
            'boxes':[detect(im) for _,im in pages],
            'name':output_name,
            'reference':[],
        }
        if len(SESSIONS)>10:
            SESSIONS.pop(next(iter(SESSIONS)))
        return {
            'session':sid,
            'name':output_name,
            'pages':[{
                'name':n,
                'width':im.width,
                'height':im.height,
                'boxes':SESSIONS[sid]['boxes'][i],
            } for i,(n,im) in enumerate(pages)],
        }
    except Exception as e:
        raise HTTPException(400,str(e))

@app.get('/image/{sid}/{i}')
def image(sid:str,i:int):
    job=SESSIONS.get(sid)
    if not job or not 0<=i<len(job['pages']):
        raise HTTPException(404,'Session expired')
    b=io.BytesIO()
    job['pages'][i][1].save(b,'JPEG',quality=90)
    return StreamingResponse(io.BytesIO(b.getvalue()),media_type='image/jpeg')

class ExportInput(BaseModel):
    session:str
    boxes:list[list[list[int]]]
    mode:str='both'
    fmt:str='JPEG'
    quality:int=90

@app.post('/export')
def save(inp:ExportInput):
    job=SESSIONS.get(inp.session)
    if not job:
        raise HTTPException(404,'Session expired')
    if len(inp.boxes)!=len(job['pages']) or sum(map(len,inp.boxes))>1000:
        raise HTTPException(400,'Invalid panel count')
    try:
        with tempfile.TemporaryDirectory() as d:
            p=Path(d)/'result.zip'
            export(
                job['pages'],p,inp.mode,inp.fmt,inp.quality,
                reference=job.get('reference'),
                boxes_by_page=inp.boxes,
            )
            data=p.read_bytes()
    except Exception as e:
        raise HTTPException(400,str(e))
    safe=''.join(c if c.isalnum() or c in '._- ' else '_' for c in job['name'])[:90] or 'comic'
    return StreamingResponse(
        io.BytesIO(data),
        media_type='application/zip',
        headers={'Content-Disposition':f'attachment; filename="{safe}.zip"'},
    )

@app.post('/reference/{sid}')
async def reference(sid:str,file:UploadFile=File(...)):
    job=SESSIONS.get(sid)
    if not job:
        raise HTTPException(404,'Session expired')
    try:
        data=await file.read(10_000_001)
        if len(data)>10_000_000:
            raise ValueError('Reference exceeds 10 MB')
        job.setdefault('reference',[]).append(decode(data))
        return {'ok':True}
    except Exception as e:
        raise HTTPException(400,str(e))
