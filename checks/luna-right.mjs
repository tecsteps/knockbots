// Independent frame controller. Bot view order follows struct Bot in fight.cpp.
export const id = 7 // Anubis

export default function (me, other, tick, wear, enemyWear) {
  const dx = other[0] - me[0]
  const dist = Math.abs(dx)
  const toward = dx > 0 ? 2 : 1
  const away = dx > 0 ? 1 : 2

  // Hold a compact guard through dangerous startup, then punish recovery.
  const enemyAttack = [5, 6, 7, 8, 9, 10, 15, 16, 17, 18, 19, 20, 21, 22, 23, 24, 25, 26, 27, 28].includes(
    other[4] | 0,
  )
  if (enemyAttack && other[5] < 13 && dist < 2.45) {
    if ((other[4] | 0) === 7 && other[5] < 9 && dist < 1.65) return away | 4
    return 128
  }
  // Anubis pulls the opponent closer; use when in range or closing.
  if (me[4] === 0 && me[5] === 0 && tick % 246 < 1 && dist < 3.2) return 256
  // Repeated low boot pressures safely; tap/release pattern keeps edge triggers alive.
  if (dist > 1.95) return toward | (tick % 3 === 0 ? 32 : 0)
  if (me[4] === 0 && tick % 3 === 0) return 32
  if (me[4] === 0 && tick % 3 === 1) return 0
  return 128
}
