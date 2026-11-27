from contextlib import asynccontextmanager
from pathlib import Path
import importlib.metadata
import json
import secrets
import uuid
import sqlite3
import cv2
from fastapi import FastAPI,HTTPException,Request,UploadFile,File,Query
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse,JSONResponse
from fastapi.staticfiles import StaticFiles
from config.settings import ROOT,DATA,JOBS,UPLOADS,MAX_UPLOAD,TOKEN,ORIGINS
from models.requests import JobRequest
from services import storage,traffic
from services.queue import Queue
from algorithms.junctions import JUNCTIONS,NETDIR
from algorithms import baselines
from algorithms.simulate import network_path

queue=Queue()
@asynccontextmanager
async def lifespan(app):
    queue.start()
    yield
    queue.close()

app=FastAPI(title='SignalIQ API',version='1.0.0',lifespan=lifespan)
app.add_middleware(CORSMiddleware,allow_origins=ORIGINS,allow_methods=['GET','POST'],allow_headers=['Content-Type','Authorization'],allow_credentials=False)

@app.exception_handler(sqlite3.Error)
async def database_error(request,exc):
    return JSONResponse({'detail':'Persistent storage is unavailable. Check the data directory and database permissions.'},status_code=503)

@app.middleware('http')
async def security(request:Request,call_next):
    if request.url.path=='/api/uploads':
        length=request.headers.get('content-length')
        if length and length.isdigit() and int(length)>MAX_UPLOAD+1024*1024:
            return JSONResponse({'detail':'Video exceeds configured upload limit'},status_code=413)
    if request.url.path.startswith('/api/') and request.method!='OPTIONS' and TOKEN:
        supplied=request.headers.get('Authorization','').removeprefix('Bearer ')
        if not secrets.compare_digest(supplied,TOKEN):return JSONResponse({'detail':'Valid API bearer token required'},status_code=401)
    response=await call_next(request)
    response.headers['X-Content-Type-Options']='nosniff'
    response.headers['Referrer-Policy']='strict-origin-when-cross-origin'
    return response

def job_or_404(jid):
    if len(jid)!=32 or any(c not in '0123456789abcdef' for c in jid):raise HTTPException(404,'Job not found')
    job=storage.get(jid)
    if not job:raise HTTPException(404,'Job not found')
    return job

@app.get('/api/health')
def health():
    with storage.connection() as con:db=con.execute('SELECT version FROM schema_version').fetchone()[0]
    versions={}
    for name in ['eclipse-sumo','traci','libsumo','opencv-python-headless','tensorflow','keras-hub']:
        try:versions[name]=importlib.metadata.version(name)
        except importlib.metadata.PackageNotFoundError:versions[name]=None
    return {'status':'ok','database':'sqlite persistent','schema_version':db,'versions':versions,
            'networks':{j:network_path(j).exists() for j in JUNCTIONS},'reference_footage':(DATA/'trinity_circle_2025.webm').exists(),
            'detectors':['yolo','dfine','dfine_nano','ensemble'],'yolo_weights':(ROOT/'models/weights/yolov4-tiny.weights').exists(),'tomtom_configured':bool(traffic.os.getenv('TOMTOM_API_KEY'))}

@app.get('/api/junctions')
def junctions():
    return [{'id':jid,'name':j['name'],'phases':j['phases'],'btp_greens':baselines.btp(jid),'equal_greens':baselines.equal(jid),
             'pedestrian_s':j['ped_s'],'yellow_s':3,'total_vph':j['total_vph'],'bounds':[7,140],
             'network_status':'reconstructed current OSM' if jid=='marathahalli' else 'report source generator'} for jid,j in JUNCTIONS.items()]

@app.get('/api/plans/{junction}')
def plans(junction:str,scale:float=Query(1.,ge=.05,le=2.)):
    if junction not in JUNCTIONS:raise HTTPException(404,'Junction not found')
    g,ratios=baselines.webster(junction,network_path(junction),scale)
    return {'btp':baselines.btp(junction),'equal':baselines.equal(junction),'webster':g,'phase_flow_ratios':ratios,'scale':scale}

@app.get('/api/study')
def study():return json.loads((ROOT/'data/study.json').read_text(encoding='utf-8'))

@app.get('/api/study/replay')
def published_replay():return FileResponse(ROOT/'data/published_replay.json',media_type='application/json')

@app.get('/api/traffic')
async def live():return await traffic.live()

@app.post('/api/uploads',status_code=201)
async def upload(file:UploadFile=File(...)):
    suffix=Path(file.filename or '').suffix.lower()
    if suffix not in ('.mp4','.webm','.avi','.mov','.mkv'):raise HTTPException(422,'Supported formats: MP4, WebM, AVI, MOV, MKV')
    uid=uuid.uuid4().hex;path=UPLOADS/(uid+suffix);size=0
    try:
        with path.open('wb') as out:
            while chunk:=await file.read(1024*1024):
                size+=len(chunk)
                if size>MAX_UPLOAD:raise HTTPException(413,'Video exceeds configured upload limit')
                out.write(chunk)
        cap=cv2.VideoCapture(str(path));valid=cap.isOpened();fps=cap.get(cv2.CAP_PROP_FPS);cap.release()
        if not valid or fps<=0:raise HTTPException(422,'File is not a decodable video')
        storage.save_upload(uid,Path(file.filename).name,path,size)
        return {'id':uid,'filename':Path(file.filename).name,'bytes':size}
    except Exception:
        path.unlink(missing_ok=True);raise
    finally:await file.close()

@app.post('/api/jobs',status_code=202)
def create_job(request:JobRequest):
    if request.kind=='camera' and request.source_id!='reference' and not storage.upload(request.source_id):raise HTTPException(422,'Video upload not found')
    if request.kind=='retiming':
        camera=storage.get(request.camera_job_id)
        if not camera or camera['status']!='succeeded' or camera['kind']!='camera':raise HTTPException(422,'Retiming requires a completed camera job')
    try:return storage.create(request.model_dump())
    except ValueError as e:raise HTTPException(429,str(e))

@app.get('/api/jobs')
def jobs(limit:int=Query(30,ge=1,le=100)):return storage.list_jobs(limit)

@app.get('/api/jobs/{jid}')
def detail(jid:str):return job_or_404(jid)

@app.post('/api/jobs/{jid}/cancel')
def cancel(jid:str):
    job=job_or_404(jid)
    if job['status'] not in ('queued','running'):raise HTTPException(409,'Job has already finished')
    storage.update(jid,status='cancelled',message='Cancelled by user')
    return storage.get(jid)

@app.post('/api/jobs/{jid}/retry',status_code=202)
def retry(jid:str):
    job=job_or_404(jid)
    if job['status'] not in ('failed','cancelled'):raise HTTPException(409,'Only failed or cancelled jobs can be retried')
    try:return storage.create(job['request'])
    except ValueError as e:raise HTTPException(429,str(e))

@app.get('/api/jobs/{jid}/result')
def result(jid:str):
    job=job_or_404(jid)
    if job['status']!='succeeded':raise HTTPException(409,'Result is available only after successful completion')
    return FileResponse(JOBS/jid/'result.json',media_type='application/json',filename=f'signaliq-{job["kind"]}-{jid[:8]}.json')

@app.get('/api/jobs/{jid}/artifacts/{name}')
def artifact(jid:str,name:str):
    job_or_404(jid)
    if name not in ('annotated.webm','counts.json','execution.log'):raise HTTPException(404,'Artifact not found')
    p=JOBS/jid/name
    if not p.exists():raise HTTPException(404,'Artifact not yet available')
    return FileResponse(p,media_type='video/webm' if name.endswith('.webm') else ('application/json' if name.endswith('.json') else 'text/plain'))

frontend=ROOT.parent/'frontend/dist'
if frontend.exists():app.mount('/',StaticFiles(directory=frontend,html=True),name='frontend')
