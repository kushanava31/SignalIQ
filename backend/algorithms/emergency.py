"""Report ambulance experiment, with explicit clearance state transitions."""
from pathlib import Path
import math
import subprocess
import xml.etree.ElementTree as ET
from .junctions import NETDIR,binary
from .simulate import get_traci,start_sumo

def prepare_network():
    nodes=ET.Element('nodes'); edges=ET.Element('edges')
    ET.SubElement(nodes,'node',id='J',x='0',y='0',type='traffic_light')
    # 300m legs recovered from initial vehicle coordinates in the deployed replay.
    for d,(x,y) in {'N':(0,300),'S':(0,-300),'E':(300,0),'W':(-300,0)}.items():
        ET.SubElement(nodes,'node',id=d,x=str(x),y=str(y),type='priority')
        for eid,src,dst in [(d+'2J',d,'J'),('J2'+d,'J',d)]:
            ET.SubElement(edges,'edge',id=eid,**{'from':src,'to':dst,'numLanes':'2','speed':'16'})
    NETDIR.mkdir(exist_ok=True)
    nod=NETDIR/'ambulance.nod.xml';edg=NETDIR/'ambulance.edg.xml';net=NETDIR/'ambulance.net.xml'
    ET.ElementTree(nodes).write(nod,encoding='utf-8');ET.ElementTree(edges).write(edg,encoding='utf-8')
    subprocess.run([binary('netconvert'),'-n',str(nod),'-e',str(edg),'-o',str(net),'--no-turnarounds','true','--offset.disable-normalization','--lefthand'],check=True,capture_output=True)
    return net

def run(directory,ctrl='priority_rec',seed=42,scenario='balanced',capture_replay=True):
    traci=get_traci()
    net=NETDIR/'ambulance.net.xml'
    if not net.exists(): net=prepare_network()
    flow={'balanced':{'N':400,'S':400,'E':400,'W':400},'heavy':{'N':700,'S':700,'E':700,'W':700},'asymmetric':{'N':800,'S':800,'E':300,'W':300}}[scenario]
    root=ET.Element('routes')
    ET.SubElement(root,'vType',id='car',accel='2.6',decel='4.5',length='5',maxSpeed='16',color='0.2,0.8,0.9')
    ET.SubElement(root,'vType',id='ambulance',accel='3',decel='5',length='6.5',maxSpeed='25',speedFactor='1.3',color='1,0,0',guiShape='emergency')
    for src,dst in [('W','E'),('E','W'),('N','S'),('S','N')]:
        rid=f'{src.lower()}2{dst.lower()}'
        ET.SubElement(root,'route',id=rid,edges=f'{src}2J J2{dst}')
        ET.SubElement(root,'flow',id='f_'+rid,type='car',route=rid,begin='0',end='420',vehsPerHour=str(flow[src]))
    ET.SubElement(root,'vehicle',id='ambulance',type='ambulance',route='w2e',depart='60')
    route=Path(directory)/'ambulance.rou.xml'
    ET.ElementTree(root).write(route,encoding='utf-8')
    start_sumo([binary('sumo'),'-n',str(net),'-r',str(route),'--seed',str(seed),'--no-step-log','true','--no-warnings','true','--waiting-time-memory','10000'])
    try:
        links=traci.trafficlight.getControlledLinks('J')
        ns=[i for i,l in enumerate(links) if l[0][0].rsplit('_',1)[0] in ('N2J','S2J')]
        ew=[i for i in range(len(links)) if i not in ns]
        def state(direction,ch='G'):
            return ''.join(ch if i in (ns if direction=='NS' else ew) else 'r' for i in range(len(links)))
        def queues():
            return {d:sum(traci.lane.getLastStepHaltingNumber(f'{d}2J_{i}') for i in range(2)) for d in 'NSEW'}
        cycle=[('NS',30),('NSY',3),('EW',30),('EWY',3)]
        ci=0;remaining=30;mode='NORMAL';triggered=False; clearance=0;pending=[];recovery_time=0
        current=state('NS');traci.trafficlight.setRedYellowGreenState('J',current)
        departed=arrived=None;amb_stop=0;waits={};maxq=0;arrived_total=0;frames=[];transitions=[]
        # Set the state before each 1s interval, then record the state used during it.
        for t in range(1,421):
            traci.simulationStep()
            ids=traci.vehicle.getIDList()
            if 'ambulance' in traci.simulation.getDepartedIDList(): departed=t
            if 'ambulance' in traci.simulation.getArrivedIDList(): arrived=t
            arrived_total+=traci.simulation.getArrivedNumber()
            pos=traci.vehicle.getPosition('ambulance') if 'ambulance' in ids else None
            if pos and math.hypot(*pos)<120 and traci.vehicle.getSpeed('ambulance')<1:amb_stop+=1
            for vid in ids:
                if vid!='ambulance':waits[vid]=waits.get(vid,0)+int(traci.vehicle.getSpeed(vid)<.1)
            q=queues();maxq=max(maxq,sum(q.values()))
            if capture_replay:
                frames.append({'t':t,'m':mode,'s':current,'q':q,'v':[[vid,*[round(x,1) for x in traci.vehicle.getPosition(vid)],round(traci.vehicle.getAngle(vid),1),int(vid=='ambulance')] for vid in ids]})
            old_mode=mode
            if ctrl!='baseline' and not triggered and pos and math.hypot(*pos)<150 and pos[0]<5:
                triggered=True;mode='CLEARANCE';clearance=3
                current=''.join('y' if c in 'Gg' else 'r' for c in current)
            elif mode=='CLEARANCE':
                clearance-=1
                if clearance==0:mode='EMERGENCY';current=state('EW')
            elif mode=='EMERGENCY':
                if pos is None or pos[0]>20:
                    if ctrl=='priority_rec':
                        grouped=[('NS',q['N']+q['S']),('EW',q['E']+q['W'])]
                        pending=[(d,min(30,max(8,3*n))) for d,n in sorted(grouped,key=lambda x:-x[1])]
                        mode='RECOVERY_CLEARANCE';clearance=3
                        current=''.join('y' if c in 'Gg' else 'r' for c in current)
                    else:
                        mode='RESUME_CLEARANCE';clearance=3
                        current=''.join('y' if c in 'Gg' else 'r' for c in current)
            elif mode in ('RECOVERY_CLEARANCE','RESUME_CLEARANCE'):
                clearance-=1
                if clearance==0:
                    if pending:
                        d,recovery_time=pending.pop(0);mode='RECOVERY';current=state(d)
                    else:mode='NORMAL';ci=0;remaining=30;current=state('NS')
            elif mode=='RECOVERY':
                recovery_time-=1
                if recovery_time==0:
                    mode='RECOVERY_CLEARANCE';clearance=3
                    current=''.join('y' if c in 'Gg' else 'r' for c in current)
            else:
                remaining-=1
                if remaining==0:
                    ci=(ci+1)%4;direction,remaining=cycle[ci]
                    current=state(direction[:2],'y' if direction.endswith('Y') else 'G')
            if old_mode!=mode:transitions.append({'t':t,'from':old_mode,'to':mode})
            traci.trafficlight.setRedYellowGreenState('J',current)
        return {'ctrl':ctrl,'seed':seed,'scenario':scenario,'amb_travel':arrived-departed if arrived is not None and departed is not None else None,
                'amb_wait_at_signal':amb_stop,'avg_wait_regular':sum(waits.values())/len(waits) if waits else None,
                'max_queue':maxq,'arrived':arrived_total,'replay':frames,'ns_indices':ns,'ew_indices':ew,'transitions':transitions,
                'network_status':'reconstructed from deployed 300m-leg replay; synthetic test junction',
                'controller_note':'full 3-second clearance between conflicting greens, including recovery/resume'}
    finally:traci.close()
