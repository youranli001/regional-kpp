#!/usr/bin/env bash
# Project build script adapted from the official GOTM README's CMake commands:
# https://github.com/gotm-model/code/tree/771b3b5a36c10cbcf4fc3a5d5225d0f64a9c8159#manual-build-and-install
# Run in Linux / WSL Ubuntu with CMake, a Fortran compiler, and NetCDF-Fortran.
set -euo pipefail
project_dir="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
source_dir="$project_dir/code/gotm"
build_dir="${GOTM_BUILD_DIR:-$HOME/.cache/regional-kpp-official-code/build}"
revision=771b3b5a36c10cbcf4fc3a5d5225d0f64a9c8159

if [ ! -d "$source_dir/.git" ]; then
    mkdir -p "$project_dir/code"
    git clone https://github.com/gotm-model/code.git "$source_dir"
    git -C "$source_dir" checkout "$revision"
    git -C "$source_dir" submodule update --init --recursive
fi
if [ "$(git -C "$source_dir" rev-parse HEAD)" != "$revision" ]; then
    echo "Expected the pinned GOTM revision: $revision" >&2
    exit 1
fi
git -C "$source_dir" diff --exit-code HEAD --
git -C "$source_dir" submodule foreach --quiet --recursive 'git diff --exit-code HEAD --'
if git -C "$source_dir" submodule status --recursive | grep -q '^[+-U]'; then
    echo "Initialize submodules at the revisions pinned by GOTM before building." >&2
    exit 1
fi
cmake -S "$source_dir" -B "$build_dir" \
    -DGOTM_USE_CVMIX=ON -DGOTM_USE_FABM=OFF -DGOTM_USE_SEAGRASS=OFF \
    -DGOTM_USE_STIM=OFF -DGOTM_USE_NetCDF=ON -DCMAKE_BUILD_TYPE=Release
cmake --build "$build_dir" --parallel 8
printf 'Executable: %s/gotm\n' "$build_dir"
