// The same body for every robot: stands, walks, looks, lifts an arm, strikes, crouches, turns, stumbles. Nothing but the sound tells who it is.
export const LENGTH = 12
const bump = (t, a, d, w) => (t > a && t < a + d ? w * Math.sin((Math.PI * (t - a)) / d) : 0)
export function scene(t, beat = 1.15, lift = 0.09) {
  const go = Math.max(0, Math.min(4.6, t - 0.6)) + Math.max(0, Math.min(1.4, t - 9.2)) * 1.5, walks = (t > 0.6 && t < 5.2) || (t > 9.2 && t < 10.6), feet = [0, 1].map((s) => { const u = ((go / beat + s / 2) % 1 + 1) % 1, n = Math.floor(go / beat + s / 2); return [u < 0.45 ? lift * Math.sin((Math.PI * u) / 0.45) * (walks ? 1 : Math.max(0, 1 - (t - (t < 9 ? 5.2 : 10.6)) * 8)) : 0, 0.6 * (n + Math.min(1, u / 0.45)) - 1.2, 0] })
  const w = walks ? 1 : 0, leg = (s) => w * (0.6 + 1.9 * Math.abs(Math.sin(Math.PI * (go / beat + s / 2)))) + bump(t, 7.7, 0.45, 5) + bump(t, 8.5, 0.5, 4)
  const speed = [w * 0.7 + bump(t, 5.6, 0.9, 2.2), w * 0.7 + bump(t, 6.8, 0.28, 11) + bump(t, 7.15, 0.5, 5), leg(0), leg(1), bump(t, 6.75, 0.4, 3) + bump(t, 10.8, 0.6, 1.6), bump(t, 0.1, 0.5, 1.6) + bump(t, 11.2, 0.5, 2), bump(t, 0.2, 0.2, 7) + bump(t, 11.4, 0.2, 7) + bump(t, 6, 0.25, 6), bump(t, 2.2, 0.3, 5) + bump(t, 7, 0.4, 8) + bump(t, 10.9, 0.3, 7)]
  return { speed, feet }
}
