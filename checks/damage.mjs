import assert from 'node:assert/strict'
import {readFileSync} from 'node:fs'
const game = new WebAssembly.Instance(new WebAssembly.Module(readFileSync('fight.wasm'))).exports
const g = new Float32Array(game.memory.buffer, game.state(), 75)
function position(){
  g[8]=0
  g[27]=1.2
  g[10]=1
  g[29]=-1
}
function reset(){
  game.reset(0,0,-1,42)
  position()
  assert.equal(g[0],5400)
  assert.equal(g[11],150)
  assert.ok(g.slice(69).every(x=>x===0))
}
function hit(input,defense=0){
  position()
  for(let i=0;i<80;i++) game.step(defense,i===0?input:0)
}
reset()
hit(34,128)
assert.equal(g[69],0)
hit(34)
hit(34)
assert.ok(g[69]>=32)
assert.equal(g[70]+g[71],0)
game.step(17,0)
assert.notEqual(g[12],28)
game.step(256,0)
assert.notEqual(g[12],16)
reset()
for(let i=0;i<3;i++) hit(40)
assert.ok(g[70]>=32 && g[71]===0)
game.step(40,0)
assert.notEqual(g[12],9)
for(let i=0;i<3;i++) hit(40)
assert.ok(g[71]>=32)
game.step(36,0)
assert.equal(g[9],0)
assert.equal(g[16],0)
assert.ok(![6,10,27].includes(g[12]))
game.step(0,0)
game.step(16,0)
assert.equal(g[12],5)
reset()
hit(64)
assert.ok(g[71]>0 && !g[70])
reset()
hit(16,16)
assert.equal(g[46],6)
assert.equal(g[11]+g[30],300)
reset()
hit(34,16)
assert.equal(g[46],5)
assert.equal(g[30],142)
reset()
for(let i=0;i<16;i++) game.step(i===0?16:i===12?256:0,0)
assert.equal(g[12],16)
reset()
for(let i=0;i<5400;i++) game.step(0,0)
assert.equal(g[2],3)
console.log('90-second clock, guard, component loss, move limits, clashes, counters and signature cancel passed')

let contacts = 0
for (const [id, opener] of [16,24,16,32,24,16,26,24,16,26].entries()) {
  let confirmed = 0
  for (const distance of [1.15,1.33,1.5,1.75]) {
    game.reset(id,0,-1,42)
    g[8] = 0
    g[27] = distance
    let trigger = -1, linked = false
    for (let i=0; i<100; i++) {
      game.step(i === 0 ? opener : i === trigger ? 256 : 0, 0)
      if (g[3] === 1 && trigger === -1) {
        confirmed++
        trigger = i + g[1] + 4
      }
      if (g[12] === 16) linked = true
    }
    if (trigger !== -1) assert.ok(linked && g[3] === 2, [id,distance,'cancel failed'])
  }
  assert.ok(confirmed >= 2)
  contacts += confirmed
}
console.log(contacts,'confirmed openers linked to a signature across ten fighters')
