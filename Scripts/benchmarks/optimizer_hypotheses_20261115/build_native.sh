#!/bin/bash
set -euo pipefail
rpq_suite_dir=$(cd -- "$(dirname -- "$0")" && pwd)
rpq_experiment_dir=$(dirname -- "$rpq_suite_dir")
rpq_previous=/home/suvorovrain/Projects/rpqbench-repro-20261101/current-patches-20261101-193422
rpq_core=/home/suvorovrain/Projects/RPQ_bench/Databases/pathrex/target/release/build/pathrex-sys-a54babd55f6a906f/out
if [[ ! -f "$rpq_experiment_dir/probe" ]]; then
gcc -O3 -DNDEBUG -std=c11 -fopenmp \
  -I"$rpq_previous/native/include/suitesparse" \
  -I"$rpq_core/include/suitesparse" \
  -I"$rpq_previous/pathrex/pathrex-sys/deps/LAGraph/src/utility" \
  "$rpq_suite_dir/native_probe.c" "$rpq_suite_dir/prepared/instrumented.c" \
  -L"$rpq_previous/native/lib" -L"$rpq_core/lib" \
  -llagraphx -llagraph -lgraphblas -lm -lpthread -o "$rpq_experiment_dir/probe"
fi
gcc -O3 -DNDEBUG -DRPQ_ORIGINAL -std=c11 -fopenmp \
  -I"$rpq_previous/native/include/suitesparse" \
  -I"$rpq_core/include/suitesparse" \
  -I"$rpq_previous/pathrex/pathrex-sys/deps/LAGraph/src/utility" \
  "$rpq_suite_dir/native_probe.c" "$rpq_suite_dir/prepared/original.c" \
  -L"$rpq_previous/native/lib" -L"$rpq_core/lib" \
  -llagraphx -llagraph -lgraphblas -lm -lpthread -o "$rpq_experiment_dir/probe-original"
