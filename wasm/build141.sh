#!/bin/bash
# Builds the WebAssembly engine (wasm32-wasi, zig cc) from this repository's src/ into wasm/swmm5_rp.wasm,
# with the same build stamp build.sh gives the native engine. Needs: pip install ziglang
set -e
ROOT="$(cd "$(dirname "$0")/.." && pwd)"
SRC="$ROOT/src"
B=$(cd "$SRC" && find solver run outfile -type f \( -name '*.c' -o -name '*.h' -o -name '*.dat' \) | LC_ALL=C sort | xargs cat | sha256sum | cut -c1-12)
python3 -m ziglang cc -target wasm32-wasi -O2 -s -w -ffp-contract=off -D_WASI_EMULATED_SIGNAL -DRASPIPE_BUILD="\"$B\"" \
  -D_WASI_EMULATED_PROCESS_CLOCKS -lwasi-emulated-process-clocks -lwasi-emulated-signal \
  -include "$ROOT/wasm/wasi_shims.h" -I"$SRC/solver" -I"$SRC/solver/include" -I"$SRC/outfile/include" \
  "$SRC/run/main.c" "$SRC"/solver/*.c -lm -o "$ROOT/wasm/swmm5_rp.wasm"
echo "build $B: $ROOT/wasm/swmm5_rp.wasm ($(python3 -m ziglang version))"
