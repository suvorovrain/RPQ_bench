#!/usr/bin/env bash
# Build an isolated release from committed trees, including unpublished submodule revisions.
set -euo pipefail
root=$(git -C "$(dirname "$0")" rev-parse --show-toplevel)
destination=${1:?Usage: package.sh NEW_RELEASE_DIRECTORY}
mkdir -- "$destination"
destination=$(realpath "$destination")
archive() {
    local repo=$1 revision=$2 folder=$3
    shift 3
    mkdir -p "$folder"
    git -C "$repo" archive "$revision" "$@" | tar -xf - -C "$folder"
}
archive "$root" HEAD "$destination/code" Scripts/runners Scripts/analyse/validate_wikidata_translations.py Queries/wikidata Queries/wikidata-harder-common.csv
git -C "$root" rev-parse HEAD > "$destination/REVISION"
for module in rpq-matrix rpq-matrix_GB ring-rpq; do
    rev=$(git -C "$root" rev-parse "HEAD:Databases/$module")
    archive "$root/Databases/$module" "$rev" "$destination/code/Databases/$module"
done
px="$root/Databases/pathrex"
for engine in pathrex pathrex-old; do
    rev=$(git -C "$root" rev-parse HEAD:Databases/pathrex)
    if [[ $engine == pathrex-old ]]; then rev=bb138745dee70efc4d7d1f1944d904e3187f494c; fi
    dir="$destination/sources/$engine"
    archive "$px" "$rev" "$dir"
    la_rev=$(git -C "$px" rev-parse "$rev:pathrex-sys/deps/LAGraph")
    archive "$px/pathrex-sys/deps/LAGraph" "$la_rev" "$dir/pathrex-sys/deps/LAGraph"
    printf '%s\n' "$rev" > "$dir/REVISION"
    printf '%s\n' "$la_rev" > "$dir/LAGRAPH_REVISION"
    cp "$destination/code/Scripts/runners/wikidata/Cargo.lock" "$dir/Cargo.lock"
    if [[ $engine == pathrex-old ]]; then
        patch --silent "$dir/Cargo.lock" < "$destination/code/Scripts/runners/wikidata/old-lock.patch"
    fi
done
