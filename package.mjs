// Bundle the offline game without a server or third-party runtime.
import { readFileSync, writeFileSync } from 'node:fs'
import { createHash } from 'node:crypto'
import { strict as assert } from 'node:assert'

const read = (file) => readFileSync(new URL(file, import.meta.url))
const source = (file) => read(file).toString('utf8')
const encoded = source('binary.js').split('"')[1]
assert.deepEqual(Buffer.from(encoded, 'base64'), read('fight.wasm'), 'Rebuild with ./build.sh first')

const art = Array.from({ length: 5 }, (_, i) => read('art/' + i + '.png').toString('base64'))
const html = source('index.html')
  .replace('<link rel="stylesheet" href="style.css">', () => '<style>' + source('style.css') + '</style>')
  .replace(/<script src="([\w.-]+\.js)"><\/script>/g, (_, file) => {
    const script = source(file)
    assert(!/<\/script/i.test(script), 'Cannot inline ' + file)
    return '<script>\n' + script + '\n</script>'
  })
assert(!/<(?:script|link) [^>]*(?:src|href)=/i.test(html))
const digest = createHash('sha256').update(html).update(art.join('')).digest('hex').slice(0, 12)
const bootstrap = `<script>
window.knockbotsBuild = "${digest}"
window.knockbotsArt = ${JSON.stringify(art)}.map(data =>
  URL.createObjectURL(new Blob([Uint8Array.from(atob(data), c => c.charCodeAt(0))], {type:'image/png'})))
</script>`
const output = html.replace('<body>', () => '<body>' + bootstrap)
writeFileSync(new URL('Knockbots.html', import.meta.url), output)
console.log('Knockbots.html', digest, Buffer.byteLength(output), 'bytes')
