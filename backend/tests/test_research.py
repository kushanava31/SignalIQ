from pathlib import Path
import pytest
from algorithms import baselines,optimizers,simulate,emergency
from algorithms.junctions import JUNCTIONS

def test_baselines_follow_report():
    for j,btp,equal,webster in [('silk_board',[127,67,37],[77,77,77],[76,41,16]),('marathahalli',[107,97],[102,102],[68,41])]:
        assert baselines.btp(j)==btp
        assert baselines.equal(j)==equal
        assert baselines.webster(j,simulate.network_path(j))[0]==webster
    assert all(7<=g<=140 for g in baselines.webster('marathahalli',simulate.network_path('marathahalli'),1.44)[0])

@pytest.mark.parametrize('algorithm',[optimizers.ga,optimizers.qiea])
def test_optimizers_preserve_best_feasible_and_determinism(algorithm):
    history=[]
    def objective(x):return sum((g-60)**2 for g in x)
    result=algorithm(objective,[107,97],pop=10,gens=8,seed=7,log=lambda g,f,p:history.append(f))
    assert all(a>=b for a,b in zip(history,history[1:]))
    assert result[1]<=objective([107,97])
    assert all(7<=g<=140 for g in result[0])
    assert result==algorithm(objective,[107,97],pop=10,gens=8,seed=7)

@pytest.mark.parametrize('junction',['silk_board','marathahalli'])
def test_real_sumo_metric_and_reproducibility(junction,tmp_path):
    r=simulate.run(junction,baselines.btp(junction),tmp_path,seed=101,end=1800)
    repeat=simulate.run(junction,baselines.btp(junction),tmp_path,seed=101,end=1800)
    assert r==repeat
    assert r['inserted']>r['throughput']>0
    assert r['avg_wait_s']>0
    assert r['avg_wait_s']*r['inserted']==pytest.approx(r['mean_queue_veh']*1800)
    assert r['max_queue_veh']>=r['mean_queue_veh']
    assert r['sumo_version']=='SUMO 1.27.0'

def test_actual_emergency_priority_and_three_second_clearance(tmp_path):
    r=emergency.run(tmp_path,'priority_rec',42,'balanced',True)
    assert r['amb_wait_at_signal']==0
    assert r['amb_travel']>0
    for i,t in enumerate(r['transitions']):
        if t['to'].endswith('CLEARANCE'):
            assert r['transitions'][i+1]['t']-t['t']==3
    ns,ew=r['ns_indices'],r['ew_indices']
    for frame in r['replay']:
        assert not (any(frame['s'][i]=='G' for i in ns) and any(frame['s'][i]=='G' for i in ew))
