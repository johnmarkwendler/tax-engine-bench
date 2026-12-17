#!/usr/bin/env bash
# Run from any directory on this Linux-x86-64 lab. Requires git, curl, tar and zstd.
set -euo pipefail
cd -- "$(dirname -- "$0")/.."
root="$PWD"
src="$root/.cache/lean-tax-models"
pin=4771f36b001581fd91cce1a6bb836fdf4b467364
export ELAN_HOME="$root/.toolchains/elan"
export PATH="$ELAN_HOME/bin:$PATH"
mkdir -p "$root/.cache" "$root/.toolchains" "$root/output"
if [[ ! -x "$ELAN_HOME/bin/elan" ]]; then
  work="$(mktemp -d "$root/.cache/elan.XXXXXX")"
  curl -fLsS https://github.com/leanprover/elan/releases/download/v4.5.0/elan-x86_64-unknown-linux-gnu.tar.gz -o "$work/elan.tar.gz"
  printf "%s  %s\n" 797beeb1244d07a6887942f85b32b5c03339c5a69adbb24ffa6ca747eb6bd5e4 "$work/elan.tar.gz" | sha256sum -c -
  tar -xzf "$work/elan.tar.gz" -C "$work"
  "$work/elan-init" -y --no-modify-path --default-toolchain none
fi
if [[ ! -d "$src/.git" ]]; then
  git init -q "$src"
  git -C "$src" remote add origin https://github.com/lexifina/lean-tax-models.git
  git -C "$src" sparse-checkout init --cone
  git -C "$src" sparse-checkout set kernel global/americas/common global/americas/us/lean
  git -C "$src" fetch --depth=1 --filter=blob:none origin "$pin"
  git -C "$src" checkout --detach FETCH_HEAD
fi
[[ "$(git -C "$src" rev-parse HEAD)" == "$pin" ]]
[[ -z "$(git -C "$src" status --porcelain --untracked-files=no)" ]]
cd "$src/global/americas/us/lean"
[[ "$(cat lean-toolchain)" == "leanprover/lean4:v4.35.0" ]]
elan toolchain install leanprover/lean4:v4.35.0
lean --version
lake --version
time lake build usglobal
time lake build +TaxCode.Individual.A.Tests +TaxCode.Individual.B.Axioms \
  +TaxCode.Individual.C.All +TaxCode.Individual.D.Axioms +Compare.Anchors +TaxCode.Anchors
if [[ "${1:-}" == "--all-proofs" ]]; then
  time lake build
fi
du -sh .lake/build
sha256sum .lake/build/bin/usglobal
