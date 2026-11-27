from pathlib import Path
import os
from dotenv import load_dotenv

ROOT=Path(__file__).resolve().parents[1]
load_dotenv(ROOT/'.env')
DATA=Path(os.getenv('SIGNALIQ_DATA_DIR',str(ROOT/'data'))).resolve()
DATA.mkdir(parents=True,exist_ok=True)
JOBS=DATA/'jobs';UPLOADS=DATA/'uploads'
JOBS.mkdir(exist_ok=True);UPLOADS.mkdir(exist_ok=True)
DB=DATA/'signaliq.sqlite3'
MAX_UPLOAD=int(os.getenv('SIGNALIQ_MAX_UPLOAD_MB','250'))*1024*1024
MAX_PENDING=int(os.getenv('SIGNALIQ_MAX_PENDING_JOBS','20'))
JOB_TIMEOUT=int(os.getenv('SIGNALIQ_JOB_TIMEOUT','7200'))
TOKEN=os.getenv('SIGNALIQ_API_TOKEN','')
ORIGINS=[x.strip() for x in os.getenv('CORS_ORIGINS','http://localhost:5173,http://127.0.0.1:5173').split(',') if x.strip()]
