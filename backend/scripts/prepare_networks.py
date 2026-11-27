"""Rebuild supplied Silk Board source and approved Marathahalli OSM reconstruction."""
import sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
import json
import hashlib
import subprocess
from urllib.request import Request,urlopen
import sumolib
from algorithms.junctions import NETDIR,JUNCTIONS,binary,build_generated,OSM_EDGE_ALIASES

def prepare(download=False):
    NETDIR.mkdir(exist_ok=True)
    build_generated()
    build_generated(with_ramp=True)
    osm=NETDIR/'marathahalli.osm.xml'
    url='https://api.openstreetmap.org/api/0.6/map?bbox=77.699,12.950,77.713,12.963'
    if download or not osm.exists():
        osm.write_bytes(urlopen(Request(url,headers={'User-Agent':'SignalIQ research reconstruction'}),timeout=90).read())
    imported=NETDIR/'marathahalli_import.net.xml'
    command=[binary('netconvert'),'--osm-files',str(osm),'-o',str(imported),'--keep-edges.by-vclass','passenger','--geometry.remove','--ramps.guess','--junctions.join','--tls.guess','--tls.join','--no-turnarounds','true','--lefthand','true']
    subprocess.run(command,check=True,capture_output=True)
    net=sumolib.net.readNet(str(imported))
    j=JUNCTIONS['marathahalli']
    edges=set()
    for src,dst,_ in j['movements']:
        path=net.getShortestPath(net.getEdge(src),net.getEdge(dst))[0]
        if not path: raise RuntimeError(f'No OSM route {src} -> {dst}')
        edges.update(e.getID() for e in path)
    required=set(e for ph in j['phases'] for e in ph['links'])
    tls=[t for t in net.getTrafficLights() if required.issubset({c[0].getEdge().getID() for c in t.getConnections()})]
    if len(tls)!=1: raise RuntimeError('Documented approaches must share one TLS')
    for from_lane,to_lane,_ in tls[0].getConnections():
        edges.update([from_lane.getEdge().getID(),to_lane.getEdge().getID()])
    keep=NETDIR/'marathahalli.keep.txt'
    keep.write_text('\n'.join(sorted(edges)),encoding='utf-8')
    out=NETDIR/'marathahalli.net.xml'
    subprocess.run([binary('netconvert'),'--sumo-net-file',str(imported),'--keep-edges.input-file',str(keep),'-o',str(out),'--no-turnarounds','true'],check=True,capture_output=True)
    manifest={'status':'reconstructed; not exact historical network','source':url,'licence':'OpenStreetMap ODbL 1.0',
              'osm_sha256':hashlib.sha256(osm.read_bytes()).hexdigest(),'network_sha256':hashlib.sha256(out.read_bytes()).hexdigest(),
              'edge_aliases':OSM_EDGE_ALIASES,'tls':tls[0].getID(),'import_command':command,'kept_edges':sorted(edges),
              'scope':'documented routes and all study TLS connections; grade-separated unrelated traffic excluded'}
    (NETDIR/'reconstruction.json').write_text(json.dumps(manifest,indent=2),encoding='utf-8')
    print(json.dumps({'network':str(out),'edges':len(edges),'tls':tls[0].getID()}))

if __name__=='__main__': prepare('--download' in sys.argv)
