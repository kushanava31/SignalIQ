import multiprocessing
import pytest
from concurrent.futures import ProcessPoolExecutor
from algorithms.simulate import get_traci
from services.experiments import _episode

@pytest.mark.parametrize('engine',['native','socket'])
def test_isolated_seed_processes_load_and_execute_sumo(tmp_path,monkeypatch,engine):
    if engine=='socket':monkeypatch.setenv('SIGNALIQ_SUMO_ENGINE','socket')
    else:monkeypatch.delenv('SIGNALIQ_SUMO_ENGINE',raising=False)
    args=[]
    for seed in [1,2,3]:
        directory=tmp_path/str(seed);directory.mkdir()
        args.append(('silk_board',[127,67,37],str(directory),seed,1.,60))
    with ProcessPoolExecutor(max_workers=3,mp_context=multiprocessing.get_context('spawn'),initializer=get_traci) as pool:
        results=list(pool.map(_episode,args))
    assert [r['seed'] for r in results]==[1,2,3]
    assert all(r['inserted']>0 and r['sumo_version']=='SUMO 1.27.0' for r in results)
    assert all(r['engine']==('libsumo' if engine=='native' else 'traci') for r in results)
