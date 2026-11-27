import pytest
from models.requests import JobRequest
from services.camera import DFine, Tracker, iou, merge_dets, process


def detection(x, confidence=.8, label='car'):
    return {'box':[x,0,20,20],'cx':x+10,'cy':10,'conf':confidence,'cls':label}


def test_ensemble_deduplicates_across_classes_by_confidence():
    a,b=detection(0,.7),detection(1,.9,'truck')
    assert iou(a['box'],b['box'])>0.5
    assert merge_dets([a],[b])==[b]
    assert len(merge_dets([a],[detection(40)]))==2
    assert iou([0,0,0,0],[0,0,0,0])==0


def test_centroid_tracking_assignment_expiry_and_new_identity():
    tracker=Tracker(max_dist=90,max_gone=10)
    assert list(tracker.update([detection(0)],0))==[0]
    assert list(tracker.update([detection(5)],5))==[0]
    assert list(tracker.update([],15))==[0]
    assert tracker.update([],16)=={}
    assert list(tracker.update([detection(5)],17))==[1]


def test_nano_is_validated_and_unknown_models_rejected(tmp_path):
    assert JobRequest(kind='camera',detector='dfine_nano').detector=='dfine_nano'
    with pytest.raises(ValueError):DFine('untrusted_model')
    with pytest.raises(ValueError):process('missing.mp4',tmp_path,detector='untrusted_model')


def test_camera_api_accepts_nano_and_advertises_capability():
    from fastapi.testclient import TestClient
    from app.main import app
    client=TestClient(app)
    assert 'dfine_nano' in client.get('/api/health').json()['detectors']
    response=client.post('/api/jobs',json={'kind':'camera','detector':'dfine_nano','max_seconds':2})
    assert response.status_code==202
    job=response.json()
    assert job['request']['detector']=='dfine_nano'
    assert client.post('/api/jobs/'+job['id']+'/cancel').status_code==200
