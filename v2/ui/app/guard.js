// One failing listener must not stop the others or the frame. The error is not swallowed: each one is reported once, as an uncaught error of the page.
const told = new Set()
export function guard(f, ...a) {
  try { return f(...a) } catch (e) {
    const k = e?.message + String(e?.stack || e).split('\n').slice(0, 2).join() // what and where, not who called
    if (!told.has(k)) { told.add(k); reportError(e) }
  }
}
