// Shared by the capture tools: installed Chrome on the real GPU, one page per shot.
import { createRequire } from 'node:module'
import { execSync } from 'node:child_process'
import { serve } from '../tools/serve.mjs'
const require = createRequire(import.meta.url)
function playwright() {
  try { return require('playwright') } catch {}
  const root = execSync('npm root -g').toString().trim()
  return require(root + '/playwright')
}
export async function open({ headless = true, base } = {}) {
  const { chromium } = playwright()
  const server = base ? { url: base, close() {} } : await serve()
  // Unquantised timestamp queries need the developer feature switch.
  const browser = await chromium.launch({ channel: 'chrome', headless, args: ['--enable-unsafe-webgpu', '--enable-webgpu-developer-features', '--use-angle=metal', "--enable-gpu", '--hide-scrollbars'] })
  return { browser, server, async close() { await browser.close(); server.close() } }
}
// Opens a route, waits for data-state and collects every error the page raised.
export async function visit(browser, url, { width = 1920, height = 1080, state = /ready|unsupported/, timeout = 120000, init } = {}) {
  const touch = process.env.KB_TOUCH === '1', context = await browser.newContext({ viewport: { width, height }, deviceScaleFactor: 1, hasTouch: touch, isMobile: touch })      // KB_TOUCH=1: as a phone, the camera goes nearer there
  const page = await context.newPage()
  if (init) await page.addInitScript(init)
  const errors = []
  page.on('console', (m) => { const t = m.text(); if (m.type() === 'error' || /validation|WebGPU/i.test(t) && m.type() === 'warning') errors.push(t.slice(0, 1800)) })
  page.on('pageerror', (e) => errors.push(String(e.stack || e).slice(0, 1800)))
  page.on('response', (r) => { if (r.status() >= 400) errors.push(r.status() + ' ' + r.url()) })
  await page.goto(url)
  try { await page.waitForFunction((s) => new RegExp(s).test(document.documentElement.dataset.state || ''), state.source, { timeout }) } catch { errors.push('timeout: page never became ready') }
  return { page, context, errors }
}
export const info = (page) => page.evaluate(() => (window.kb?.m ? { ...window.kb.info(), gpuErrors: window.kbErrors || [] } : null))
