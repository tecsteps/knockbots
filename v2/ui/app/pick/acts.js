// What the ten do on the choice page, each in their own way (docs/CHARACTERS.md). A gesture: [seconds, (u, t) => goals for the body, { snd: [[second, sound]], say: false }]; u is a Goal of puppet.js, all angles in degrees, all ways in metres.
//   beg    he is under the pointer or has the focus: choose me, or rather not     pass  the pointer has gone over him several times and he was not taken
//   idle   now and then, unasked                                                   mine, foe  he comes onto the large stage for you, or against you
//   bye    he has been replaced and leaves                                         poke  somebody shoves the large robot
// u.x forward, u.y up, u.z to the viewer's right (row only), u.out 0 on his place to 1 outside the picture, u.spin degrees towards the viewer and on, u.look: you, foe, down, up, away, else the pointer
import { smooth } from '../alive/math.js'
const sin = Math.sin, PI = Math.PI, abs = Math.abs, max = Math.max
export const b = (t, a, z, r = .16) => smooth((t - a) / r) * smooth((z - t) / r) // on from a to z
export const go = (t, a, z) => smooth((t - a) / (z - a)), wag = (t, hz) => sin(t * hz * 2 * PI)
export const hop = (t, a, len, h) => t > a && t < a + len ? 4 * h * ((t - a) / len) * (1 - (t - a) / len) : 0
export const walk = (u, t, hz, s = .2, l = .1, k = 1) => { for (const [f, h, o] of [['lf', 'lu', 0], ['rf', 'ru', .5]]) { const q = (t * hz + o) % 1; if (q < .5) u[f] = (s - 4 * s * q) * k; else { const r = q * 2 - 1; u[f] = (-s + 2 * s * smooth(r)) * k; u[h] = l * sin(PI * r) * k } } u.up -= .02 * k; u.tilt += 3 * wag(t, hz) * k }
export const ears = (u, a, c = 0) => { u.pair('x_ear_01', 'z', a).pair('x_ear_02', 'z', a * .5 + c).pair('x_ear_03', 'z', a * .3 + c) }
export const wings = (u, a) => { u.pair('x_wing', 'y', a); for (let n = 1; n < 7; n++) u.pair('x_feather_0' + n, 'z', a * .08 * n) }
export const hood = (u, a) => { for (const n of ['x_hood_01', 'x_hood_02', 'x_hood_03']) u.pair(n, 'y', a) }

export const ACTS = {
  volt: { // sure that you mean him
    beg: [
      [2.6, (u, t) => { u.look = t < 1.5 ? 'you' : null; u.hand('R', 'me', b(t, .1, 1.5), [0, 0, .02 * wag(t, 3)]); u.turn = -14 * b(t, .1, 2.4); u.hp = -8 * b(t, .2, 2.4); u.hr = 8 * b(t, 1.4, 2.4); u.hand('L', 'hip', b(t, .1, 2.4)) }, { snd: [[.1, 'move']] }],
      [2.8, (u, t) => { u.look = 'away'; u.both('flex', b(t, .15, 2.3, .3)); u.turn = 26 * b(t, .1, 1.2) - 26 * b(t, 1.25, 2.5); u.hp = -10 * b(t, .2, 2.5); if (t > 1.9) u.look = 'you' }, { snd: [[.1, 'move'], [1.25, 'move']] }],
      [2.4, (u, t) => { u.look = 'you'; const k = b(t, .1, 2.0); u.hand('R', 'chest', k, [0, .08 * wag(t, 2.2), .05 * wag(t, 2.2)]); u.hp = 14 * b(t, .1, 1.3); u.hr = -7 * k; u.lean = -5 * k }, { snd: [[.2, 'own'], [.7, 'own']] }],
      [2.2, (u, t) => { u.look = 'you'; u.both('shrug', b(t, .5, 1.7, .22)); u.hp = -7; u.hr = 9 * b(t, .5, 1.8); u.lean = -6 * b(t, .4, 1.8) }, { snd: [[.5, 'call']] }]],
    pass: [[2.6, (u, t) => { u.look = 'away'; u.turn = 42 * b(t, .1, 2.4, .3); u.both('fold', b(t, .2, 2.5, .3)); u.hp = -16 * b(t, .2, 1.8) }, { snd: [[.1, 'sulk']] }], [2.3, (u, t) => { u.look = 'you'; u.lean = 16 * b(t, .1, 2); u.hand('R', 'ear', b(t, .3, 1.9)); u.hr = 14 * b(t, .3, 1.9); u.turn = 18 * b(t, .2, 1.9) }, { snd: [[.2, 'move']] }]],
    idle: [[2.4, (u, t) => { u.look = 'down'; u.hand('L', 'chest', b(t, .1, 2.1, .3), [0, .06 * wag(t, 2), 0]); u.hp = 10 * b(t, .2, 2) }], [1.8, (u, t) => { u.hr = 14 * b(t, .1, .8) - 14 * b(t, .8, 1.5) }]],
    mine: [
      [2.3, (u, t) => { u.y = hop(t, 0, .34, .16); u.up = -.09 * b(t, .32, .6, .1); u.look = 'you'; u.both('flex', b(t, .5, 1.9, .25)); u.turn = -18 * b(t, .5, 1.2) + 14 * b(t, 1.2, 2); u.hp = -9 * b(t, .5, 2) }],
      [2.2, (u, t) => { u.out = .5 * (1 - go(t, 0, .45)); if (t < .5) walk(u, t, 3.4, .22, .1, 1 - go(t, .35, .5)); u.look = 'you'; u.hand('R', 'point', b(t, .6, 1.1)); u.hand('L', 'hip', b(t, .5, 2)); if (t > 1.1) u.hand('R', 'me', b(t, 1.1, 2)); u.hp = -8 * b(t, .6, 2) }]],
    foe: [
      [2.2, (u, t) => { u.look = 'foe'; u.both('fist', b(t, .1, 1.9), [.16, -.16, -.42 + .03 * wag(t, 2.5)]); u.up = -.05 * b(t, .1, 2); u.lean = 9 * b(t, .1, 1.9); if (t > 1.2 && t < 1.8) { u.look = 'you'; u.hr = 10 } }],
      [2.3, (u, t) => { u.look = t < 1 ? 'you' : 'foe'; u.hand('R', 'chest', b(t, .1, 1.1), [0, .1 * wag(t, 2.4), 0]); u.hand('R', 'stop', b(t, 1.2, 2.1), [0, 0, 0], [0, 22 * wag(t, 1.9)]); u.hp = -10 * b(t, .3, 2) }]],
    bye: [
      [1.9, (u, t) => { u.look = t < .7 ? 'you' : null; u.hand('R', 'me', b(t, 0, .4, .1)); u.both('shrug', b(t, .35, .85, .12)); u.spin = 215 * go(t, .7, 1.1); u.out = go(t, .85, 1.9); if (t > .75) walk(u, t, 2.6, .24, .1); u.hp = -14 * go(t, .7, 1) }],
      [1.8, (u, t) => { u.look = 'you'; u.hand('L', 'point', b(t, .05, 1.7, .12), [0, .1, .08]); u.out = go(t, .35, 1.8); u.lean = -7; if (t > .3) walk(u, t, 2.4, -.2, .09) }]],
    poke: [[1.3, (u, t) => { u.side = .07 * b(t, 0, .3, .08); u.tilt = 11 * b(t, 0, .4, .08); u.look = 'you'; if (t > .4) { u.hand('L', 'chest', b(t, .4, 1.2, .1), [0, .1 * wag(t, 4), .1]) } }], [1.5, (u, t) => { u.side = -.07 * b(t, 0, .3, .08); u.tilt = -9 * b(t, 0, .4, .08); u.look = 'you'; u.hand('R', 'point', b(t, .4, 1.4, .12), [0, 0, .12], [0, 24 * wag(t, 2.6)]) }]],
  },
  ronin: { // the brim lifts a finger, that is all
    beg: [
      [2.8, (u, t) => { u.look = 'down'; u.hp = 9; u.hand('R', 'hat', b(t, .2, 2.3, .3), [0, 0, .03 * b(t, .8, 2)]); if (t > .8 && t < 2.1) { u.look = 'you'; u.hp = -3 } }, { snd: [[.8, 'own']] }],
      [2.6, (u, t) => { u.look = t > 1 ? 'you' : 'away'; u.turn = 12 * b(t, .1, 2.4, .4); u.hp = 6 * b(t, 0, 1) }, { snd: [[1, 'call']] }],
      [2.6, (u, t) => { u.look = 'you'; u.hand('L', 'hip', b(t, .1, 2.4)); u.hand('R', 'belly', b(t, .3, 2.2), [0, -.1, .02 * wag(t, 3.2)], [0, 0], [.4 + .5 * abs(wag(t, 1.8)), .7, .9]); u.lean = 7 * b(t, .2, 2.3) }, { snd: [[.5, 'own'], [.8, 'own'], [1.1, 'own'], [1.35, 'own'], [1.55, 'own'], [1.7, 'own']] }]],
    pass: [[2.8, (u, t) => { u.look = 'away'; u.turn = -52 * b(t, .1, 2.6, .5); u.hp = 12 * b(t, .3, 2.5) }, { snd: [[.1, 'move']] }], [2.6, (u, t) => { u.look = 'down'; u.hp = 20 * b(t, .1, 2.4, .5); u.hand('R', 'hat', b(t, .2, 2.2, .3), [0, 0, -.08]) }, { snd: [[.2, 'sulk']] }]],
    idle: [[2, (u, t) => { u.hp = 7 * b(t, .1, 1.8, .4) }], [2.4, (u, t) => { u.look = 'away'; u.hy = 16 * b(t, .2, 2.1, .5) }]],
    mine: [
      [2.4, (u, t) => { u.look = 'foe'; u.up = -.14 * b(t, .1, .9, .1); u.hand('L', 'hip', b(t, 0, 2.2)); u.hand('R', 'belly', b(t, .1, .7, .08), [0, -.15, 0]); if (t > .6) u.hand('R', 'point', b(t, .55, .95, .05), [0, .25, -.05]); u.turn = 34 * b(t, .1, .55, .06) - 24 * b(t, .55, 1.1, .06); if (t > 1.3) { u.look = 'you'; u.hp = 5; u.hand('R', 'hat', b(t, 1.3, 2.3)) } }],
      [2.2, (u, t) => { u.look = t < 1.2 ? 'down' : 'you'; u.lean = 30 * b(t, .15, 1.1, .3); u.hp = 12 * b(t, .15, 1.1, .3); u.both('low', b(t, .1, 1.3)) }]],
    foe: [
      [2.4, (u, t) => { u.look = 'foe'; u.spin = -20 * b(t, .1, 2.2, .3); u.hand('L', 'hip', b(t, .1, 2.3)); u.hand('R', 'belly', b(t, .4, 2.3), [0, -.12, 0], null, [.4 + .5 * abs(wag(t, 2)), .7, .9]); u.up = -.06 * b(t, .2, 2.2); u.hp = 8 }],
      [2.1, (u, t) => { u.look = t > 1.1 && t < 1.7 ? 'you' : 'foe'; u.hp = 12 * (1 - go(t, .4, 1)); u.hand('R', 'point', b(t, .3, 1.1, .1), [0, -.05, 0], null, [.8, .1, 1]) }]],
    bye: [
      [1.9, (u, t) => { u.look = 'down'; u.lean = 22 * b(t, 0, .55, .14); u.spin = 200 * go(t, .6, 1); u.out = go(t, .8, 1.9); if (t > .7) walk(u, t, 2.2, .24, .07); u.hand('R', 'hat', b(t, .55, 1.9, .14)) }],
      [1.5, (u, t) => { u.look = 'away'; u.hp = 8; u.hand('R', 'hat', b(t, 0, 1.5, .1)); u.out = go(t, .35, 1.5); u.up = -.1; u.spin = -14 * go(t, .2, .5) }]],
    poke: [[1.2, (u, t) => { u.side = .1 * b(t, 0, .8, .06); u.hp = 9 * b(t, .1, 1) }], [1.4, (u, t) => { u.look = 'you'; u.spin = -24 * b(t, 0, 1.2, .1); u.hand('R', 'hat', b(t, .3, 1.3)) }]],
  },
  halo: { // not interested, until you go
    beg: [
      [3, (u, t) => { u.look = 'away'; u.turn = 26 * b(t, .1, 2.8, .4); u.hp = -14 * b(t, .1, 2.8, .4); u.hr = -6; wings(u, -12 * b(t, .2, 2.7, .4)) }, { snd: [[.1, 'move']] }],
      [2.8, (u, t) => { u.look = t > 1.6 ? 'you' : 'away'; u.hand('R', 'away', b(t, .5, 1.5, .25), [0, .16 * go(t, .7, 1.2), 0], [18 * go(t, .7, 1.2), 0]); u.hp = -12; if (t > 1.6) u.hr = 10 * b(t, 1.6, 2.6) }, { snd: [[.6, 'own']] }],
      [2.6, (u, t) => { u.look = 'you'; u.hp = -10; const d = b(t, .3, 1.7, .5); u.hy = 0; u.hp += 22 * d; u.hr = 5 * d; u.hand('L', 'chin', b(t, .2, 2.3)) }, { snd: [[1.8, 'call']] }]],
    pass: [[2.8, (u, t) => { u.look = t < 1.9 ? 'away' : null; u.hy = 14 * b(t, .1, 1.8); u.y = .05 * b(t, .2, 2.6, .5); wings(u, 26 * b(t, .3, 2.3, .4)) }, { snd: [[.2, 'own']] }], [2.6, (u, t) => { u.look = 'away'; wings(u, -38 * b(t, .1, 2.4, .3)); u.turn = -30 * b(t, .1, 2.4, .3); u.hp = -8 }, { snd: [[.1, 'sulk']] }]],
    after: [[2, (u, t) => { u.look = t < .8 ? 'away' : null; u.hr = 9 * b(t, .8, 1.7) }, { snd: [[.8, 'call']] }]], // you have left: then she looks
    idle: [[2.6, (u, t) => { wings(u, 14 * b(t, .3, 2.2, .5)); u.y = .015 * b(t, .3, 2.2, .5) }], [2.2, (u, t) => { u.look = 'down'; u.hand('R', 'small', b(t, .2, 1.9, .3), [0, -.1, .1]) }]],
    mine: [
      [2.5, (u, t) => { u.y = .75 * (1 - go(t, 0, .8)) + .02 * b(t, .8, 2); wings(u, 34 * b(t, 0, 1, .2) - 10 * b(t, 1.1, 2.3)); u.look = t < 1.3 ? 'away' : 'you'; u.hp = 5; u.both('low', b(t, .1, 1.2), [0, .3, .16]) }],
      [2.4, (u, t) => { u.y = .16 * b(t, .1, 2, .4); u.spin = 40 * b(t, .2, 2, .5); wings(u, 30 * b(t, .3, 1.8, .4)); u.look = 'away'; u.hp = -14 * b(t, .2, 2) }]],
    foe: [
      [2.5, (u, t) => { u.y = .22 * b(t, .1, 2.1, .4); wings(u, 24 * b(t, .1, 2, .3)); u.look = 'foe'; u.hp = 8 * b(t, .4, 1.8, .5); u.hand('R', 'away', b(t, 1.1, 2.1, .25), [0, .1 * go(t, 1.2, 1.8), 0]) }],
      [2.2, (u, t) => { u.look = 'foe'; u.hand('L', 'chin', b(t, .1, 1.5)); u.hy = 7 * wag(t, .5); u.hr = 9 * b(t, .3, 1.5); if (t > 1.5) { u.look = 'you'; u.hr = -8 } }]],
    bye: [
      [1.7, (u, t) => { u.look = 'away'; u.hp = -8; u.y = 3.2 * go(t, .25, 1.7) ** 1.6; wings(u, 32 * b(t, .1, 1.7, .15) + 10 * wag(t, 3)); u.both('low', 1, [0, .3, .1]) }],
      [1.8, (u, t) => { u.look = t < .5 ? 'you' : 'away'; u.hr = 10 * b(t, 0, .6); u.hand('R', 'away', b(t, .1, .8, .1), [0, .14 * go(t, .2, .5), 0]); u.y = .14 * go(t, .4, .7); u.spin = 200 * go(t, .5, 1); u.out = go(t, .6, 1.8); wings(u, 24 * go(t, .4, .7)) }]],
    poke: [[1.5, (u, t) => { u.y = .16 * b(t, 0, 1.2, .2); u.look = 'you'; u.hp = 8; wings(u, 20 * b(t, 0, 1.2, .1)) }], [1.5, (u, t) => { u.look = 'down'; u.tilt = 6 * b(t, 0, .3, .08); u.hand('R', 'chest', b(t, .3, 1.3, .12), [0, .2 * go(t, .6, .9), .12]) }]],
  },
  titan: { // a careful hand, please
    beg: [
      [2.8, (u, t) => { u.look = 'you'; u.hand('R', 'small', b(t, .2, 2.4, .35), [0, .1, .1 + .1 * b(t, 1, 2, .3)]); u.hp = 7 * b(t, .3, 1.2, .3); u.lean = 5 * b(t, .2, 2.4, .4) }, { snd: [[.2, 'move']] }],
      [2.8, (u, t) => { u.look = t < 1 ? 'down' : 'you'; u.hand('R', 'offer', b(t, .3, 2.5, .35)); u.lean = 11 * b(t, .3, 2.4, .4); u.hr = 7 * b(t, 1, 2.4) }, { snd: [[.3, 'move'], [1.2, 'call']] }],
      [3, (u, t) => { u.look = t % 1.2 < .6 ? 'you' : 'away'; u.hand('R', 'me', b(t, .3, 2.5, .3), [.05, .1, 0]); u.hr = 6 * b(t, .4, 2.4); u.up = -.03 }, { snd: [[.4, 'call']] }]],
    pass: [[2.8, (u, t) => { u.look = 'down'; u.lean = 13 * b(t, .1, 2.6, .5); u.hp = 16 * b(t, .1, 2.6, .5); u.up = -.05 * b(t, .1, 2.6, .5) }, { snd: [[.1, 'sulk']] }], [2.8, (u, t) => { u.look = 'you'; u.z = .16 * b(t, .3, 2.3, .4); u.tilt = 7 * b(t, .3, 2.3, .4); u.both('small', b(t, 1.1, 2.5, .2), [0, .1, .05]) }, { over: 1, snd: [[.3, 'move'], [.8, 'sulk']] }]],
    idle: [[2.6, (u, t) => { u.look = 'down'; u.hand('L', 'small', b(t, .2, 2.3, .4), [.1, -.1, .05], null, [.2 + .3 * abs(wag(t, .8)), .3, .4]) }], [2, (u, t) => { u.hr = 8 * b(t, .2, 1.8, .4) }]],
    mine: [
      [2.6, (u, t) => { u.y = .5 * max(0, 1 - (t / .26) ** 2); u.up = -.13 * b(t, .24, .7, .1); u.lean = 8 * b(t, .24, .7, .1); if (t > .7) { u.look = t < 1.4 ? 'down' : 'you'; u.both('small', b(t, .8, 2.3, .25), [0, .14, -.05]); u.hp = 6 } }],
      [2.5, (u, t) => { u.look = 'you'; u.hand('R', 'wave', b(t, .4, 2.1, .3), [0, .04, -.05], [0, 16 * wag(t, 1.1)]); u.lean = 7 * b(t, .2, 2.2, .4); u.hr = 6 * b(t, .4, 2.1) }]],
    foe: [
      [2.6, (u, t) => { u.look = t > 1.3 && t < 2.1 ? 'you' : 'foe'; u.hand('R', 'offer', b(t, .2, 1.3, .3)); u.both('shrug', b(t, 1.3, 2.3, .25)); u.lean = 9 * b(t, .2, 1.3, .3) }],
      [2.5, (u, t) => { u.look = 'foe'; u.both('grab', b(t, .3, 1.7, .3), [.05, 0, .02 * wag(t, 1.5)]); u.hr = 9 * b(t, .3, 1) - 9 * b(t, 1, 1.7); u.lean = 9 * b(t, .3, 1.8, .4); if (t > 1.8) { u.look = 'you'; u.hp = 8 } }]],
    bye: [
      [2, (u, t) => { u.look = 'you'; u.both('stop', b(t, 0, 1.9, .2), [-.1, .06, -.06]); u.lean = -5; u.out = go(t, .3, 2); if (t > .3) walk(u, t, 1.9, -.2, .1) }],
      [2, (u, t) => { u.look = 'you'; u.hand('R', 'wave', b(t, 0, 1.2, .16), [0, 0, -.1], [0, 20 * wag(t, 2)]); u.spin = 190 * go(t, .7, 1.2); u.out = go(t, .8, 2); if (t > .75) walk(u, t, 2, .24, .1); u.hp = 10 * go(t, .6, 1) }]],
    poke: [[1.7, (u, t) => { u.look = 'you'; u.tilt = 3 * b(t, 0, .3, .1); u.both('stop', b(t, .3, 1.5, .2), [-.16, .05, -.1]); u.side = .06 * b(t, .3, 1.5, .3) }], [1.8, (u, t) => { u.look = t < .9 ? 'down' : 'you'; u.hp = 8; u.hand('R', 'offer', b(t, .7, 1.7, .2)) }]],
  },
  viper: { // comes a little nearer, please
    beg: [
      [2.8, (u, t) => { u.look = 'you'; const k = b(t, .2, 2.5, .25); u.hand('R', 'beckon', k, null, [16 + 16 * wag(t, 1.2), 0], [.7, .45 + .45 * wag(t, 1.2), .9]); u.hr = -10 * k; u.lean = 8 * k; hood(u, 8 * k) }, { snd: [[.2, 'move'], [1.1, 'own']] }],
      [2.8, (u, t) => { u.look = 'you'; u.side = .05 * wag(t, .7); u.hr = 12 * wag(t, .7) * b(t, .1, 2.6); hood(u, 16 * b(t, 1.2, 2.4, .2)); u.hand('R', 'come', b(t, .5, 2.3, .3)) }, { snd: [[1.2, 'call']] }],
      [2.8, (u, t) => { u.look = t < 1.4 ? 'down' : 'you'; u.hand('L', 'fold', b(t, .1, 2.5), [.1, 0, .1]); u.hand('R', 'pen', b(t, .2, 2.4), [0, .1 - .14 * go(t, .4, 1.8), .02 * wag(t, 2.5)]); u.hr = 6 }, { snd: [[.5, 'own'], [.9, 'own'], [1.3, 'own']] }]],
    pass: [[2.8, (u, t) => { u.look = 'you'; u.lean = 20 * b(t, .1, 2.5, .8); u.x = .12 * b(t, .1, 2.5, .8); u.hr = 7; hood(u, 22 * b(t, 1.4, 2.4, .1)) }, { snd: [[1.4, 'call']] }], [2.6, (u, t) => { u.look = 'away'; hood(u, -20 * b(t, .1, 2.4)); u.turn = 34 * b(t, .1, 2.4, .4); u.hp = 7 }, { snd: [[.1, 'sulk']] }]],
    idle: [[2.8, (u, t) => { u.side = .045 * wag(t, .5); u.hr = -6 * wag(t, .5); u.turn = 8 * wag(t, .5) }], [2.2, (u, t) => { hood(u, 12 * b(t, .4, 1.4)); u.hr = 8 * b(t, .4, 1.6) }]],
    mine: [
      [2.5, (u, t) => { u.out = .35 * (1 - go(t, 0, .7)); u.up = -.2 * (1 - go(t, .4, 1)); u.look = 'you'; u.side = .05 * wag(t, .9); hood(u, 24 * b(t, .8, 2, .15)); u.hand('R', 'come', b(t, 1.1, 2.2)); if (t < .8) walk(u, t, 2.6, .2, .06, 1 - go(t, .6, .8)) }],
      [2.4, (u, t) => { u.look = t < 1.3 ? 'foe' : 'you'; u.hand('L', 'chin', b(t, .2, 2.1)); u.hr = -11 * b(t, .3, 2.1); u.lean = 8 * b(t, .2, 2); hood(u, 14 * b(t, 1.3, 2)) }]],
    foe: [
      [2.6, (u, t) => { u.look = 'foe'; u.hp = 10 + 8 * go(t, .4, 1.4); u.hr = 9 * wag(t, .5); u.hand('R', 'point', b(t, .8, 1.7), [-.1, 0, -.3], null, [.7, 0, .8]); u.lean = 11 * b(t, .2, 2.2); if (t > 1.9) { u.look = 'you'; u.hp = 0 } }],
      [2.4, (u, t) => { u.look = 'foe'; u.up = -.14 * b(t, .2, 2, .3); u.side = .08 * wag(t, .7); hood(u, 28 * b(t, .9, 2, .08)); u.both('claw', b(t, .9, 1.9, .14), [-.15, .05, -.1]) }]],
    bye: [
      [1.8, (u, t) => { u.look = 'you'; u.up = -.24 * go(t, 0, .4); u.lean = 12; u.out = go(t, .3, 1.8); u.side = .05 * wag(t, 1.4); hood(u, -18); if (t > .25) walk(u, t, 2.2, -.2, .05) }],
      [1.8, (u, t) => { u.look = 'you'; u.hand('R', 'mouth', b(t, 0, .8, .12), [.1, 0, -.1], null, [.8, 0, 1]); u.spin = 190 * go(t, .7, 1.1); u.out = go(t, .8, 1.8); if (t > .7) walk(u, t, 2.4, .22, .05) }]],
    poke: [[1.5, (u, t) => { u.look = 'you'; hood(u, 26 * b(t, .15, 1.1, .06)); u.lean = 9 * b(t, .15, 1.3) }], [1.6, (u, t) => { u.look = 'you'; u.side = -.08 * b(t, 0, 1.3, .1); u.hand('R', 'point', b(t, .5, 1.5), [0, 0, .1], [0, 18 * wag(t, 1.8)]) }]],
  },
  echo: { // me, me, me
    beg: [
      [2.4, (u, t) => { u.look = 'you'; const k = b(t, .05, 2.2); u.y = .11 * abs(sin(t * PI * 2.4)) * k; u.hand('R', 'high', k, null, [0, 26 * wag(t, 2.6)]); ears(u, 14 * wag(t, 2.4) * k); u.hr = 6 * wag(t, 1.2) }, { snd: [[.05, 'call'], [.4, 'move'], [.83, 'move'], [1.25, 'move'], [1.66, 'move']] }],
      [2.3, (u, t) => { u.look = 'you'; const k = b(t, .05, 2.1); u.both('high', k, [0, .1 * wag(t, 1.3), -.05]); u.side = .07 * wag(t, 1.3) * k; u.tilt = 9 * wag(t, 1.3) * k; ears(u, -12 * wag(t, 1.3)) }, { snd: [[.1, 'own'], [.5, 'own'], [.9, 'own'], [1.3, 'call']] }],
      [2.5, (u, t) => { u.look = 'you'; u.x = .22 * b(t, .2, 2.2, .3); u.lean = 13 * b(t, .2, 2.2, .3); u.hand('R', 'knock', b(t, .4, 2), [.02 + .1 * max(0, wag(t, 3)), 0, .06]); u.hr = 13 * b(t, .3, 2.1); ears(u, 10) }, { snd: [[.5, 'glass'], [.83, 'glass'], [1.16, 'glass']] }]],
    pass: [[2.8, (u, t) => { u.look = t < 2 ? 'down' : 'you'; ears(u, 52 * b(t, .1, 2.5, .3), 20 * b(t, .1, 2.5, .3)); u.hp = 9 * b(t, .1, 1.9); u.lean = 7 * b(t, .1, 2.4) }, { snd: [[.1, 'sulk']] }], [2.5, (u, t) => { u.look = 'you'; const k = b(t, .1, 2.3, .15); u.z = -.2 * k - .03 * wag(t, 2.4) * k; u.hand('R', 'high', b(t, .3, 2.1)); u.y = .09 * abs(sin(t * PI * 3)) * k; ears(u, 12 * wag(t, 3)) }, { over: 1, snd: [[.1, 'move'], [.45, 'move'], [.8, 'move'], [1.2, 'call']] }]],
    idle: [[1.6, (u, t) => { u.y = hop(t, .1, .3, .05) + hop(t, .45, .3, .05) + hop(t, .8, .34, .09); ears(u, 16 * b(t, .8, 1.4)) }], [2, (u, t) => { u.hy = 34 * b(t, .1, .8, .1) - 34 * b(t, .9, 1.7, .1); ears(u, 12 * wag(t, 1.4)) }]],
    mine: [
      [2.4, (u, t) => { u.out = .6 * (1 - go(t, 0, .9)); u.y = hop(t, 0, .3, .2) + hop(t, .3, .3, .24) + hop(t, .6, .36, .34); u.up = -.08 * b(t, .95, 1.2, .08); u.look = 'you'; u.both('high', b(t, 1.05, 2.1, .1)); ears(u, 20 * wag(t, 2.6) * b(t, 0, 2)) }],
      [2.2, (u, t) => { u.look = 'you'; u.spin = 360 * go(t, .1, .7); u.y = hop(t, .1, .55, .3); u.hand('R', 'fist', b(t, .8, 1.9, .1)); u.hand('L', 'hip', b(t, .8, 1.9)); ears(u, 18 * b(t, .7, 1.6)) }]],
    foe: [
      [2.4, (u, t) => { u.look = 'foe'; u.y = .07 * abs(sin(t * PI * 2.6)) * b(t, .1, 2.1); u.both('come', b(t, .3, 1.8), null, [24 * wag(t, 2.6), 0]); ears(u, 10 * wag(t, 2.6)) }],
      [2.3, (u, t) => { u.look = t < .9 ? 'you' : 'foe'; u.hand('L', 'mouth', b(t, .1, 1, .1), [0, .12, 0]); u.hr = 12 * b(t, .1, 1); u.lean = 12 * b(t, 1, 2); u.hand('R', 'knock', b(t, 1.1, 2), [.08 * max(0, wag(t, 3)), 0, 0]); ears(u, 15) }]],
    bye: [
      [1.9, (u, t) => { u.look = 'you'; u.out = go(t, .3, 1.9); u.y = hop(t, .3, .4, .25) + hop(t, .7, .4, .25) + hop(t, 1.1, .4, .25) + hop(t, 1.5, .4, .25); u.hand('R', 'high', b(t, 0, 1.8, .1), null, [0, 30 * wag(t, 3)]); u.spin = 60 * go(t, .2, .5); ears(u, 16 * wag(t, 2.5)) }],
      [1.8, (u, t) => { u.look = t < .7 ? 'down' : null; ears(u, 48 * b(t, 0, .9, .1), 16 * b(t, 0, .9, .1)); u.hp = 12 * b(t, 0, .8); u.spin = 200 * go(t, .6, .9); u.out = go(t, .8, 1.8); u.y = hop(t, .8, .34, .3) + hop(t, 1.14, .34, .3) + hop(t, 1.48, .34, .3) }]],
    poke: [[1.4, (u, t) => { u.look = 'you'; u.y = hop(t, 0, .4, .22); ears(u, 26 * b(t, 0, .8)); u.hand('R', 'knock', b(t, .5, 1.3, .1), [.1 * max(0, wag(t, 3)), 0, 0]) }], [1.3, (u, t) => { u.look = 'you'; u.spin = 360 * go(t, 0, .5); u.y = hop(t, 0, .5, .24); u.lean = 24 * b(t, .7, 1.2) }]],
  },
  frost: { // has the form ready
    beg: [
      [2.8, (u, t) => { u.look = t < .9 ? 'down' : 'you'; const k = b(t, .1, 2.5, .2); u.hand('L', 'form', k, [.06, 0, .12 * go(t, .9, 1.2)]); u.hand('R', 'pen', b(t, .2, 1), [0, .05 * wag(t, 2.4), 0]); if (t > 1.1) u.hand('R', 'point', b(t, 1.1, 2.4, .12), [-.34, -.34, .02 * wag(t, 3)]) }, { snd: [[.2, 'own'], [.5, 'own'], [1.1, 'move']] }],
      [2.5, (u, t) => { u.look = 'you'; u.hand('R', 'stop', b(t, .1, 1.2, .1)); if (t > 1.2) { u.look = 'down'; u.hand('L', 'form', b(t, 1.1, 2.4)); u.hand('R', 'pen', b(t, 1.2, 2.3), [0, .06 * wag(t, 3), 0]) } }, { snd: [[.1, 'move'], [1.4, 'own'], [1.7, 'own']] }],
      [2.6, (u, t) => { u.look = t < .6 || t > 1.5 ? 'you' : 'down'; u.hand('L', 'fold', b(t, .3, 1.8), [.14, 0, .16]); u.hp = 8 * b(t, .6, 1.5); u.hand('R', 'brow', b(t, 1.6, 2.4, .1)) }, { snd: [[1.6, 'call']] }]],
    pass: [[2.7, (u, t) => { u.look = 'away'; u.turn = -48 * b(t, .1, 2.5, .14); u.both('fold', b(t, .3, 2.4)); u.hp = -5 }, { snd: [[.1, 'sulk']] }], [2.6, (u, t) => { u.look = 'you'; u.x = .16 * b(t, .1, 2.4); u.hand('R', 'knock', b(t, .3, 2), [.1 * max(0, wag(t, 2)) * b(t, .5, 1.6), 0, .05], null, [.8, 0, 1]) }, { snd: [[.6, 'glass'], [1.1, 'glass']] }]],
    idle: [[2.4, (u, t) => { u.look = t < 1 ? null : 'down'; u.hand('L', 'form', b(t, .9, 2.2, .2)); u.hand('R', 'pen', b(t, 1, 2.1), [0, .05 * wag(t, 3), 0]) }], [1.8, (u, t) => { u.turn = 16 * b(t, .1, .8, .1) - 16 * b(t, .9, 1.6, .1) }]],
    mine: [
      [2.4, (u, t) => { u.out = .4 * (1 - go(t, 0, .5)); if (t < .55) walk(u, t, 3, .2, .1, 1 - go(t, .4, .55)); u.look = 'you'; u.hand('R', 'brow', b(t, .7, 1.7, .08)); u.lean = -4 * b(t, .6, 1.9) }],
      [2.4, (u, t) => { u.look = t < 1.2 ? 'down' : 'you'; u.hand('L', 'form', b(t, .1, 2)); u.hand('R', 'pen', b(t, .2, 1.2), [0, .06 * wag(t, 3), 0]); if (t > 1.2) { u.hand('R', 'fist', b(t, 1.15, 1.8, .06), [.25, -.4, -.5 - .1 * b(t, 1.35, 1.5, .05)]); u.hp = 6 * b(t, 1.35, 1.7, .06) } }]],
    foe: [
      [2.6, (u, t) => { u.look = t < .7 ? 'foe' : t < 1.5 ? 'down' : 'foe'; u.hand('L', 'form', b(t, .4, 2.3)); u.hand('R', 'pen', b(t, .6, 1.5), [0, .06 * wag(t, 3), 0]); if (t > 1.5) u.hand('R', 'point', b(t, 1.55, 2.4, .1)) }],
      [2.2, (u, t) => { u.look = 'foe'; u.hand('R', 'stop', b(t, .1, 1.8, .1)); u.up = -.03; u.lean = 3 }]],
    bye: [
      [1.9, (u, t) => { u.look = t < .7 ? 'you' : null; u.hand('L', 'form', b(t, 0, .7, .1)); u.hand('R', 'fist', b(t, .1, .7, .08), [.25, -.4, -.5 - .1 * b(t, .3, .45, .05)]); u.spin = 200 * go(t, .65, .95); u.out = go(t, .8, 1.9); if (t > .7) walk(u, t, 2.8, .22, .1) }],
      [1.8, (u, t) => { u.look = 'you'; u.both('low', 1); u.out = go(t, .25, 1.8); u.tilt = -9; u.lean = -4; u.hand('R', 'point', b(t, .1, 1.6, .12), [-.1, 0, .16]) }]], // carried off, stiff as a cupboard, and still objecting
    poke: [[1.8, (u, t) => { u.look = t < .5 ? 'you' : t < 1.2 ? 'down' : 'you'; u.tilt = 3 * b(t, 0, .25, .06); u.hand('L', 'form', b(t, .4, 1.6)); u.hand('R', 'pen', b(t, .5, 1.3), [0, .06 * wag(t, 4), 0]) }], [1.4, (u, t) => { u.look = 'you'; u.hand('R', 'stop', b(t, .15, 1.2, .08)); u.tilt = -3 * b(t, 0, .25, .06) }]],
  },
  anubis: { // weighs you
    beg: [
      [3, (u, t) => { u.look = 'you'; const k = b(t, .2, 2.7, .4); u.hand('R', 'scale', k, [0, 0, .08 * sin(t * 2.4)]); u.hp = 6 * k; u.hr = 5 * sin(t * 2.4); u.pair('x_ear', 'z', -7 * k) }, { snd: [[.2, 'move'], [1.8, 'call']] }],
      [3, (u, t) => { u.look = 'you'; const k = b(t, .2, 2.7, .4), w = .1 * sin(t * 2.2); u.hand('R', 'scale', k, [0, 0, w]); u.hand('L', 'scale', k, [0, 0, -w]); u.tilt = 3 * sin(t * 2.2) }, { snd: [[.2, 'move'], [1.4, 'own']] }],
      [2.8, (u, t) => { u.look = t < .9 ? 'away' : 'you'; u.part('x_ear_R', 'y', 34 * b(t, .1, 1.3)); u.hp = 7; if (t > 1.2) u.hand('R', 'stop', b(t, 1.2, 2.5, .3)) }, { snd: [[.1, 'own']] }]],
    pass: [[2.8, (u, t) => { u.look = 'you'; u.hp = 5; u.hand('R', 'scale', b(t, .1, 1.5, .2)); if (t > 1.3) { u.hand('R', 'scale', b(t, 1.3, 2.3, .2), [0, 0, -.1], null, [.9, 1, 1]); u.hy = 12 * wag(t, .9) } }, { snd: [[1.4, 'sulk']] }], [2.8, (u, t) => { u.look = 'away'; u.hp = -9; u.pair('x_ear', 'y', 40 * b(t, .1, 2.5)); u.turn = 24 * b(t, .1, 2.5, .5) }, { snd: [[.1, 'move']] }]],
    idle: [[2.2, (u, t) => { u.part('x_ear_L', 'y', 32 * b(t, .2, 1.4, .1)); u.hy = 10 * b(t, .8, 1.8, .3) }], [2.4, (u, t) => { u.part('x_ear_R', 'y', -30 * b(t, .2, .8, .08)); u.hp = 6 * b(t, .8, 2) }]],
    mine: [
      [2.7, (u, t) => { u.look = 'you'; u.y = .05 * b(t, .1, 1.5, .5); u.hand('R', 'stop', b(t, .1, 1.5, .3)); u.hp = 6; u.pair('x_ear', 'z', -9 * b(t, .3, 2)); u.hand('L', 'low', b(t, .1, 2)) }],
      [2.6, (u, t) => { u.look = t < 1.5 ? 'down' : 'you'; u.hand('R', 'scale', b(t, .1, 2.3, .35), [0, 0, .06 * sin(t * 3)]); u.hp = 6 }]],
    foe: [
      [2.8, (u, t) => { u.look = 'foe'; const s = b(t, .2, 2.4, .4); u.hand('R', 'scale', s, [0, 0, -.22 * go(t, 1, 1.5)]); u.hand('L', 'scale', s, [0, 0, .16 * go(t, 1, 1.5)]); u.hp = 7; if (t > 1.8) u.look = 'you' }],
      [2.5, (u, t) => { u.look = 'foe'; u.hand('R', 'stop', b(t, .2, 2.1, .3)); u.hp = 8; u.pair('x_ear', 'y', 20 * b(t, .2, 2)) }]],
    bye: [
      [2, (u, t) => { u.look = 'you'; u.hp = 7; u.hand('R', 'stop', b(t, 0, 1.9, .14)); u.y = .03 * go(t, .2, .5); u.out = go(t, .4, 2) }], // glides away, not a step
      [1.9, (u, t) => { u.look = t < .5 ? 'down' : null; u.hand('R', 'scale', b(t, 0, .8, .1), [0, 0, .1 * go(t, .2, .5)]); u.spin = 195 * go(t, .6, 1.1); u.out = go(t, .8, 1.9); if (t > .8) walk(u, t, 1.8, .26, .06) }]],
    poke: [[1.8, (u, t) => { u.part('x_ear_L', 'y', 36 * b(t, 0, 1.4, .06)); u.look = t < .6 ? 'away' : 'you'; u.hp = 8 }], [1.8, (u, t) => { u.look = 'you'; u.hand('R', 'scale', b(t, .3, 1.6, .2), [0, 0, .06 * go(t, .7, 1)]); u.hp = 9 }]],
  },
  brass: { // whistles for you
    beg: [
      [2.6, (u, t) => { u.look = 'you'; u.hand('R', 'high', b(t, .1, 1.6), [0, -.04, -.12 * b(t, .4, 1.4, .08)], null, [.9, 1, 1]); u.y = .018 * abs(wag(t, 6)) * b(t, .5, 1.5, .05); u.lean = -8 * b(t, .4, 2.2) }, { snd: [[.45, 'call']], steam: [.45, 1.5] }],
      [2.6, (u, t) => { u.look = 'you'; const l = b(t, .3, 2.2); u.lean = -13 * l; u.hp = -9 * l; u.jaw = 14 * abs(wag(t, 2.6)) * l; u.both('belly', b(t, .1, 2.3), [0, 0, .03 * wag(t, 5.2)]); u.y = .014 * abs(wag(t, 2.6)) * l }, { snd: [[.3, 'own'], [.7, 'own'], [1.1, 'own']], steam: [.3, .6] }],
      [2.6, (u, t) => { u.look = 'you'; const p = max(0, wag(t, 1.6)) * b(t, .3, 2.1); u.hand('R', 'chest', b(t, .1, 2.2), [-.02 + .12 * (1 - p), .05, .04], null, [.8, 1, 1]); u.lean = -5; u.tilt = 5 * wag(t, .8) }, { snd: [[.45, 'move'], [1.07, 'move'], [1.7, 'move']], steam: [.45, .8] }]],
    pass: [[2.8, (u, t) => { u.look = 'you'; const k = b(t, .1, 2.4, .25); u.z = .24 * k; u.tilt = 9 * k; u.hand('L', 'fist', b(t, .4, 2)); u.lean = 6 * k }, { over: 1, snd: [[.2, 'move'], [.6, 'call']], steam: [.6, 1] }], [2.8, (u, t) => { u.look = 'down'; u.lean = 9 * b(t, .1, 2.5, .4); u.up = -.05; u.hand('R', 'chest', b(t, .5, 2.2), [0, .06 * wag(t, 2), -.04]) }, { snd: [[.1, 'sulk']], steam: [.1, 1.4] }]],
    idle: [[2, (u, t) => { u.lean = -7 * b(t, .2, 1.6); u.y = .01 * abs(wag(t, 5)) * b(t, .3, 1.2) }, { steam: [.4, .8] }], [2.2, (u, t) => { u.look = 'down'; u.hand('R', 'chest', b(t, .2, 1.8), [0, 0, .04 * wag(t, 4)], null, [.8, .1, 1]) }]],
    mine: [
      [2.6, (u, t) => { u.out = .5 * (1 - go(t, 0, .6)); if (t < .65) walk(u, t, 2.8, .2, .12, 1 - go(t, .5, .65)); u.look = 'you'; const l = b(t, .8, 2.3); u.lean = -12 * l; u.both('hip', b(t, .7, 2.3)); u.jaw = 14 * abs(wag(t, 2.6)) * l; u.y = .016 * abs(wag(t, 2.6)) * l }, { steam: [.8, 1.6] }],
      [2.4, (u, t) => { u.look = 'you'; u.hand('R', 'high', b(t, .1, 1.7), [0, -.04, -.14 * b(t, .4, 1.4, .08)], null, [.9, 1, 1]); u.y = .02 * abs(wag(t, 6)) * b(t, .4, 1.4, .06); u.hand('L', 'hip', b(t, .1, 2)) }, { steam: [.4, 1.4] }]],
    foe: [
      [2.5, (u, t) => { u.look = 'foe'; u.both('come', b(t, .2, 2), [0, .16, .04], [26 * wag(t, 1.8), 0]); u.lean = -9 * b(t, .1, 2.1); u.jaw = 12 * abs(wag(t, 2)) }, { steam: [.5, 1.3] }],
      [2.4, (u, t) => { u.look = t > 1.6 ? 'you' : 'foe'; const p = max(0, wag(t, 1.5)); u.hand('R', 'knock', b(t, .1, 1.7), [-.28 + .1 * p, -.26, -.08]); u.hand('L', 'offer', b(t, .1, 1.7), [-.24, -.26, .02]); u.lean = 5 }]],
    bye: [
      [2, (u, t) => { u.look = 'you'; u.hand('L', 'wave', b(t, 0, 1.9, .14), null, [0, 26 * wag(t, 2)]); u.out = go(t, .4, 2); if (t > .4) walk(u, t, 2.6, -.18, .1); u.lean = -8 }, { steam: [.2, 1.4] }],
      [1.9, (u, t) => { u.look = 'you'; u.jaw = 16; u.both('fist', b(t, 0, .8, .1), [.1, 0, -.1 + .08 * wag(t, 3)]); u.spin = 195 * go(t, .7, 1.05); u.out = go(t, .85, 1.9); if (t > .8) walk(u, t, 2.8, .22, .12) }, { steam: [.3, 1.6] }]],
    poke: [[1.6, (u, t) => { u.look = 'you'; const l = b(t, .15, 1.4); u.lean = -10 * l; u.jaw = 14 * abs(wag(t, 3)); u.y = .015 * abs(wag(t, 3)) * l }, { steam: [.1, .5] }], [1.6, (u, t) => { u.look = 'you'; u.hand('R', 'belly', b(t, .2, 1.4), [.08, .05, 0]); u.both('come', b(t, .7, 1.5), [0, .14, 0]) }, { steam: [.1, .4] }]],
  },
  onyx: { // rattles the frame
    beg: [
      [2.4, (u, t) => { u.look = 'you'; const k = b(t, .1, 2.1, .12); u.both('grab', k, [.02, 0, .03 * wag(t, 5)]); u.x = .08 * k; u.lean = 9 * k; u.tilt = 5 * wag(t, 5) * b(t, .3, 1.8, .06); u.z = .05 * wag(t, 5) * b(t, .3, 1.8, .06); u.y = .012 * wag(t, 9) * b(t, .3, 1.8) }, { shake: [.3, 1.8], snd: [[.1, 'move'], [.3, 'glass'], [.62, 'glass'], [.95, 'glass'], [1.3, 'glass'], [1.55, 'call']] }],
      [2.8, (u, t) => { u.look = 'you'; u.x = .26 * go(t, .2, 1.8) * b(t, 0, 2.6, .2); u.lean = 11 * b(t, .2, 2.5, .6); u.hr = 16 * b(t, .8, 2.4, .5); u.jaw = 16 * b(t, 1.7, 2.4, .1) }, { snd: [[1.7, 'call']] }],
      [2.6, (u, t) => { u.look = 'you'; u.hand('R', 'claw', b(t, .2, 2.2), [0, .25 - .5 * go(t, .7, 1.7), .12 - .3 * go(t, .7, 1.7)]); u.lean = 9; u.hr = -8 }, { snd: [[.7, 'own'], [1.1, 'own']] }]],
    pass: [[2.6, (u, t) => { u.look = 'you'; const s = abs(wag(t, .8)); u.up = .05 * s; u.lean = 10 - 8 * s; u.jaw = 12 * s }, { snd: [[.2, 'sulk'], [1.4, 'sulk']] }], [2.6, (u, t) => { u.look = 'you'; const k = b(t, .1, 2.2, .1); u.z = -.26 * k; u.tilt = -10 * k; u.hand('R', 'claw', b(t, .3, 2)); u.x = .06 }, { over: 1, shake: [.15, .5], snd: [[.1, 'move'], [.2, 'glass'], [.6, 'call']] }]],
    idle: [[2, (u, t) => { const s = b(t, .2, 1.7, .5); u.up = .05 * s; u.lean = -6 * s; u.jaw = 8 * s }], [1.6, (u, t) => { u.hr = 18 * b(t, .1, .5, .05); u.hy = 12 * b(t, .6, 1.3, .06) }]],
    mine: [
      [2.4, (u, t) => { u.y = .6 * max(0, 1 - (t / .28) ** 2); u.up = -.1 * b(t, .26, .9, .08); u.look = t < 1.4 ? 'foe' : 'you'; u.both('claw', b(t, .5, 1.6, .12), [0, .15, .02 * wag(t, 6)]); u.jaw = 20 * b(t, .6, 1.6, .1); u.lean = 10 * b(t, .3, 1.8) }],
      [2.4, (u, t) => { u.look = 'you'; u.hr = 20 * b(t, .3, 1.8, .4); u.lean = 8; const s = b(t, .9, 2, .3); u.up = .05 * s; u.jaw = 14 * s }]],
    foe: [
      [2.5, (u, t) => { u.look = 'foe'; u.jaw = 22 * b(t, .3, 1.5, .1); u.lean = 14 * b(t, .2, 1.7); u.x = .12 * b(t, .2, 1.8, .1); u.both('claw', b(t, .2, 1.7, .1), [.05, .1, .03 * wag(t, 7)]) }],
      [2.6, (u, t) => { u.look = t < 1.2 ? 'you' : 'foe'; u.hr = -18 * b(t, .2, 1.3, .3); u.hand('R', 'point', b(t, 1.3, 2.2, .1), null, null, [.6, .15, .8]) }]],
    bye: [
      [1.6, (u, t) => { u.look = 'you'; u.both('grab', b(t, 0, 1.6, .08), [.12, 0, .04 * wag(t, 5)]); u.lean = 16; u.jaw = 18; u.out = go(t, .3, 1.6); u.tilt = 6 * wag(t, 3) }], // dragged off by the heels, still reaching for the frame
      [1.8, (u, t) => { u.look = t < .6 ? 'you' : null; u.jaw = 20 * b(t, .1, .6, .06); u.hand('R', 'claw', b(t, .1, .7, .06), [0, .3 - .6 * go(t, .2, .5), 0]); u.spin = 200 * go(t, .6, .9); u.out = go(t, .7, 1.8) ** 1.4; if (t > .65) walk(u, t, 3, .26, .1) }]],
    poke: [[1.5, (u, t) => { u.look = 'you'; u.jaw = 20 * b(t, .1, .9, .06); u.lean = 14 * b(t, .1, 1.1, .08); u.both('claw', b(t, .1, 1, .06)) }], [1.8, (u, t) => { u.look = 'you'; u.gaze = 1.2; u.hr = 24 * go(t, .1, 1) * b(t, 0, 1.7) }]],
  },
}

// Two who know each other (Rivals in CHARACTERS.md). Runs once both have arrived: what each of them does, at the same time. say: who may speak
const M = (a, A, c, C, say) => ({ [a]: A, [c]: C, say })
export const MEET = {
  'ronin-volt': M('volt', [3.2, (u, t) => { u.look = 'foe'; u.both('flex', b(t, .1, 1.5, .25)); u.hand('R', 'come', b(t, 1.7, 2.9), null, [20 * wag(t, 1.6), 0]); u.hp = -9 * b(t, .1, 1.5) }], 'ronin', [3.2, (u, t) => { u.look = t < 1.4 ? 'foe' : 'away'; u.spin = 26 * go(t, 1.3, 1.8) * b(t, 0, 3.1, .3); u.hp = 9; u.hand('R', 'belly', b(t, .3, 2.9), [0, -.12, 0], null, [.4 + .5 * abs(wag(t, 2)), .7, .9]) }], 'ronin'),
  'echo-volt': M('volt', [3.6, (u, t) => { u.look = t < 2.6 ? 'you' : 'foe'; u.both('flex', b(t, .1, 1.4, .2)); u.hand('R', 'me', b(t, 1.5, 2.5)); u.hand('L', 'hip', b(t, 1.4, 2.6)); u.hr = 12 * b(t, 2.7, 3.4) }], 'echo', [3.6, (u, t) => { u.look = 'foe'; const s = t - .45; u.both('flex', b(s, .1, 1.4, .15), [0, .1 * wag(t, 3), .1]); u.hand('R', 'me', b(s, 1.5, 2.3)); u.hand('L', 'hip', b(s, 1.4, 2.3)); u.y = .04 * abs(wag(t, 1.5)); ears(u, 14 * wag(t, 1.5)); if (t > 2.8) { u.look = 'up'; ears(u, 20) } }], 'echo'),
  'onyx-volt': M('volt', [3, (u, t) => { u.look = 'foe'; u.x = -.12 * go(t, .2, .6) * b(t, 0, 2.9, .3); u.both('low', b(t, .1, 2.8)); u.gaze = 1.1 }], 'onyx', [3, (u, t) => { u.look = 'foe'; u.x = .1 * b(t, .4, 2.6, .5); u.lean = 11 * b(t, .3, 2.6, .5); u.hr = 14 * b(t, .8, 2.4, .5); u.jaw = 14 * b(t, 1.6, 2.4, .1) }], 'onyx'),
  'brass-halo': M('halo', [3.4, (u, t) => { u.look = t < 1.2 ? 'foe' : 'away'; u.hand('R', 'away', b(t, .7, 2.6, .2), [-.1, .12 * wag(t, 1.4), .16]); u.y = .1 * b(t, .6, 3, .4); wings(u, 16 * wag(t, 1.4) * b(t, .7, 2.6)); if (t > 2.7) { u.look = 'foe'; u.hr = 8 } }], 'brass', [3.4, (u, t) => { u.look = 'foe'; const l = b(t, .2, 2, .2); u.lean = -13 * l; u.jaw = 16 * abs(wag(t, 2.6)) * l; u.y = .016 * abs(wag(t, 2.6)) * l; u.both('hip', b(t, .1, 2.1)); if (t > 2.2) u.both('shrug', b(t, 2.2, 3.2)) }, { steam: [.2, 1.8] }], 'brass'),
  'halo-titan': M('halo', [3.4, (u, t) => { u.look = 'foe'; u.hp = 9; u.hand('R', 'away', b(t, .2, 1, .15), [0, .2 * go(t, .4, .7), 0], null, [.6 * (1 - go(t, .4, .7)), .3, .3]); u.hr = 10 * b(t, 1.6, 3); u.y = .05 * b(t, .2, 3, .4) }], 'titan', [3.4, (u, t) => { u.look = t < 2.2 ? 'down' : 'foe'; u.lean = 20 * b(t, .8, 2, .3); u.up = -.12 * b(t, .8, 2, .3); u.hand('R', 'down', b(t, .7, 1.9, .2), [0, 0, -.4]); if (t > 1.9) u.hand('R', 'chest', b(t, 1.9, 3.2), null, null, [.6, .8, .8]) }], 'halo'),
  'echo-halo': M('halo', [3.2, (u, t) => { u.look = t < 2.2 ? 'foe' : 'away'; u.hand('L', 'chin', b(t, .4, 2.2)); u.hr = 8 * b(t, .5, 2); u.hp = 6 }], 'echo', [3.2, (u, t) => { u.look = t < 1.5 ? 'you' : 'foe'; u.spin = 360 * go(t, .1, .7); u.y = hop(t, .1, .6, .42); u.tilt = 16 * b(t, .72, 1.2, .08); u.side = .12 * b(t, .72, 1.2, .08); if (t > 1.3) u.both('high', b(t, 1.3, 2.3)); ears(u, 22 * b(t, .6, 1.6)) }], 'halo'),
  'titan-viper': M('titan', [3.6, (u, t) => { u.look = t > 1.6 ? 'down' : 'foe'; u.hand('R', 'offer', b(t, .2, 2.6, .7), [-.1 * go(t, 1.3, 2.4), 0, 0], null, [.2 + .6 * go(t, 1.4, 2.4), .2 + .7 * go(t, 1.4, 2.4), .2 + .7 * go(t, 1.4, 2.4)]); u.lean = 8 * b(t, .2, 1.8, .5) }], 'viper', [3.6, (u, t) => { u.look = 'foe'; u.hp = 14 * b(t, .3, 2.2) - 4; u.hr = -9; u.lean = 7; if (t > 2.4) { u.look = 'you'; hood(u, 16) } }], 'viper'),
  'echo-titan': M('titan', [3.2, (u, t) => { u.look = t < 2.4 ? 'down' : 'foe'; u.hp = 12 * b(t, .1, 2.4); u.both('stop', b(t, .2, 2.7, .2), [-.1, .05, -.2]); if (t > .5 && t < 2) walk(u, t, .9, -.06, .16) }], 'echo', [3.2, (u, t) => { u.look = 'foe'; u.y = .14 * abs(sin(t * PI * 2.2)) * b(t, .1, 2.7); u.x = .08 * wag(t, .55); ears(u, 16 * wag(t, 2.2)); u.hand('R', 'high', b(t, 1.6, 2.8), null, [0, 24 * wag(t, 2.6)]) }], 'titan'),
  'ronin-viper': M('viper', [3.4, (u, t) => { u.look = 'foe'; u.side = .05 * wag(t, .6); u.hr = 6 * wag(t, .6); if (t > 2.4) { hood(u, 18); u.lean = 9 } }], 'ronin', [3.4, (u, t) => { u.look = 'foe'; u.hand('L', 'hip', 1); u.hand('R', 'belly', b(t, .2, 3.2), [0, -.12, 0]); u.up = -.05 * go(t, .2, 1); u.hp = 7 - 6 * go(t, 2.5, 2.8) }], 'viper'),
  'onyx-viper': M('viper', [3, (u, t) => { u.look = 'foe'; u.x = -.16 * go(t, .3, .9) * b(t, 0, 2.9, .3); hood(u, 26 * b(t, .3, 2.6, .1)); u.hand('R', 'stop', b(t, .6, 2.4)); u.lean = -7 * b(t, .3, 2.6) }], 'onyx', [3, (u, t) => { u.look = 'foe'; const s = abs(wag(t, .7)); u.up = .04 * s; u.lean = 12 - 7 * s; u.jaw = 10 * s; u.hand('L', 'claw', b(t, 1.2, 2.6)) }], 'viper'),
  'echo-frost': M('echo', [3.6, (u, t) => { u.look = 'foe'; u.y = .07 * abs(sin(t * PI * 2.4)) * b(t, .1, 1.6); u.both('mouth', b(t, 1.7, 2.9), [0, .16, 0]); u.lean = 10 * b(t, 1.7, 3); u.hr = 14 * wag(t, 1.2) * b(t, 1.7, 3); ears(u, 14 * wag(t, 2.4)) }], 'frost', [3.6, (u, t) => { u.look = t > .6 && t < 1.8 ? 'down' : 'foe'; u.hand('L', 'form', b(t, .4, 2)); u.hand('R', 'pen', b(t, .6, 1.8), [0, .06 * wag(t, 4), 0]); if (t > 2) u.hand('R', 'stop', b(t, 2, 3.3, .1)) }], 'frost'),
  'brass-frost': M('frost', [3.6, (u, t) => { u.look = 'foe'; u.hand('R', 'away', b(t, .2, 1.2), [-.1, .12 * wag(t, 2), .2]); if (t > 1.4) { u.hand('L', 'form', b(t, 1.3, 3.2)); u.hand('R', 'point', b(t, 1.5, 3.1), [-.34, -.34, .03 * wag(t, 2.6)]) } }], 'brass', [3.6, (u, t) => { u.look = 'foe'; u.x = .16 * go(t, .3, .9) * b(t, 0, 3.4, .3); if (t > .3 && t < .9) walk(u, t, 1.7, .08, .08); u.hand('R', 'offer', b(t, 1, 3), [0, .2, 0]); u.lean = -8; u.jaw = 10 * abs(wag(t, 1.6)) }, { steam: [.1, 3] }], 'frost'),
  'frost-onyx': M('frost', [3.4, (u, t) => { u.look = t < .7 ? 'foe' : t < 2.1 ? 'down' : 'foe'; u.hand('L', 'form', b(t, .5, 2.9), [0, 0, .1 * go(t, 1.4, 1.6) * b(t, 0, 2)]); u.hand('R', 'pen', b(t, .8, 2), [0, .16 * wag(t, .8), 0]); u.hr = 9 * b(t, 1.1, 2); u.x = -.1 * go(t, 2.2, 2.6) * b(t, 0, 3.3, .3) }], 'onyx', [3.4, (u, t) => { u.look = 'foe'; u.lean = 10; u.jaw = 20 * b(t, 1.9, 2.8, .08); u.both('claw', b(t, 1.8, 2.8, .1)) }], 'frost'),
  'anubis-onyx': M('anubis', [3.4, (u, t) => { u.look = 'foe'; u.hand('R', 'scale', b(t, .1, 2.6, .2), [.06, 0, -.2 + .4 * abs(wag(t, .8))]); u.hr = 8 * wag(t, .8); u.hp = 9; u.pair('x_ear', 'y', 24 * b(t, .3, 3)) }], 'onyx', [3.4, (u, t) => { u.look = 'foe'; u.hr = 18 * b(t, .4, 2.6, .5); const s = abs(wag(t, .8)); u.up = .04 * s; u.lean = 10 - 6 * s; u.jaw = 12 * b(t, 2.2, 3, .1) }], 'anubis'),
  'anubis-ronin': M('ronin', [3.4, (u, t) => { u.look = t < 1.9 && t > .3 ? 'down' : 'foe'; u.lean = 30 * b(t, .3, 1.9, .5); u.hp = 9 * b(t, .3, 1.9, .5); u.both('low', b(t, .2, 2.1)) }], 'anubis', [3.4, (u, t) => { u.look = 'foe'; u.hand('R', 'stop', b(t, .1, 1.6, .3)); if (t > 1.5) u.hand('R', 'down', b(t, 1.4, 3, .4), [-.1, 0, -.2]); u.hp = 6 + 8 * b(t, 1.6, 2.8, .4) }], 'anubis'),
  'anubis-brass': M('anubis', [3.4, (u, t) => { u.look = t < 1 ? 'foe' : 'away'; u.pair('x_ear', 'y', 58 * b(t, .3, 3.1, .12)); u.hand('R', 'stop', b(t, 1, 2.9, .2), [-.1, .2, 0]); u.hp = -7 }], 'brass', [3.4, (u, t) => { u.look = 'foe'; const l = b(t, .1, 2.6); u.jaw = 17 * abs(wag(t, 2.6)) * l; u.y = .018 * abs(wag(t, 2.6)) * l; u.lean = -12 * l; u.hand('R', 'high', b(t, 1.2, 2.6), [0, 0, -.12 * b(t, 1.4, 2.4, .08)], null, [.9, 1, 1]) }, { steam: [.2, 2.6] }], 'anubis'),
  'brass-titan': M('brass', [3.4, (u, t) => { u.look = 'foe'; const p = max(0, wag(t, 1.5)); u.hand('R', 'knock', b(t, .1, 1.7), [-.28 + .1 * p, -.26, -.08]); u.hand('L', 'offer', b(t, .1, 1.7), [-.24, -.26, .02]); if (t > 1.8) u.both('come', b(t, 1.8, 3.2), [0, .16, 0], [24 * wag(t, 1.8), 0]); u.jaw = 14 * abs(wag(t, 2)) }, { steam: [.5, 1.6] }], 'titan', [3.4, (u, t) => { u.look = 'foe'; u.both('small', b(t, .5, 1.7, .25), [0, .14, 0]); if (t > 1.7) u.hand('R', 'offer', b(t, 1.7, 3.1, .25)); u.lean = 6 }], 'brass'),
  'titan-volt': M('titan', [3.2, (u, t) => { u.look = 'foe'; u.both('stop', b(t, .2, 1.4, .25), [-.1, .04, -.1]); u.hand('R', 'point', b(t, 1.6, 2.9, .25), [0, -.1, -.05]); u.hr = 7 }], 'volt', [3.2, (u, t) => { u.look = t > 1.6 && t < 2.3 ? 'down' : 'foe'; u.hand('L', 'chest', b(t, .1, 1.3), [0, .1 * wag(t, 2), 0]); u.hand('L', 'chest', b(t, 1.7, 2.8), [0, .1 * wag(t, 4), .08]); u.hp = -6 }], 'titan'),
}
export const meet = (a, c) => MEET[[a, c].sort().join('-')]
export const breath = { volt: [.32, 1.2], ronin: [.16, .5], halo: [.2, .5], titan: [.2, 1.6], viper: [.28, 1.3], echo: [.7, 1.3], frost: [.25, .5], anubis: [.12, .8], brass: [.5, 1.9], onyx: [.55, 3.2] } // breaths a second, degrees of the chest
export const BODY = { volt: { hz: 2.6 }, ronin: { hz: 3, z: .9 }, halo: { hz: 1.9, z: .95 }, titan: { hz: 1.5, z: .85 }, viper: { hz: 2.2, z: .9 }, echo: { hz: 3.8, z: .5 }, frost: { hz: 3, z: 1 }, anubis: { hz: 1.7, z: 1 }, brass: { hz: 2.3, z: .55 }, onyx: { hz: 3.2, z: .6 } }
