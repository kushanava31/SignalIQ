"""Appendix 1 D: BTP, equal split and bounded Webster greens."""
import sumolib
from .junctions import JUNCTIONS

def btp(jid):
    j=JUNCTIONS[jid]
    return [p['baseline']-j['yellow'] for p in j['phases']]

def equal(jid):
    g=btp(jid)
    return [round(sum(g)/len(g))]*len(g)

def phase_flow_ratios(jid, netpath, scale=1.):
    j=JUNCTIONS[jid]
    net=sumolib.net.readNet(str(netpath))
    total=sum(w for _,_,w in j['movements'])
    apps=[{} for _ in j['phases']]
    for origin,dest,weight in j['movements']:
        path=net.getShortestPath(net.getEdge(origin),net.getEdge(dest))[0]
        if not path: raise ValueError(f'No route {origin} -> {dest}')
        ids=[e.getID() for e in path]
        cut=next(i for i,e in enumerate(ids) if any(e in ph['links'] for ph in j['phases']))
        edge=ids[cut]
        direction='s'
        if cut+1<len(ids):
            conns=net.getEdge(edge).getConnections(net.getEdge(ids[cut+1]))
            if conns: direction=conns[0].getDirection()
        for k,ph in enumerate(j['phases']):
            allow=ph['links'].get(edge)
            if allow is not None and (allow=='*' or direction in allow):
                apps[k][edge]=apps[k].get(edge,0)+j['total_vph']*scale*weight/total
                break
    return [max((v/(1500.*net.getEdge(e).getLaneNumber()) for e,v in app.items()),default=0) for app in apps]

def webster(jid,netpath,scale=1.,cmax=250):
    ratios=phase_flow_ratios(jid,netpath,scale)
    Y=sum(ratios)
    lost=len(ratios)*3+JUNCTIONS[jid]['ped_s']
    cycle=(1.5*lost+5)/(1-Y) if Y<.9 else cmax
    cycle=min(cmax,max(60,cycle))
    # Report code omits upper bound and division-by-zero handling.
    greens=[min(140,max(7,round((cycle-lost)*v/Y))) for v in ratios] if Y>0 else [7]*len(ratios)
    return greens,ratios
