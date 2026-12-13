"""Build the native engines in the staged experiment, using the existing server runtime."""
import argparse
import hashlib
import json
import shutil
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
OLD = "bb138745dee70efc4d7d1f1944d904e3187f494c"
PIN = "4a26b3be76c2a60a2deb80846bd8fc95b8b99919"


def command(*args, cwd=None):
    subprocess.run(args, cwd=cwd, check=True)


def pathrex(dest, name, rev):
    source = dest / "src" / name
    # The bundle contains git archives of each revision and its own LAGraph.
    if (source / "REVISION").read_text().strip() != rev:
        raise ValueError(f"{name}: source revision differs")
    result = source / "pathrex/src/rpq/rpqmatrix/result.rs"
    old = "Ok(self.reachable_target_count()? as usize)"
    new = "Ok(self.nnz as usize)"
    text = result.read_text()
    if old in text:
        result.write_text(text.replace(old, new))
    elif new not in text:
        raise ValueError("Unrecognised matrix result API")
    if name == "pathrex-old":
        driver = source / "pathrex/src/cli"
        current = dest / "src/pathrex/pathrex/src/cli"
        # Only backport raw sample persistence and per-sample alarms.
        for f in ("bench/runner.rs", "bench/error.rs"):
            shutil.copyfile(current / f, driver / f)
        args = driver / "args.rs"
        text = args.read_text()
        if "pub results_jsonl:" not in text:
            anchor = "    /// Optional checkpoint file path."
            assert text.count(anchor) == 1
            args.write_text(text.replace(anchor, "    #[arg(long)]\n    pub results_jsonl: Option<String>,\n\n" + anchor))
    runner = source / "pathrex/src/cli/bench/runner.rs"
    anchor = "    let mut results = Vec::with_capacity(queries.len());"
    text = runner.read_text()
    if "Wikidata GraphBLAS thread budget" not in text:
        assert text.count(anchor) == 1
        runner.write_text(text.replace(anchor, """    // Set the same execution budget after graph loading on both versions.
    let msg = std::ptr::null_mut();
    let (mut outer, mut inner) = (0, 0);
    unsafe {
        assert_eq!(crate::lagraph_sys::LAGraph_SetNumThreads(1, 16, msg), 0);
        assert_eq!(crate::lagraph_sys::LAGraph_GetNumThreads(&mut outer, &mut inner, msg), 0);
    }
    assert_eq!((outer, inner), (1, 16));
    eprintln!("Wikidata GraphBLAS thread budget: {outer} x {inner}");
""" + anchor))
    command("cargo", "build", "--release", "--features", "bench", "--locked", "-j", "8", cwd=source)
    shutil.copy2(source / "target/release/pathrex", dest / "bin" / name)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("directory", type=Path)
    parser.add_argument("--vendor", type=Path, help="Prebuilt GraphBLAS/LAGraph vendor directory")
    opt = parser.parse_args()
    dest = opt.directory.resolve()
    data = (dest / "data-root").resolve(strict=True)
    (dest / "bin").mkdir(exist_ok=True)
    for name, folder, executable in (("rpqmatrix", "rpq-matrix", "baseline_query"),
                                     ("gb", "rpq-matrix_GB", "baselineGB_query")):
        build = dest / "build" / name
        command("cmake", "-S", ROOT / "Databases" / folder, "-B", build,
                "-DCMAKE_POLICY_VERSION_MINIMUM=3.5", "-DRPQ_BENCH_VENDOR_DIR=" + str(opt.vendor or data / "vendor"))
        command("cmake", "--build", build, "--target", executable, "-j", "8")
        shutil.copy2(build / executable, dest / "bin" / name)
    sys.path.insert(0, str(ROOT))
    from Scripts.runners.ring.run import build_driver
    build_driver(dest / "bin", data / ".rpq-runtime", 600, lambda args: command(*args))
    for name, rev in (("pathrex", PIN), ("pathrex-old", OLD)):
        pathrex(dest, name, rev)
    artifacts = {name: hashlib.file_digest((dest / "bin" / name).open("rb"), "sha256").hexdigest()
                 for name in ("pathrex", "pathrex-old", "gb", "rpqmatrix", "ring-bench")}
    (dest / "binary-sha256.json").write_text(json.dumps(artifacts, indent=2))
