#!/bin/sh
set -eu
PATH="$HOME/.cargo/bin:$PATH"
clang++ --target=wasm32 -O3 -nostdlib -ffreestanding -fno-exceptions -fno-rtti -c fight.cpp -o fight.o
if command -v wasm-ld >/dev/null; then
 set -- wasm-ld
else
 set -- "$(rustc --print sysroot)/lib/rustlib/$(rustc -vV | sed -n 's/^host: //p')/bin/rust-lld" -flavor wasm
fi
"$@" --no-entry --export=reset --export=step --export=state --export=rating --export=wavefront --strip-all fight.o -o fight.wasm
rm fight.o
printf 'const binary="%s";\n' "$(base64 < fight.wasm | tr -d '\n')" > binary.js
