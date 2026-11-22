from pathlib import Path
import subprocess
import json
import os
import shutil

here=Path(__file__).resolve().parent
root=Path(os.environ.get('RPQ_EXPERIMENT_ROOT',str(here.parent)))
crate=root/'model-probe';(crate/'src').mkdir(parents=True,exist_ok=True)
(crate/'Cargo.toml').write_text('[package]\nname="rpq-cost-probe"\nversion="0.1.0"\nedition="2024"\n[dependencies]\negg="=0.10.0"\nserde_json="1"\n')
if (here/'prepared/model-Cargo.lock').exists():
    shutil.copyfile(here/'prepared/model-Cargo.lock',crate/'Cargo.lock')
(crate/'src/main.rs').write_text('mod plan;\nmod cost;\nfn main(){ cost::probe_main(); }\n')
(crate/'src/plan.rs').write_text((here/'prepared/plan.rs').read_text())
(crate/'src/cost.rs').write_text((here/'prepared/cost.rs').read_text()+'\n'+(here/'model_probe.rs').read_text())
cmd=['cargo','build','--release','--offline','--manifest-path',str(crate/'Cargo.toml')]
(root/'model-build-command.json').write_text(json.dumps(cmd))
with (root/'model-build.log').open('w') as log:subprocess.run(cmd,stdout=log,stderr=subprocess.STDOUT,check=True)
