# PathRex

[Prepare RPQBench](../../Scripts/converters/README.md#rpqbench) first. [Build PathRex](build-native.md#pathrex). Set `competitors.pathrex.optimizer` in the config (default `pang-hybrid`).

```bash
Scripts/runners/run_rpq250k --engines pathrex --name pathrex-smoke
```

**Inputs.** Reads `pathrex/vertices.txt`, `edges.txt` and one matrix per label. `pathrex.txt` contains `id,pattern` lines. The stock CLI counts distinct targets.

**Timing.** Use `total_ns` from the fixed-run CLI for preparation plus execution. The adapter exposes `ffi_only_ns` as an auxiliary series. The current CLI measures it in separate runs, so the two arrays cannot be subtracted element by element to estimate preparation time.

[Adapter](../../Scripts/runners/pathrex/run.py) · [Run options](../../Scripts/runners/README.md) · [All engines](../README.md)
