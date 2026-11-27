"""Transcribed from report Appendix 1 A; original geometry assets are separate."""
from pathlib import Path
import os
import subprocess
import sumolib
import xml.etree.ElementTree as ET

ROOT = Path(__file__).resolve().parents[1]
NETDIR = ROOT / 'networks'
MIX = [('bike', .3988), ('car', .4535), ('bus', .0730), ('auto', .0371), ('truck', .0367)]
JUNCTIONS = {
    'silk_board': {
        'name': 'Silk Board (Hosur Rd x ORR)', 'net': 'silk_board.net.xml', 'generated': True,
        'legs': {'W': 3, 'E': 3, 'S': 2, 'N': 2}, 'ped_s': 10, 'yellow': 3, 'approach_len': 250,
        'phases': [
            {'name': 'P1 BTM Layout + Bommanahalli left', 'baseline': 130, 'links': {'in_W': '*', 'in_S': 'l'}},
            {'name': 'P2 HSR Layout + Madiwala left', 'baseline': 70, 'links': {'in_E': '*', 'in_N': 'l'}},
            {'name': 'P3 Bommanahalli + Madiwala right/left', 'baseline': 40, 'links': {'in_S': 'rl', 'in_N': 'rl'}}],
        'movements': [('in_W','out_E',.65*130),('in_W','out_N',.15*130),('in_W','out_S',.20*130),
                      ('in_E','out_W',.65*70),('in_E','out_S',.15*70),('in_E','out_N',.20*70),
                      ('in_S','out_W',18.),('in_S','out_E',18.),('in_N','out_E',18.),('in_N','out_W',18.)],
        'total_vph': 4200,
    },
    'marathahalli': {
        'name': 'Marathahalli Bridge (Varthur Rd x ORR)', 'net': 'marathahalli.net.xml', 'generated': False,
        'ped_s': 15, 'yellow': 3, 'approach_len': 100, 'total_vph': 3000,
        'phases': [
            {'name':'P1 HAL + Kadubisenahalli left','baseline':110,'links':{'158623056#7':'*','88161799#3-AddedOffRampEdge':'*','1279028557#0':'l'}},
            {'name':'P2 Whitefield','baseline':100,'links':{'399000523#0':'*'}}],
        'movements': [('158623056#2','1086240291',110*.55),('158623056#2','133126061#0-AddedOnRampEdge',110*.45),
                      ('426988255#0','133126061#0-AddedOnRampEdge',100*.2),('426988255#0','1316838536#1',100*.8),
                      ('88161799#1','1316838536#1',35.)],
    }
}
RAMP_NODES = [('NWn',-257.6,192.9),('R1',-173.3,88.3),('R2',-16.1,-1.),('R3',63.7,13.1),('SVCe',361.6,-33.6)]
RAMP_EDGES = [
    ('rmp_A','NWn','R1',[(-257.6,192.9),(-173.3,88.3)]),
    ('rmp_B','R1','R2',[(-173.3,88.3),(-142.9,64.4),(-110.7,43.7),(-78.6,26.4),(-49.9,12.6),(-16.1,-1.)]),
    ('rmp_C','R2','R3',[(-16.1,-1.),(23.4,5.9),(63.7,13.1)]),
    ('svc_E','R3','SVCe',[(63.7,13.1),(111.2,18.),(163.4,20.1),(206.2,17.5),(211.4,17.3),(222.,16.3),(287.3,-1.4),(320.,-13.2),(354.8,-26.1),(361.6,-33.6)])]

# Current OSM import merges these segments differently from the unavailable 2026-10-05
# artifact. Both aliases were checked against the same incoming study TLS and routes.
OSM_EDGE_ALIASES={'158623056#7':'158623056#4','88161799#3-AddedOffRampEdge':'88161799#3'}
for _phase in JUNCTIONS['marathahalli']['phases']:
    _phase['links']={OSM_EDGE_ALIASES.get(k,k):v for k,v in _phase['links'].items()}

def binary(name):
    configured = os.getenv('NETCONVERT_BINARY' if name == 'netconvert' else 'SUMO_BINARY')
    if configured:
        return configured
    # eclipse-sumo wheels include executable files but are not always on PATH.
    import importlib.util
    spec = importlib.util.find_spec('sumo')
    if spec and spec.submodule_search_locations:
        for root in spec.submodule_search_locations:
            p = Path(root) / 'bin' / (name + ('.exe' if os.name == 'nt' else ''))
            if p.exists():
                return str(p)
    return sumolib.checkBinary(name)

def build_generated(jid='silk_board', with_ramp=False, directory=None):
    j = JUNCTIONS[jid]
    out = Path(directory or NETDIR)
    out.mkdir(parents=True, exist_ok=True)
    nodes = ET.Element('nodes')
    ET.SubElement(nodes,'node',id='C',x='0',y='0',type='traffic_light')
    dirs = {'N':(0,1),'E':(1,0),'S':(0,-1),'W':(-1,0)}
    edges = ET.Element('edges')
    for leg, lanes in j['legs'].items():
        x,y = dirs[leg]
        ET.SubElement(nodes,'node',id=leg+'n',x=str(x*j['approach_len']),y=str(y*j['approach_len']),type='priority')
        for eid,src,dst in [('in_'+leg,leg+'n','C'),('out_'+leg,'C',leg+'n')]:
            ET.SubElement(edges,'edge',id=eid,**{'from':src,'to':dst,'numLanes':str(lanes),'speed':'13.9'})
    if with_ramp:
        for nid,x,y in RAMP_NODES:
            ET.SubElement(nodes,'node',id=nid,x=str(x),y=str(y),type='priority')
        for eid,src,dst,shape in RAMP_EDGES:
            ET.SubElement(edges,'edge',id=eid,**{'from':src,'to':dst,'numLanes':'1','speed':'13.9','shape':' '.join(f'{x},{y}' for x,y in shape)})
    stem = 'silk_board_ramp' if with_ramp else jid
    nod,edg,net = [out / f'{stem}.{suffix}.xml' for suffix in ('nod','edg','net')]
    ET.ElementTree(nodes).write(nod,encoding='utf-8')
    ET.ElementTree(edges).write(edg,encoding='utf-8')
    subprocess.run([binary('netconvert'),'-n',str(nod),'-e',str(edg),'-o',str(net),'--no-turnarounds','true'],check=True,capture_output=True)
    return net

def write_routes(jid, netpath, seed, end, scale, directory, svc_split=0.):
    j=JUNCTIONS[jid]
    net=sumolib.net.readNet(str(netpath))
    root=ET.Element('routes')
    params={'car':(4.2,2.6,4.5,2.,13.9),'bike':(2.,3.2,4.5,1.,13.9),
            'auto':(2.8,2.,4.,1.2,13.9),'bus':(10.,1.4,4.,2.5,11.),'truck':(7.,1.2,4.,2.5,10.)}
    for kind,(length,accel,decel,gap,speed) in params.items():
        attrs=dict(id=kind,vClass='passenger',length=str(length),accel=str(accel),decel=str(decel),sigma='.5',minGap=str(gap),maxSpeed=str(speed))
        if kind=='bike': attrs['width']='.8'
        if kind=='auto': attrs['width']='1.4'
        ET.SubElement(root,'vType',**attrs)
    total=sum(w for _,_,w in j['movements'])
    n=0
    for origin,dest,weight in j['movements']:
        vph=j['total_vph']*scale*weight/total
        variants=[(origin,dest,1.)]
        if svc_split>0 and (origin,dest)==('in_N','out_E'):
            variants=[(origin,dest,1.-svc_split),('rmp_A','svc_E',svc_split)]
        for src,dst,fraction in variants:
            path=net.getShortestPath(net.getEdge(src),net.getEdge(dst))[0]
            if not path: raise ValueError(f'No route {src} -> {dst} in supplied network')
            for kind,share in MIX:
                v=vph*fraction*share
                if v<.5: continue
                flow=ET.SubElement(root,'flow',id=f'f{n}',type=kind,begin='0',end=str(end),probability=f'{min(.99,v/3600):.6f}',departLane='best',departSpeed='max')
                ET.SubElement(flow,'route',edges=' '.join(e.getID() for e in path))
                n+=1
    p=Path(directory)/f'routes_{seed}.rou.xml'
    ET.ElementTree(root).write(p,encoding='utf-8')
    return p
