import os
import sys
import tempfile
from pathlib import Path

sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
_data=tempfile.TemporaryDirectory(prefix='signaliq-tests-')
os.environ['SIGNALIQ_DATA_DIR']=_data.name
os.environ['SIGNALIQ_API_TOKEN']=''
from services import storage
storage.initialize()
