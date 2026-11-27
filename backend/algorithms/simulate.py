"""Actual SUMO microscopic evaluation, based on report Appendix 1 B."""
import hashlib
import os
import sys
import tempfile
import time
import uuid
from contextlib import contextmanager
from pathlib import Path
import sumolib
_dll_directory=None
_engine=None
def get_traci():
    global _engine,_dll_directory
    if _engine is not None:return _engine
    # OpenCV and SUMO bundle different native DLLs on Windows. Keep the API
    # process free of libsumo; isolated simulation workers load it before OpenCV.
    socket=os.getenv('SIGNALIQ_SUMO_ENGINE')=='socket' or (os.name=='nt' and 'cv2' in sys.modules)
    if not socket:
        if os.name=='nt':
            try:
                import sumo
                _dll_directory=os.add_dll_directory(str(Path(sumo.__file__).parent/'bin'))
            except (ImportError,FileNotFoundError,OSError):pass
        try:
            import libsumo
            _engine=libsumo
        except ImportError:pass
    if _engine is None:
        import traci
        _engine=traci
    return _engine
from .junctions import JUNCTIONS, NETDIR, binary, write_routes

def methodology_hash():
    digest=hashlib.sha256()
    for name in ['junctions.py','baselines.py','optimizers.py','simulate.py']:
        digest.update((Path(__file__).parent/name).read_bytes())
    return digest.hexdigest()

@contextmanager
def _socket_start_lock():
    path=Path(tempfile.gettempdir())/'signaliq-traci-start.lock'
    with path.open('a+b') as stream:
        if stream.tell()==0:stream.write(b'0');stream.flush()
        stream.seek(0)
        if os.name=='nt':
            import msvcrt
            msvcrt.locking(stream.fileno(),msvcrt.LK_LOCK,1)
        else:
            import fcntl
            fcntl.flock(stream.fileno(),fcntl.LOCK_EX)
        try:yield
        finally:
            stream.seek(0)
            if os.name=='nt':msvcrt.locking(stream.fileno(),msvcrt.LK_UNLCK,1)
            else:fcntl.flock(stream.fileno(),fcntl.LOCK_UN)

def start_sumo(cmd):
    engine=get_traci()
    if engine.__name__=='libsumo':engine.start(cmd);return engine
    # Serialize socket allocation/startup, not simulation execution. TraCI's
    # free-port selection otherwise races when independent seeds start together.
    with _socket_start_lock():
        for attempt in range(3):
            try:
                engine.start(cmd,label='signaliq-'+uuid.uuid4().hex,numRetries=2)
                return engine
            except (OSError,engine.exceptions.FatalTraCIError):
                try:engine.close(wait=False)
                except Exception:pass
                if attempt==2:raise
                time.sleep(.1*(attempt+1))

def link_table(net,tid):
    rows=[]
    for c in net.getTLS(tid).getConnections():
        fe,te=c[0].getEdge(),c[1].getEdge()
        con=[x for x in fe.getConnections(te) if x.getFromLane()==c[0] and x.getToLane()==c[1]]
        rows.append((c[2],fe.getID(),con[0].getDirection() if con else 's'))
    return rows

def build_logic(jid,rows,greens,nlinks):
    j=JUNCTIONS[jid]
    phases=[]
    for ph,g in zip(j['phases'],greens):
        def state(col):
            s=['r']*nlinks
            for idx,eid,direction in rows:
                allow=ph['links'].get(eid)
                if allow is not None and (allow=='*' or direction in allow):
                    s[idx]=col if direction!='l' or col!='G' else 'g'
            return ''.join(s)
        phases.extend([(g,state('G')),(j['yellow'],state('y'))])
    phases.append((j['ped_s'],'r'*nlinks))
    return phases

def network_path(jid,ramp=False):
    return NETDIR/('silk_board_ramp.net.xml' if ramp else JUNCTIONS[jid]['net'])

def run(jid,greens,directory,seed=1,scale=1.,end=1800,ramp=False,svc_split=0.,replay=False):
    traci=get_traci()
    path=network_path(jid,ramp)
    if not path.exists(): raise FileNotFoundError(f'Required network missing: {path.name}; run scripts/prepare_networks.py')
    net=sumolib.net.readNet(str(path),withPrograms=True)
    tls=net.getTrafficLights()
    required=set(e for ph in JUNCTIONS[jid]['phases'] for e in ph['links'])
    candidates=[t for t in tls if required.intersection(c[0].getEdge().getID() for c in t.getConnections())]
    if len(candidates)!=1: raise ValueError(f'Expected one study signal controller, found {len(candidates)}')
    tid=candidates[0].getID()
    rows=link_table(net,tid)
    missing=required-set(r[1] for r in rows)
    if missing: raise ValueError(f'Network is missing documented controlled edges: {sorted(missing)}')
    route=write_routes(jid,path,seed,end,scale,directory,svc_split)
    cmd=[binary('sumo'),'-n',str(path),'-r',str(route),'--seed',str(seed),'--no-step-log','true','--no-warnings','true','--time-to-teleport','-1','--collision.action','none']
    start_sumo(cmd)
    try:
        nlinks=max(r[0] for r in rows)+1
        phases=[traci.trafficlight.Phase(d,s) for d,s in build_logic(jid,rows,greens,nlinks)]
        traci.trafficlight.setProgramLogic(tid,traci.trafficlight.Logic('opt',0,0,phases))
        traci.trafficlight.setProgram(tid,'opt')
        incoming=sorted(set(r[1] for r in rows))
        watch=set(incoming)
        for eid in incoming:
            cur=net.getEdge(eid)
            for _ in range(6):
                previous=[p for p in cur.getIncoming() if p.getFunction()=='']
                if not previous: break
                cur=max(previous,key=lambda x:x.getLaneNumber())
                watch.add(cur.getID())
        total=inserted=arrived=maxq=0
        series=[]; frames=[]; service=set()
        for t in range(end):
            traci.simulationStep()
            inserted+=traci.simulation.getDepartedNumber()
            arrived+=traci.simulation.getArrivedNumber()
            h=sum(traci.edge.getLastStepHaltingNumber(e) for e in watch)
            total+=h; maxq=max(maxq,h)
            if ramp: service.update(traci.edge.getLastStepVehicleIDs('svc_E'))
            if t%10==0: series.append([t+1,h])
            if replay and t%2==0:
                vehicles=[]
                for vid in traci.vehicle.getIDList():
                    x,y=traci.vehicle.getPosition(vid)
                    vehicles.append([vid,round(x,2),round(y,2),round(traci.vehicle.getAngle(vid),1),traci.vehicle.getTypeID(vid)])
                frames.append({'t':t+1,'s':traci.trafficlight.getRedYellowGreenState(tid),'v':vehicles})
        result={'avg_wait_s':total/max(1,inserted),'max_queue_veh':maxq,'throughput':arrived,'inserted':inserted,
                'mean_queue_veh':total/end,'queue_series':series,'unfinished':inserted-arrived,
                'sumo_version':traci.getVersion()[1], 'network_sha256':hashlib.sha256(path.read_bytes()).hexdigest(),
                'engine':traci.__name__,
                'research_source_sha256':methodology_hash(),
                'metric':'watched approach halting vehicle-seconds / inserted vehicles',
                'network_status':'reconstructed from current OSM' if jid=='marathahalli' else 'report source generator',
                'greens':greens,'seed':seed,'scale':scale,'duration':end}
        if ramp: result['svc_E_vehicles']=len(service)
        if replay:
            result['replay']=frames
            result['network_shapes']=[{'id':e.getID(),'shape':e.getShape(),'lanes':e.getLaneNumber()} for e in net.getEdges()]
            result['signal_positions']=[{'index':c[2],'point':c[0].getShape()[-1]} for c in net.getTLS(tid).getConnections()]
        return result
    finally:
        traci.close()
