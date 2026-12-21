#!/usr/bin/env bash
# Package committed code and the locally restored Wikidata inputs.
set -euo pipefail
root=$(git -C "$(dirname "$0")" rev-parse --show-toplevel)
destination=${1:?Usage: package.sh NEW_RELEASE_DIRECTORY}
if [[ ! -f "$root/Queries/wikidata-harder-common.csv" || ! -d "$root/Queries/wikidata" ]]; then
    echo "Restore the reviewed Wikidata inputs first (see Queries/README.md)." >&2
    exit 1
fi
mkdir -- "$destination"
destination=$(realpath "$destination")
archive() {
    local repo=$1 revision=$2 folder=$3
    shift 3
    mkdir -p "$folder"
    git -C "$repo" archive "$revision" "$@" | tar -xf - -C "$folder"
}
archive "$root" HEAD "$destination/code" Scripts/runners Scripts/analyse/validate_wikidata_translations.py
(
    cd "$root"
    cp --parents Queries/wikidata-harder-common.csv "$destination/code"
    find Queries/wikidata -mindepth 3 -maxdepth 3 -type f \
        -regextype posix-extended -regex '.*/q[0-9]+\.(sql|rq|cypher|tsv|txt)' \
        -exec cp --parents -t "$destination/code" {} +
    cd "$destination/code"
    python3 -B -c 'from Scripts.runners.wikidata.prepare import catalog; catalog()'
    find Queries -type f -print0 | sort -z | xargs -0 sha256sum > "$destination/queries.sha256"
)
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
