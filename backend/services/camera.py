"""Report camera detectors, centroid tracking, counts and 10-second demand bins."""
from pathlib import Path
import os
import time
import json
import hashlib
import importlib.metadata
import math
import cv2
import numpy as np

ROOT=Path(__file__).resolve().parents[1]
WEIGHTS=ROOT/'models'/'weights'
COCO={1:'bicycle',2:'car',3:'motorcycle',5:'bus',7:'truck'}
VEHICLES={'car','motorbike','bus','truck','bicycle'}

def iou(a,b):
    ax,ay,aw,ah=a;bx,by,bw,bh=b
    overlap=max(0,min(ax+aw,bx+bw)-max(ax,bx))*max(0,min(ay+ah,by+bh)-max(ay,by))
    union=aw*ah+bw*bh-overlap
    return overlap/union if union>0 else 0.

def merge_dets(a,b,threshold=.5):
    kept=[]
    for det in sorted(a+b,key=lambda d:-d['conf']):
        if all(iou(det['box'],old['box'])<threshold for old in kept):kept.append(det)
    return kept

class Tracker:
    def __init__(self,max_dist=90,max_gone=10):
        self.tracks={};self.next_id=0;self.max_dist=max_dist;self.max_gone=max_gone
    def update(self,detections,frame_idx):
        used=set()
        for tid,track in list(self.tracks.items()):
            best=None;distance=self.max_dist
            for i,det in enumerate(detections):
                if i in used:continue
                d=math.hypot(det['cx']-track['cx'],det['cy']-track['cy'])
                if d<distance:best=i;distance=d
            if best is not None:
                track.update(detections[best],last=frame_idx);used.add(best)
            elif frame_idx-track['last']>self.max_gone:del self.tracks[tid]
        for i,det in enumerate(detections):
            if i not in used:
                self.tracks[self.next_id]=dict(det,last=frame_idx,first=frame_idx)
                self.next_id+=1
        return self.tracks

class Yolo:
    def __init__(self):
        self.net=cv2.dnn.readNetFromDarknet(str(WEIGHTS/'yolov4-tiny.cfg'),str(WEIGHTS/'yolov4-tiny.weights'))
        self.net.setPreferableBackend(cv2.dnn.DNN_BACKEND_OPENCV)
        self.net.setPreferableTarget(cv2.dnn.DNN_TARGET_CPU)
        self.classes=(WEIGHTS/'coco.names').read_text().splitlines()
    def detect(self,frame,conf=.30):
        h,w=frame.shape[:2]
        self.net.setInput(cv2.dnn.blobFromImage(frame,1/255.,(416,416),swapRB=True,crop=False))
        outputs=self.net.forward(self.net.getUnconnectedOutLayersNames())
        boxes=[];scores=[];names=[]
        for output in outputs:
            for row in output:
                cid=int(np.argmax(row[5:]));score=float(row[5+cid])
                if score<conf or self.classes[cid] not in VEHICLES:continue
                cx,cy,bw,bh=row[0]*w,row[1]*h,row[2]*w,row[3]*h
                boxes.append([int(cx-bw/2),int(cy-bh/2),int(bw),int(bh)])
                scores.append(score);names.append(self.classes[cid])
        keep=cv2.dnn.NMSBoxes(boxes,scores,conf,.4)
        result=[]
        for i in np.array(keep).flatten() if len(keep) else []:
            x,y,bw,bh=boxes[i]
            result.append({'cls':names[i],'conf':scores[i],'box':[x,y,bw,bh],'cx':x+bw/2,'cy':y+bh/2})
        return result

DFINE_PRESETS={'dfine':'dfine_small_coco','dfine_nano':'dfine_nano_coco','ensemble':'dfine_small_coco'}

class DFine:
    def __init__(self,preset='dfine_small_coco'):
        if preset not in set(DFINE_PRESETS.values()):raise ValueError('Unsupported D-FINE preset')
        self.preset=preset
        os.environ.setdefault('TF_CPP_MIN_LOG_LEVEL','2')
        os.environ.setdefault('KERAS_BACKEND','tensorflow')
        from keras_hub.models import DFineObjectDetector
        local=WEIGHTS/preset
        self.detector=DFineObjectDetector.from_preset(str(local) if (local/'model.weights.h5').exists() else preset)
    def detect_batch(self,frames,conf=.3):
        # Fixed batch of five avoids the original detector NMS shape issue.
        rgb=[cv2.cvtColor(f,cv2.COLOR_BGR2RGB) for f in frames]
        batch=rgb+[rgb[-1]]*(5-len(rgb))
        pred=self.detector.predict(np.array(batch,dtype='float32'),verbose=0)
        result=[]
        for i in range(len(frames)):
            dets=[]
            for box,score,label in zip(pred['boxes'][i],pred['confidence'][i],pred['labels'][i]):
                label=int(label)
                if float(score)<conf or label not in COCO:continue
                x1,y1,x2,y2=map(float,box)
                dets.append({'cls':COCO[label],'conf':float(score),'box':[int(x1),int(y1),int(x2-x1),int(y2-y1)],'cx':(x1+x2)/2,'cy':(y1+y2)/2})
            result.append(dets)
        return result

def process(video,directory,detector='yolo',every=5,max_seconds=120,conf=.3,line_y=.88,progress=None):
    if detector not in ('yolo',*DFINE_PRESETS):raise ValueError('Unsupported detector')
    cap=cv2.VideoCapture(str(video))
    if not cap.isOpened():raise ValueError('Cannot decode uploaded video')
    fps=cap.get(cv2.CAP_PROP_FPS)
    if not math.isfinite(fps) or fps<=0:raise ValueError('Video has no valid frame rate')
    # Fixed 854x480 processing is the deployed YOLO resolution; preserve aspect ratio.
    source_w=int(cap.get(cv2.CAP_PROP_FRAME_WIDTH));source_h=int(cap.get(cv2.CAP_PROP_FRAME_HEIGHT))
    width=min(854,source_w);height=max(2,round(source_h*width/source_w)//2*2)
    yolo=Yolo() if detector in ('yolo','ensemble') else None
    dfine=DFine(DFINE_PRESETS[detector]) if detector in DFINE_PRESETS else None
    out=Path(directory);out.mkdir(parents=True,exist_ok=True)
    # Browser-decodable VP8 WebM from OpenCV's FFmpeg backend.
    writer=cv2.VideoWriter(str(out/'annotated.webm'),cv2.VideoWriter_fourcc(*'VP80'),fps/every,(width,height))
    if not writer.isOpened():cap.release();raise RuntimeError('VP8 video encoder unavailable')
    tracker=Tracker();timeline=[];crossings=[];previous={};buckets={};frame_idx=0;start=time.monotonic();pending=[]
    def flush():
        if not pending:return
        frames=[f for _,f in pending]
        lists=dfine.detect_batch(frames,conf) if dfine else [[] for _ in frames]
        for (idx,frame),dets in zip(pending,lists):
            if yolo:
                yd=yolo.detect(frame,conf)
                dets=merge_dets(yd,dets) if dfine else yd
            tracks=tracker.update(dets,idx)
            for tid,track in tracks.items():
                # Do not count a predicted/stale centroid as a new line crossing.
                if track['last']!=idx:continue
                side=int(track['cy']>height*line_y)
                if tid in previous and previous[tid]!=side:
                    crossings.append({'t':round(idx/fps,2),'track_id':tid,'cls':track['cls'],'dir':'down' if side else 'up'})
                previous[tid]=side
            visible={}
            for d in dets:visible[d['cls']]=visible.get(d['cls'],0)+1
            now=idx/fps
            timeline.append({'t':round(now,2),'visible':visible,'count':len(dets),'active':len(tracks),'crossings':len(crossings)})
            buckets.setdefault(int(now//10),[]).append(len(dets))
            for d in dets:
                x,y,w,h=d['box'];cv2.rectangle(frame,(x,y),(x+w,y+h),(0,255,140),2)
                cv2.putText(frame,d['cls'],(max(0,x),max(12,y-3)),cv2.FONT_HERSHEY_SIMPLEX,.4,(0,255,140),1)
            cv2.line(frame,(0,int(height*line_y)),(width,int(height*line_y)),(0,120,255),2)
            cv2.rectangle(frame,(0,0),(width,48),(0,0,0),-1)
            cv2.putText(frame,f'SignalIQ {detector} | visible-now:{len(dets)} | tracked:{tracker.next_id}',(8,19),cv2.FONT_HERSHEY_SIMPLEX,.45,(255,255,255),1)
            cv2.putText(frame,f'line-crossings:{len(crossings)} | RECORDED OFFLINE',(8,39),cv2.FONT_HERSHEY_SIMPLEX,.45,(255,255,255),1)
            writer.write(frame)
        pending.clear()
        if progress:progress(min(.99,frame_idx/(max_seconds*fps)),f'{len(timeline)} frames processed')
    try:
        while frame_idx<max_seconds*fps:
            ok,frame=cap.read()
            if not ok:break
            if frame_idx%every==0:
                frame=cv2.resize(frame,(width,height))
                pending.append((frame_idx,frame))
                if len(pending)==5:flush()
            frame_idx+=1
        flush()
    finally:writer.release();cap.release()
    if not timeline:raise ValueError('Video contains no decodable frames')
    mean=float(np.mean([x['count'] for x in timeline]))
    profile=[{'t':k*10,'mean_visible':float(np.mean(v)),'demand_index':float(np.mean(v))/mean if mean else 0.} for k,v in sorted(buckets.items())]
    result={'detector':detector,'frames_processed':len(timeline),'mean_visible':mean,'peak_visible':max(x['count'] for x in timeline),
            'fps':fps,'sampled_every':every,'resolution':[width,height],'elapsed_s':time.monotonic()-start,
            'unique_tracks':tracker.next_id,'line_crossings':len(crossings),'timeline':timeline,'crossings':crossings,
            'profile':profile,'video_file':'annotated.webm','scope':'recorded offline inference; detector counts, not accuracy or surveyed flow',
            'dfine_preset':dfine.preset if dfine else None}
    with Path(video).open('rb') as stream:result['input_sha256']=hashlib.file_digest(stream,'sha256').hexdigest()
    result['software']={name:importlib.metadata.version(name) for name in ['opencv-python-headless','numpy']}
    result['model_sha256']={}
    for model in ([WEIGHTS/'yolov4-tiny.weights'] if yolo else [])+([WEIGHTS/dfine.preset/'model.weights.h5'] if dfine else []):
        if model.exists():
            with model.open('rb') as stream:result['model_sha256'][model.name]=hashlib.file_digest(stream,'sha256').hexdigest()
    (out/'counts.json').write_text(json.dumps(result,indent=2),encoding='utf-8')
    return result
