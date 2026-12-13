#!/usr/bin/env bash
# Reuse the static GraphBLAS installation used by the historical Wikidata series.
set -euo pipefail
run=$(realpath "${1:?Usage: build_madeinheaven.sh STAGED_RUN}")
data=$(realpath "$run/data-root")
script=$(realpath "$(dirname "$0")")
vendor="$data/Results/wiki/overnight/build-sources/vendor"
gb="$data/Databases/pathrex/target/release/build/pathrex-sys-0894d3791446b8b2/out"
test "$(cat "$gb/graphblas-src/.pathrex-fetched")" = v10.3.1
test -s "$gb/lib/libgraphblas.a"
test -e "$vendor/LAGraph/build/src/liblagraph.so"
host=$(rustc -vV | sed -n 's/^host: //p')
for engine in pathrex pathrex-old; do
    src=$(realpath "$run/src/$engine")
    prefix="$run/build/$engine/native"
    cmake -S "$src/pathrex-sys/deps/LAGraph" -B "$run/build/$engine/lagraph" \
        -DCMAKE_BUILD_TYPE=Release -DCMAKE_INSTALL_PREFIX="$prefix" -DCMAKE_INSTALL_LIBDIR=lib \
        -DCMAKE_PREFIX_PATH="$gb" -DGRAPHBLAS_ROOT="$gb" -DCMAKE_POLICY_VERSION_MINIMUM=3.5 \
        -DBUILD_SHARED_LIBS=OFF -DBUILD_STATIC_LIBS=ON -DBUILD_TESTING=OFF -DLAGRAPH_USE_OPENMP=ON
    cmake --build "$run/build/$engine/lagraph" --target install -j 8
    test -s "$prefix/lib/liblagraphx.a"
    mkdir -p "$src/.cargo"
    cat > "$src/.cargo/config.toml" <<TOML
[target.$host.lagraph]
rustc-link-search = ["native=$prefix/lib", "native=$gb/lib"]
rustc-link-lib = ["static=lagraphx", "static=lagraph", "static=graphblas", "dylib=gomp", "dylib=pthread", "dylib=dl", "dylib=m"]
TOML
done
sha256sum "$gb/lib/libgraphblas.a" "$run"/build/pathrex*/native/lib/liblagraph*.a > "$run/libraries.sha256"
python3 "$script/build.py" "$run" --vendor "$vendor"
