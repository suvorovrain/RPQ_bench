#!/usr/bin/env python3
"""Cross-check exported inventories, exact oracles, and native iteration counts."""
import argparse
import json
from pathlib import Path

p=argparse.ArgumentParser();p.add_argument('root',type=Path);args=p.parse_args();root=args.root
manifest=json.loads((root/'native-results/manifest.json').read_text())
summary=json.loads((root/'native-results/summary.json').read_text())
assert len({r['key'] for r in manifest})==len(manifest)==len(summary)==139
assert {r['key'] for r in summary}=={r['key'] for r in manifest}
for r in summary:
    assert r['status']=='ok',r['key']
    data=[json.loads(s) for s in (root/'native-results'/r['key']/'stdout.jsonl').read_text().splitlines()]
    assert len(data)==r['runs']+r['warmups']
    assert all(d['nnz']==r['expected_nnz'] for d in data)
    if r['expected_pairs'] is not None:
        assert all(set(map(tuple,d['pairs']))==set(map(tuple,r['expected_pairs'])) for d in data)
depth=json.loads((root/'statistics-results/depths.json').read_text())
for dataset in ['cycle64','cycles2','chain64']:
    d=next(r for r in depth if r['dataset']==dataset and r['label']=='a')
    for op,kind in [('star_a','star'),('plus_a','plus')]:
        for n in [128,1000000]:
            for mask in ['masked','unmasked']:
                log=root/f'extra-results/{dataset}-{n}-{op}-{mask}.stderr'
                events=[json.loads(s[8:]) for s in log.read_text().splitlines() if s.startswith('PROFILE ')]
                assert len(events)==5
                assert all(e['iterations']==d[kind]['iterations'] for e in events),(dataset,op,n,mask)
models=json.loads((root/'statistics-results/model-comparison.json').read_text())
assert len(models)==206
assert len(json.loads((root/'statistics-results/sampling-trials.json').read_text()))==7776
assert len(json.loads((root/'large-sampling-results/trials.json').read_text()))==1344
assert len(json.loads((root/'extra-results/symbolic-identity-summary.json').read_text()))==4
assert all(r['exit_code']==0 for r in json.loads((root/'extra-results/thread-audit.json').read_text()))
result=dict(status='ok',native_jobs=len(summary),native_measured=sum(r['group']!='smoke' for r in summary),
            native_smoke=sum(r['group']=='smoke' for r in summary),extra_depth_jobs=24,
            model_cases=len(models),sampling_trials=9120)
(root/'verification.json').write_text(json.dumps(result,indent=2)+'\n')
print(json.dumps(result))
