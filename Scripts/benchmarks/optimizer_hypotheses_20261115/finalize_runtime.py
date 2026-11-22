#!/usr/bin/env python3
"""Record final diagnostic binaries and libraries, retaining prior binary hashes."""
import hashlib
import json
from pathlib import Path

root=Path(__file__).resolve().parent.parent
file=root/'runtime.json';data=json.loads(file.read_text())
paths=[root/'probe',root/'probe-original',root/'model-probe/target/release/rpq-cost-probe',
       Path(__file__).parent/'native_probe.c',Path(__file__).parent/'prepared/provenance.json',
       Path('/home/suvorovrain/Projects/RPQ_bench/Databases/pathrex/target/release/build/pathrex-sys-a54babd55f6a906f/out/lib/libgraphblas.a')]
for path in paths:
    value=hashlib.sha256(path.read_bytes()).hexdigest();key=str(path)
    if data.get('files',{}).get(key) not in [None,value]:
        data.setdefault('prior_binary_hashes',{}).setdefault(key,[]).append(data['files'][key])
    data.setdefault('files',{})[key]=value
file.write_text(json.dumps(data,indent=2)+'\n')
