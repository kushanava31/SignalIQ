import sys
import json
from services import storage
from config.settings import JOBS

def main(jid):
    job=storage.get(jid)
    try:
        if job['kind']!='camera':
            # SUMO's Windows DLLs must load before NumPy/OpenCV DLLs.
            from algorithms.simulate import get_traci
            get_traci()
        from services.experiments import execute
        result=execute(jid,job['request'])
        path=JOBS/jid/'result.json'
        temporary=path.with_suffix('.tmp')
        temporary.write_text(json.dumps(result,allow_nan=False),encoding='utf-8')
        temporary.replace(path)
        storage.finish(jid,'succeeded','Completed actual computation')
    except Exception as exc:
        storage.finish(jid,'failed','Computation failed',f'{type(exc).__name__}: {exc}')
        raise

if __name__=='__main__':main(sys.argv[1])
