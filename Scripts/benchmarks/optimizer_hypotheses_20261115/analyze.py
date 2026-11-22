#!/usr/bin/env python3
"""Summarize complete records without treating failures as zero-time results."""
import argparse
import collections
import csv
import json
from pathlib import Path
import re
import statistics

def write_csv(path,rows):
    if not rows:return
    keys=list(dict.fromkeys(k for r in rows for k in r))
    with path.open('w',newline='') as f:
        w=csv.DictWriter(f,fieldnames=keys);w.writeheader();w.writerows(rows)

def main():
    p=argparse.ArgumentParser();p.add_argument('root',type=Path);args=p.parse_args();root=args.root
    manifest=json.loads((root/'native-results/manifest.json').read_text())
    native=[json.loads(p.read_text()) for job in manifest
            if (p:=root/'native-results'/job['key']/'record.json').exists()]
    timings=[];profiles=[]
    for r in native:
        if r['group']=='smoke':continue
        timing={k:v for k,v in r.items() if k not in ['samples','expected_pairs','env']}
        timing['exact_pair_verification']=r['expected_pairs'] is not None
        logfile=root/'native-results'/r['key']/'stderr.log'
        text=logfile.read_text()
        match=re.search(r'Maximum resident set size \(kbytes\): (\d+)',text)
        timing['peak_rss_gib']=int(match[1])/1024**2 if match else None
        timings.append(timing)
        if r['status']!='ok':continue
        events=[json.loads(line[8:]) for line in text.splitlines() if line.startswith('PROFILE ')]
        perrun=len(events)//(r['runs']+r['warmups'])
        assert perrun*(r['runs']+r['warmups'])==len(events)
        events=events[perrun*r['warmups']:]
        for node in sorted({e['node'] for e in events}):
            group=[e for e in events if e['node']==node]
            profiles.append(dict(key=r['key'],node=node,op=group[0]['op'],
                **{field:statistics.mean(e[field] for e in group) for field in ['init_ms','loop_ms','append_ms','exclusive_ms','iterations','nnz']}))
    write_csv(root/'native-timings.csv',timings);write_csv(root/'operator-profiles.csv',profiles)
    (root/'native-timings.json').write_text(json.dumps(timings,indent=2)+'\n')
    (root/'operator-profiles.json').write_text(json.dumps(profiles,indent=2)+'\n')
    if (root/'statistics-results/model-comparison.json').exists():
        rows=json.loads((root/'statistics-results/model-comparison.json').read_text())
        write_csv(root/'cardinality-errors.csv',[{k:(json.dumps(v) if isinstance(v,(dict,list)) else v) for k,v in r.items()} for r in rows])
    print(json.dumps(dict(native_cases=len(timings),native_ok=sum(r['status']=='ok' for r in timings),profiles=len(profiles))))

if __name__=='__main__':main()
