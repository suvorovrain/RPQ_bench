#!/usr/bin/env python3
"""Finish the series sequentially, including retries of invalid padded input files."""
import json
import os
from pathlib import Path
import subprocess
import time

HERE=Path(__file__).resolve().parent
ROOT=HERE.parent

def main():
    pid=int(os.environ.get('RPQ_WAIT_PID','0'))
    if pid:
        while Path(f'/proc/{pid}').exists():
            status=Path(f'/proc/{pid}/stat').read_text().split()[2]
            if status=='Z':break
            time.sleep(5)
    for script in ['run_native.py','run_extra.py','run_statistics.py']:
        (ROOT/'followup-status.json').write_text(json.dumps(dict(stage=script,time=time.time())))
        subprocess.run(['python3',str(HERE/script)],check=True)
    (ROOT/'followup-status.json').write_text(json.dumps(dict(stage='complete',time=time.time())))

if __name__=='__main__':main()
