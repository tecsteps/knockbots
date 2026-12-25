// Compares src/fx/moves.h with fight2.wasm: the travelling front and the state layout it reads.
//   node src/fx/test/moves.mjs        (needs clang++, no GPU)
import { execFileSync } from 'node:child_process'
import { mkdtempSync, readFileSync, rmSync, writeFileSync } from 'node:fs'
import { tmpdir } from 'node:os'
import { join } from 'node:path'
import { fileURLToPath } from 'node:url'
const src = fileURLToPath(new URL('../..', import.meta.url)), dir = mkdtempSync(join(tmpdir(), 'fxmoves-'))
const timing = readFileSync(join(src, 'fight/match.cpp'), 'utf8').match(/^MoveTiming moveTiming\(.*\n/m)[0]   // the real function, without match.cpp's need for glm
writeFileSync(join(dir, 'm.cpp'), '#include "fx/moves.h"\n#include <cstdio>\nnamespace kb {\n' + timing + '}\nint main() { for (int id = 0; id < 10; id++) for (int f = 0; f < 90; f++) printf("%.9g\\n", kb::fx::moves::wavefront(id, float(f))); }\n')
execFileSync('clang++', ['-std=c++20', '-I' + src, join(dir, 'm.cpp'), '-o', join(dir, 'm')], { stdio: 'inherit' })
const ours = execFileSync(join(dir, 'm')).toString().trim().split('\n').map(Number); rmSync(dir, { recursive: true })
const sim = (await WebAssembly.instantiate(readFileSync(new URL('../../../web/gen/fight2.wasm', import.meta.url)))).instance.exports
let worst = 0, n = 0, moving = 0; for (let id = 0; id < 10; id++) for (let f = 0; f < 90; f++) { const w = sim.wavefront(id, f), d = Math.abs(w - ours[n++]); if (w > 0) moving++; if (d > worst) worst = d }
console.log(`${n} values, ${moving} of them on a travelling front, largest difference ${worst.toExponential(1)} m`); process.exit(worst < 1e-5 && moving > 100 ? 0 : 1)
