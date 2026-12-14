export const id = 4

// Float layout follows Bot: x,y,face,hp,act,frame,duration,vx,vy,combo,flash,type.
export default function (me, other, tick, wear, enemyWear) {
  const dx = (other[0] - me[0]) * me[2]
  const gap = Math.abs(dx)
  const enemyAct = other[4]
  let keys = 0
  if (gap > 1.15) keys |= dx > 0 ? 2 : 1
  // Guard during an incoming attack, then attack on a regular press/release cycle.
  if (enemyAct >= 5 && enemyAct <= 10 && other[5] < 18) keys |= 128
  const phase = tick % 34
  if (gap < 2.45 && phase < 8) {
    if (phase < 3)
      keys |= 32 // kick
    else if (phase < 6)
      keys |= 256 // signature
    else keys |= 64 // throw
  }
  if (gap < 1.55 && phase >= 16 && phase < 19) keys |= 16
  if (gap > 2.7 && tick % 90 < 8) keys |= 4 | 32
  return keys
}
