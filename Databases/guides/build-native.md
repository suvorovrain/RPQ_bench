# Native builds

Use Linux with GCC/G++, OpenMP, CMake, Make, Git and curl. Start at the repository root with the [venv active](../../README.md#get-the-code-and-queries). Build only the engines you need. Keep these paths for the [runners](../../Scripts/runners/README.md).

## PathRex

Use Rust and Cargo 1.90 or newer. The first build fetches GraphBLAS and compiles the nested LAGraph revision.

```bash
git submodule update --init --recursive Databases/pathrex
cargo build --release --manifest-path Databases/pathrex/Cargo.toml --features bench
Databases/pathrex/target/release/pathrex bench --help
```

## RPQ-matrix

```bash
git submodule update --init Databases/rpq-matrix
cmake -S Databases/rpq-matrix -B Databases/rpq-matrix/build -DCMAKE_BUILD_TYPE=Release -DCMAKE_POLICY_VERSION_MINIMUM=3.5
cmake --build Databases/rpq-matrix/build --target baseline_query create_pairs baseline_build -j 2
```

## GraphBLAS

Shared prerequisite for LA-RPQ and RPQ-matrix GB.

```bash
git submodule update --init vendor/GraphBLAS
cmake -S vendor/GraphBLAS -B vendor/GraphBLAS/build \
  -DCMAKE_BUILD_TYPE=Release -DBUILD_SHARED_LIBS=ON \
  -DGRAPHBLAS_USE_CUDA=OFF -DSUITESPARSE_DEMOS=OFF
cmake --build vendor/GraphBLAS/build -j 2
```

## RPQ-matrix GB

Build [GraphBLAS](#graphblas) first. Keep both shared libraries in place for the binary's runtime search path.

```bash
git submodule update --init vendor/LAGraph Databases/rpq-matrix_GB
cmake -S vendor/LAGraph -B vendor/LAGraph/build \
  -DCMAKE_BUILD_TYPE=Release -DBUILD_SHARED_LIBS=ON -DBUILD_TESTING=OFF \
  -DGraphBLAS_DIR="$PWD/vendor/GraphBLAS/build"
cmake --build vendor/LAGraph/build -j 2
cmake -S Databases/rpq-matrix_GB -B Databases/rpq-matrix_GB/build -DCMAKE_BUILD_TYPE=Release -DCMAKE_POLICY_VERSION_MINIMUM=3.5
cmake --build Databases/rpq-matrix_GB/build --target baselineGB_query -j 2
```

## LA-RPQ

Build [GraphBLAS](#graphblas) first. This adapter uses the experimental API in `Databases/larpq`. The runner compiles [driver.c](../../Scripts/runners/larpq/driver.c) for each run.

```bash
git submodule update --init Databases/larpq
cmake -S Databases/larpq -B .rpq-runtime/build/larpq \
  -DCMAKE_BUILD_TYPE=Release -DBUILD_SHARED_LIBS=ON -DBUILD_TESTING=OFF \
  -DLAGRAPH_EXPERIMENTAL=ON -DGraphBLAS_DIR="$PWD/vendor/GraphBLAS/build"
cmake --build .rpq-runtime/build/larpq --target LAGraphX -j 2
```

## MillenniumDB

Install ICU, OpenSSL and ncurses development headers. The adapter uses the `import` and `server` subcommands of a single `mdb` binary.

```bash
git submodule update --init Databases/millenniumdb
mkdir -p .rpq-runtime/tools
curl -fL https://archives.boost.io/release/1.82.0/source/boost_1_82_0.tar.gz \
  -o .rpq-runtime/tools/boost.tar.gz
mkdir -p Databases/millenniumdb/third_party/boost_1_82/include
tar -xzf .rpq-runtime/tools/boost.tar.gz --strip-components=1 \
  -C Databases/millenniumdb/third_party/boost_1_82/include boost_1_82_0/boost
cmake -S Databases/millenniumdb -B .rpq-runtime/build/millenniumdb \
  -DCMAKE_BUILD_TYPE=Release
cmake --build .rpq-runtime/build/millenniumdb --target mdb -j 2
```

## Ring-RPQ

Use an x86-64 CPU with SSE4.2. Build the pinned SDSL fork in a fresh tools directory. The adapter compiles its own instrumented query driver with `-O3`.

```bash
git submodule update --init Databases/ring-rpq
mkdir -p .rpq-runtime/tools
git clone https://github.com/adriangbrandon/sdsl-lite.git .rpq-runtime/tools/sdsl-lite
RPQ_SDSL_SHA=$(python3 -c 'import json; print(json.load(open("Databases/guides/runtime-lock.json"))["sources"]["sdsl"])')
git -C .rpq-runtime/tools/sdsl-lite checkout "$RPQ_SDSL_SHA"
git -C .rpq-runtime/tools/sdsl-lite submodule update --init --recursive
cmake -S .rpq-runtime/tools/sdsl-lite -B .rpq-runtime/build/sdsl \
  -DCMAKE_POLICY_VERSION_MINIMUM=3.5 \
  -DCMAKE_INSTALL_PREFIX="$PWD/.rpq-runtime/tools/sdsl-install"
cmake --build .rpq-runtime/build/sdsl -j 2
cmake --install .rpq-runtime/build/sdsl
cmake -S Databases/ring-rpq -B .rpq-runtime/build/ring \
  -DCMAKE_POLICY_VERSION_MINIMUM=3.5 \
  -DCMAKE_CXX_FLAGS="-I$PWD/.rpq-runtime/tools/sdsl-install/include" \
  -DCMAKE_EXE_LINKER_FLAGS="-L$PWD/.rpq-runtime/tools/sdsl-install/lib"
cmake --build .rpq-runtime/build/ring \
  --target build-index-basic query-index-basic -j 2
```
