// When is a machine knocked against the edge of the stage? The game's Director (../../../runtime/director.js) reports "wall" itself since director.patch was applied.
// The rule stands here a second time so that wall.test.mjs can compare the two. (The add-on that reported it from outside is gone: with the patch every knock would sound twice.)
import { ACT } from '../../../runtime/director.js'
export const SOUNDS = ['@arena.wall', '@self.body', '@self.loose']
export const EDGE = 4.6, SLOW = 0.045                      // stage half width in fight.cpp; metres per tick below which a machine only leans on it
export function wallHit(now, before) {
  const speed = Math.max(Math.abs(before.vx), Math.abs(now.x - before.x)), side = Math.sign(now.x)
  if (Math.abs(now.x) < EDGE - 1e-4 || Math.abs(before.x) >= EDGE - 1e-4 || speed < SLOW || ![ACT.Hit, ACT.Tripped].includes(now.act)) return null
  return { x: side * EDGE, y: now.y + 1, energy: Math.min(1, 0.3 + (speed - SLOW) * 5) }
}
