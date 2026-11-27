import pytest
from fastapi.testclient import TestClient
from app.main import app
from services import storage

client=TestClient(app)

def test_health_junctions_and_database():
    r=client.get('/api/health')
    assert r.status_code==200
    assert r.json()['database']=='sqlite persistent'
    assert len(client.get('/api/junctions').json())==2
    assert client.get('/api/plans/silk_board').json()['webster']==[76,41,16]

@pytest.mark.parametrize('payload',[{'kind':'simulation','scale':-1},{'kind':'simulation','plan':'custom','greens':[7,8]},
 {'kind':'simulation','plan':'custom','greens':[141,8,9]},{'kind':'retiming'},
 {'kind':'camera','source_id':'../../.env'},{'kind':'simulation','unknown':True},
 {'kind':'optimization','population':2},{'kind':'service_road','junction':'marathahalli'}])
def test_invalid_requests_rejected(payload):
    assert client.post('/api/jobs',json=payload).status_code==422

def test_persistent_job_and_cancellation():
    r=client.post('/api/jobs',json={'kind':'simulation'})
    assert r.status_code==202
    jid=r.json()['id']
    assert storage.get(jid)['request']['duration']==1800
    assert client.get(f'/api/jobs/{jid}/result').status_code==409
    assert client.post(f'/api/jobs/{jid}/cancel').json()['status']=='cancelled'
    assert client.post(f'/api/jobs/{jid}/cancel').status_code==409
    retried=client.post(f'/api/jobs/{jid}/retry')
    assert retried.status_code==202
    assert retried.json()['request']==storage.get(jid)['request']
    assert client.get(f'/api/jobs/{jid}/artifacts/.env').status_code==404
    assert client.get('/api/jobs/not-an-id').status_code==404

def test_upload_validation_and_cors():
    assert client.post('/api/uploads',files={'file':('bad.mp4',b'invalid','video/mp4')}).status_code==422
    assert client.post('/api/uploads',files={'file':('bad.txt',b'invalid','text/plain')}).status_code==422
    r=client.options('/api/jobs',headers={'Origin':'http://localhost:5173','Access-Control-Request-Method':'POST'})
    assert r.headers['access-control-allow-origin']=='http://localhost:5173'
    assert 'access-control-allow-origin' not in client.get('/api/health',headers={'Origin':'https://untrusted.example'}).headers

def test_bearer_auth(monkeypatch):
    monkeypatch.setattr('app.main.TOKEN','test-token')
    assert client.get('/api/health').status_code==401
    assert client.get('/api/health',headers={'Authorization':'Bearer test-token'}).status_code==200

def test_database_failure_returns_actionable_error(monkeypatch):
    import sqlite3
    def fail():raise sqlite3.OperationalError('private storage path')
    monkeypatch.setattr(storage,'list_jobs',lambda limit:fail())
    r=client.get('/api/jobs')
    assert r.status_code==503
    assert 'private storage path' not in r.text
