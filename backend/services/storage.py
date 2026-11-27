import sqlite3
import json
import uuid
from datetime import datetime,timezone
from contextlib import contextmanager
from config.settings import DB,JOBS,MAX_PENDING

def now():return datetime.now(timezone.utc).isoformat()
@contextmanager
def connection():
    with sqlite3.connect(DB,timeout=30) as con:
        con.row_factory=sqlite3.Row
        con.execute('PRAGMA foreign_keys=ON')
        yield con

def initialize():
    with connection() as con:
        con.execute('PRAGMA journal_mode=WAL')
        con.executescript('''CREATE TABLE IF NOT EXISTS schema_version(version INTEGER PRIMARY KEY);
        INSERT OR IGNORE INTO schema_version VALUES(1);
        CREATE TABLE IF NOT EXISTS jobs(id TEXT PRIMARY KEY,kind TEXT NOT NULL,status TEXT NOT NULL,request TEXT NOT NULL,
        created_at TEXT NOT NULL,updated_at TEXT NOT NULL,progress REAL NOT NULL DEFAULT 0,message TEXT NOT NULL DEFAULT '',error TEXT);
        CREATE TABLE IF NOT EXISTS uploads(id TEXT PRIMARY KEY,filename TEXT NOT NULL,path TEXT NOT NULL,bytes INTEGER NOT NULL,created_at TEXT NOT NULL);
        CREATE INDEX IF NOT EXISTS jobs_status_created ON jobs(status,created_at);''')

def public(row):
    d=dict(row);d['request']=json.loads(d['request']);return d

def create(request):
    jid=uuid.uuid4().hex;t=now()
    with connection() as con:
        con.execute('BEGIN IMMEDIATE')
        count=con.execute("SELECT count(*) FROM jobs WHERE status IN ('queued','running')").fetchone()[0]
        if count>=MAX_PENDING:raise ValueError('Job queue is full; wait for current computations to finish')
        con.execute('INSERT INTO jobs(id,kind,status,request,created_at,updated_at) VALUES(?,?,?,?,?,?)',(jid,request['kind'],'queued',json.dumps(request),t,t))
    (JOBS/jid).mkdir(exist_ok=True)
    return get(jid)

def get(jid):
    with connection() as con:row=con.execute('SELECT * FROM jobs WHERE id=?',(jid,)).fetchone()
    return public(row) if row else None

def list_jobs(limit=30):
    with connection() as con:rows=con.execute('SELECT * FROM jobs ORDER BY created_at DESC LIMIT ?',(limit,)).fetchall()
    return [public(r) for r in rows]

def update(jid,**fields):
    allowed={'status','progress','message','error'}
    if not set(fields)<=allowed:raise ValueError('Invalid job update')
    fields['updated_at']=now()
    with connection() as con:
        con.execute('UPDATE jobs SET '+','.join(f'{k}=?' for k in fields)+' WHERE id=?',[*fields.values(),jid])

def claim():
    with connection() as con:
        con.execute('BEGIN IMMEDIATE')
        # One libsumo/SUMO task per application database, even across API processes.
        if con.execute("SELECT 1 FROM jobs WHERE status='running'").fetchone():return None
        row=con.execute("SELECT * FROM jobs WHERE status='queued' ORDER BY created_at LIMIT 1").fetchone()
        if row:
            con.execute("UPDATE jobs SET status='running',updated_at=? WHERE id=?",(now(),row['id']))
            return row['id']

def recover():
    with connection() as con:
        con.execute("UPDATE jobs SET status='failed',error='Backend stopped during execution; submit again',updated_at=? WHERE status='running'",(now(),))

def finish(jid,status,message,error=None):
    with connection() as con:
        con.execute("UPDATE jobs SET status=?,message=?,error=?,progress=?,updated_at=? WHERE id=? AND status='running'",(status,message,error,1. if status=='succeeded' else 0.,now(),jid))

def save_upload(uid,name,path,size):
    with connection() as con:con.execute('INSERT INTO uploads VALUES(?,?,?,?,?)',(uid,name,str(path),size,now()))

def upload(uid):
    with connection() as con:row=con.execute('SELECT * FROM uploads WHERE id=?',(uid,)).fetchone()
    return dict(row) if row else None
