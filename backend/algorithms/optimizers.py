"""Report Appendix 1 C. Classical GA and quantum-inspired EA (no quantum hardware)."""
import math
import random
import numpy as np

MIN_G,MAX_G=7,140

def clip(g):
    return [int(min(MAX_G,max(MIN_G,round(x)))) for x in g]

def ga(evaluate,init,pop=10,gens=8,seed=7,log=None):
    rng=random.Random(seed)
    n=len(init)
    P=[clip(init)]+[clip([rng.randint(MIN_G,MAX_G) for _ in range(n)]) for _ in range(pop-1)]
    cache={}
    def f(x):
        k=tuple(x)
        if k not in cache: cache[k]=evaluate(x)
        return cache[k]
    best=None
    for gen in range(gens):
        scores=sorted(((f(x),x) for x in P),key=lambda t:t[0])
        if best is None or scores[0][0]<best[0]: best=scores[0]
        if log: log(gen,best[0],best[1])
        new=[list(x) for _,x in scores[:2]]
        while len(new)<pop:
            a=min(rng.sample(scores,3),key=lambda t:t[0])[1]
            b=min(rng.sample(scores,3),key=lambda t:t[0])[1]
            w=rng.random()
            child=[w*x+(1-w)*y for x,y in zip(a,b)]
            child=[c+rng.gauss(0,8) if rng.random()<.3 else c for c in child]
            new.append(clip(child))
        P=new
    return list(best[1]),float(best[0])

def qiea(evaluate,init,pop=10,gens=8,seed=7,log=None,bits=6):
    rng=np.random.default_rng(seed)
    n=len(init)
    theta=np.full((pop,n*bits),math.pi/4)
    cache={}
    def decode(b):
        return clip([MIN_G+(MAX_G-MIN_G)*int(''.join(str(int(x)) for x in b[i*bits:(i+1)*bits]),2)/(2**bits-1) for i in range(n)])
    def f(x):
        k=tuple(x)
        if k not in cache: cache[k]=evaluate(x)
        return cache[k]
    best_x=clip(init)
    best_f=f(best_x)
    ib=[]
    for g in best_x:
        v=round((g-MIN_G)/(MAX_G-MIN_G)*(2**bits-1))
        ib.extend(int(c) for c in format(v,f'0{bits}b'))
    best_bits=np.array(ib)
    for gen in range(gens):
        obs=[(rng.random(theta[p].shape)<np.sin(theta[p])**2).astype(int) for p in range(pop)]
        xs=[decode(o) for o in obs]
        fs=[f(x) for x in xs]
        k=int(np.argmin(fs))
        if fs[k]<best_f: best_f,best_x,best_bits=fs[k],xs[k],obs[k].copy()
        if log: log(gen,float(best_f),best_x)
        for p in range(pop):
            if fs[p]>best_f:
                theta[p]+=.05*math.pi*(best_bits-obs[p])
                theta[p]=np.clip(theta[p],.05,math.pi/2-.05)
        mutation=rng.random(theta.shape)<.01
        theta[mutation]=math.pi/2-theta[mutation]
    return best_x,float(best_f)
