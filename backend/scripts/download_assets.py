"""Fetch the documented public assets; no API keys required."""
import sys
import json
import hashlib
import argparse
from pathlib import Path
from urllib.request import Request,urlopen
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from config.settings import ROOT,DATA

def fetch(url,path):
    if path.exists():return
    path.parent.mkdir(parents=True,exist_ok=True)
    temp=path.with_suffix(path.suffix+'.download')
    with urlopen(Request(url,headers={'User-Agent':'SignalIQ/1.0 academic traffic simulation'}),timeout=180) as source,temp.open('wb') as out:
        while chunk:=source.read(1024*1024):out.write(chunk)
    temp.replace(path)
    print(path.name,'downloaded')

def main():
    parser=argparse.ArgumentParser();parser.add_argument('--models',action='store_true');parser.add_argument('--dfine',action='store_true');parser.add_argument('--dfine-nano',action='store_true');parser.add_argument('--footage',action='store_true');args=parser.parse_args()
    if args.models:
        weights=ROOT/'models/weights'
        for name,url in {
            'yolov4-tiny.cfg':'https://raw.githubusercontent.com/AlexeyAB/darknet/master/cfg/yolov4-tiny.cfg',
            'coco.names':'https://raw.githubusercontent.com/AlexeyAB/darknet/master/data/coco.names',
            'yolov4-tiny.weights':'https://github.com/AlexeyAB/darknet/releases/download/yolov4/yolov4-tiny.weights'}.items():fetch(url,weights/name)
        (weights/'checksums.json').write_text(json.dumps({p.name:hashlib.sha256(p.read_bytes()).hexdigest() for p in weights.iterdir() if p.suffix in ('.cfg','.names','.weights')},indent=2))
    for enabled,preset in [(args.dfine,'dfine_small_coco'),(args.dfine_nano,'dfine_nano_coco')]:
        if not enabled:continue
        from services.camera import DFine
        detector=DFine(preset)
        destination=ROOT/'models/weights'/preset
        if not (destination/'model.weights.h5').exists():
            detector.detector.save_to_preset(str(destination))
        print(preset,'downloaded and saved inside project')
    if args.footage:
        url='https://commons.wikimedia.org/w/api.php?action=query&format=json&prop=imageinfo&iiprop=url%7Cextmetadata&titles=File%3ATrinity_circle%2C_Bangalore_%282025%29.webm'
        req=Request(url,headers={'User-Agent':'SignalIQ/1.0 academic traffic simulation'})
        d=json.load(urlopen(req,timeout=90))
        info=next(iter(d['query']['pages'].values()))['imageinfo'][0]
        (DATA/'footage_source.json').write_text(json.dumps(info,indent=2),encoding='utf-8')
        fetch(info['url'],DATA/'trinity_circle_2025.webm')

if __name__=='__main__':main()
