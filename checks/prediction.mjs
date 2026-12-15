// Exercise the shipping lobby client against a controlled socket and clock.
import assert from 'node:assert/strict'
import { readFileSync } from 'node:fs'
import { runInNewContext } from 'node:vm'
const combatModule = new WebAssembly.Module(readFileSync('fight.wasm'))
const game = new WebAssembly.Instance(combatModule).exports
const g = new Float32Array(game.memory.buffer, game.state(), 75)
const noop = () => {}
const ids = [...readFileSync('index.html','utf8').matchAll(/id="([^"]+)"/g)].map(([,id])=>({id}))
let socket, sent
const ctx = {
  combatModule,game,g,p:g.subarray(8,27),cpu:g.subarray(27,46),
  picks:[0,1],stage:0,delay:0,versus:null,mode:'menu',eventId:0,
  refresh:noop,start:noop,clearTimeout,performance:{now:()=>100},
  roster:[],stages:[],window:{addEventListener:noop},document:{addEventListener:noop},
  location:{protocol:'https:',hash:''}, menu:{hidden:true},
  lobby:{querySelectorAll:()=>ids,showModal:noop,close:noop},
  hud:{classList:{add:noop}},pauseBtn:{setAttribute:noop},
  challenge:{},onlineBtn:{},pauseHint:{},name1:{},name2:{},waitingCount:{},multiHint:{},
  MutationObserver:class {observe(){}},
  WebSocket:class {constructor(){socket=this;this.readyState=1} send(data){sent=JSON.parse(data)}}
}
const client = runInNewContext(readFileSync('online.js','utf8')+'\nmultiplayer',ctx)
client.open()
const receive = msg => socket.onmessage({data:JSON.stringify(msg)})
for(const side of [0,1]){
  const setup={type:'start',side,seed:42,fighters:[0,1],names:['a','b'],stage:1}
  receive(setup)
  const before = g.slice()
  client.input(16)
  assert.equal(sent.seq,1)
  assert.equal(client.predict()[side][4],5)
  assert.deepEqual(g,before)
  receive({type:'frames',frames:side?[0,16]:[16,0],ack:[1,1]})
  client.step()
  assert.equal(ctx.versus.pending.length,0)
  assert.equal(client.predict()[side][4],5)
  receive({type:'hold'})
  client.input(32)
  assert.equal(sent.seq,1)
  receive({type:'resume'})
  const restored = new Uint8Array(g.buffer,g.byteOffset,g.byteLength).slice()
  receive({...setup,snapshot:Array.from(restored)})
  assert.deepEqual(new Uint8Array(g.buffer,g.byteOffset,g.byteLength),restored)
}
console.log('Both sides preview local input, reconcile, pause and restore raw match state')
