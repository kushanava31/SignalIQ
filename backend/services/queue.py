import subprocess
import sys
import threading
import time
import sqlite3
from config.settings import ROOT,JOBS,JOB_TIMEOUT
from . import storage

class Queue:
    def __init__(self):self.stop=threading.Event();self.thread=None
    def start(self):
        storage.initialize();storage.recover()
        self.thread=threading.Thread(target=self.loop,daemon=True);self.thread.start()
    def close(self):
        self.stop.set()
        if self.thread:self.thread.join(timeout=8)
    def loop(self):
        while not self.stop.is_set():
            try:jid=storage.claim()
            except sqlite3.Error:
                self.stop.wait(2);continue
            if not jid:self.stop.wait(.5);continue
            with (JOBS/jid/'execution.log').open('w',encoding='utf-8') as log:
                try:proc=subprocess.Popen([sys.executable,'-m','app.worker',jid],cwd=ROOT,stdout=log,stderr=subprocess.STDOUT,start_new_session=sys.platform!='win32')
                except OSError as exc:
                    storage.finish(jid,'failed','Worker could not start',str(exc));continue
                start=time.monotonic()
                while proc.poll() is None:
                    timed_out=time.monotonic()-start>JOB_TIMEOUT
                    cancelled=storage.get(jid)['status']=='cancelled'
                    if self.stop.is_set() or timed_out or cancelled:
                        # Kill the complete process tree on Windows, including socket SUMO.
                        if sys.platform=='win32':subprocess.run(['taskkill','/PID',str(proc.pid),'/T','/F'],capture_output=True)
                        else:
                            import os,signal
                            try:os.killpg(proc.pid,signal.SIGTERM)
                            except ProcessLookupError:pass
                        proc.wait(timeout=5)
                        if not cancelled:storage.update(jid,status='failed',error='Job timed out' if timed_out else 'Backend stopped during execution')
                        break
                    self.stop.wait(.5)
                job=storage.get(jid)
                if job['status']=='running':storage.update(jid,status='failed',error=f'Worker exited with code {proc.returncode}; see execution.log')
