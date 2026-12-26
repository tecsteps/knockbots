// The pages that can be read without the game: /about, /how-to-play, /robots, /robots/<id>, the text of the home page, and what search engines ask for (head, sitemap.xml, llms.txt).
// Everything comes from the game's own lists (ui/app/data.js, keymap.js, controls.js); only the sentences stand here. Used by tools/release.mjs, which writes them as files, and by ui/tool/serve.mjs.
// Checked by ui/tool/pagecheck.mjs. The pictures: ui/tool/pictures.mjs
import fs from 'node:fs'; import path from 'node:path'
export const HOME = 'https://knockbots.com', TITLE = 'Knockbots: free 3D robot fighting game in your browser'
const REPO = 'https://github.com/tecsteps/knockbots', esc = s => String(s).replace(/&/g, '&amp;').replace(/</g, '&lt;').replace(/>/g, '&gt;').replace(/"/g, '&quot;'), WORDS = ['no', 'one', 'two', 'three', 'four', 'five', 'six', 'seven', 'eight', 'nine', 'ten', 'eleven', 'twelve'], num = n => WORDS[n] || n, Cap = s => s[0].toUpperCase() + s.slice(1), low = s => s[0].toLowerCase() + s.slice(1), dot = s => /[.!?]$/.test(s) ? s : s + '.'
// Who they are, in short: docs/CHARACTERS.md, "Who", "Weakness" and "Fighting mind"
const WHO = {
  volt: ['he', 'Volt thinks he is a finished work of art. He wants to be looked at, not touched, and after a hit he checks the paint before the damage. He never admits a mishap.'],
  ronin: ['he', 'Ronin has practised patience for so long that he believes he has it. He answers an approach with his guard and waits for the one good blow. When nothing happens for a while, his thumb begins to pat the leather of the sword rail.'],
  halo: ['she', 'Halo wants a world with less in it. She throws away everything that is bent, except her own feather. In a fight she stays one jump away and trusts the air more than her guard.'],
  titan: ['he', 'Titan weighs 900 kg and does not know how strong he is until he is holding something. He wants to pick things up and have them be better afterwards. It rarely works out for the other robot.'],
  viper: ['she', 'Viper is patient, practical and never loud. She looks for the joint that hurts and stays with it. She circles just out of reach, comes in low for one bite and is gone again.'],
  echo: ['she', 'Echo cannot stand silence and wants somebody to play along. She hops in threes, counts aloud and laughs too early. She almost never guards.'],
  frost: ['he', 'Frost inspects fights. He wants them done properly, on the right form, and he repeats the same steps in the same order. He longs to be thanked and would never say so.'],
  anubis: ['he', 'Anubis is the keeper of a scale. He holds that everything has a weight, and that people ought to be quiet when it is found. He waits for the effect a little too long.'],
  brass: ['he', 'Brass is a boiler from before everybody else, still under pressure and proud of it. He always walks forwards and laughs when he is hit well, because it warms. The gauge on his chest shows how he feels.'],
  onyx: ['it', 'Onyx makes no jokes and strikes no pose. It never speaks. It turns the side with the broken horn away from whoever looks, and goes on until there is nothing left to hit.'] }
const KIND = { Aerial: 'aerial fighter' }, kind = f => KIND[f.style] || low(f.style) // where the style alone is no word for a robot
const PERSON = { he: ['his', 'him'], she: ['her', 'her'], it: ['its', 'it'] }

const module_ = f => import('data:text/javascript,' + encodeURIComponent(fs.readFileSync(f, 'utf8')))
export async function data(app) { // the lists of this copy of the game
  const { FIGHTERS, ARENAS, LEVELS, MOVES, STYLES, SIGNS, ground } = await module_(path.join(app, 'data.js')), { ACTIONS } = await module_(path.join(app, 'keymap.js')), c = fs.readFileSync(path.join(app, 'controls.js'), 'utf8'), pick = n => JSON.parse('{' + new RegExp(n + ' = \\{([^}]*)\\}').exec(c)[1].replace(/(\w+):/g, '"$1":').replace(/'/g, '"') + '}')
  for (const f of FIGHTERS) if (!WHO[f.id] || !SIGNS[f.id] || !STYLES[f.id]) throw Error('ui/tool/pages.mjs has no text for ' + f.id)
  return { FIGHTERS, ARENAS: ARENAS.filter(a => a.ready), LEVELS, MOVES, STYLES, SIGNS, ACTIONS, ground, PAD: pick('PAD'), TOUCH: pick('TOUCH') }
}

/* ---------- head ---------- */
const PUBLISHER = { '@type': 'Organization', '@id': HOME + '/#publisher', name: 'Tecsteps GmbH' }
const game = d => ({ '@type': ['VideoGame', 'WebApplication'], '@id': HOME + '/#game', name: 'Knockbots', url: HOME + '/', description: summary(d), genre: 'Fighting game', playMode: 'https://schema.org/SinglePlayer', gamePlatform: 'Web browser', applicationCategory: 'GameApplication', operatingSystem: 'Any with a browser that supports WebGPU', browserRequirements: 'Requires JavaScript and WebGPU', inLanguage: 'en', isAccessibleForFree: true, offers: { '@type': 'Offer', price: 0, priceCurrency: 'EUR' }, publisher: { '@id': HOME + '/#publisher' }, sameAs: REPO })
const summary = d => `${Cap(num(d.FIGHTERS.length))} robots, ${num(d.ARENAS.length)} arenas and parts that fly off. A free 3D fighting game in your browser: nothing to install, no account.`
const ld = graph => `<script type="application/ld+json">${JSON.stringify({ '@context': 'https://schema.org', '@graph': graph }).replace(/</g, '\\u003c')}</script>`
// picture: { url, alt }, always 1200 x 630
export function head({ title, description, path: at, picture, graph, noindex }) {
  const m = [['description', description], ['og:type', 'website'], ['og:site_name', 'Knockbots'], ['og:title', title], ['og:description', description], ['og:url', HOME + (at || '/')], ...(picture ? [['og:image', HOME + picture.url], ['og:image:width', 1200], ['og:image:height', 630], ['og:image:alt', picture.alt], ['twitter:image', HOME + picture.url]] : []), ['twitter:card', 'summary_large_image'], ['twitter:title', title], ['twitter:description', description]]
  return `<title>${esc(title)}</title>\n${noindex ? '<meta name="robots" content="noindex">' : `<link rel="canonical" href="${HOME + at}">`}\n${m.map(([k, v]) => `<meta ${k.startsWith('og:') ? 'property' : 'name'}="${k}" content="${esc(v)}">`).join('\n')}${graph ? '\n' + ld(graph) : ''}`
}
export const homeHead = (d, picture) => head({ title: TITLE, description: summary(d), path: '/', picture, graph: [{ '@type': 'WebSite', '@id': HOME + '/#site', name: 'Knockbots', alternateName: 'knockbots.com', url: HOME + '/', inLanguage: 'en', publisher: { '@id': HOME + '/#publisher' } }, { ...game(d), ...(picture && { image: HOME + picture.url }) }, PUBLISHER] })

/* ---------- the text of the home page: ui/app/index.html has the place for it, <!--about--> ---------- */
const list = (l, f) => l.map(f).join(', ').replace(/, ([^,]*)$/, ' and $1')
export const about = d => `<section id="about" aria-labelledby="aboutT"><a class="shut" href="/" data-act="resume" data-nav>Close</a><h1 id="aboutT">${TITLE}</h1>
<p>Knockbots is a fighting game with ${num(d.FIGHTERS.length)} robots and ${num(d.ARENAS.length)} arenas. It is free, runs in the browser and needs no installation and no account. Hard fights cost armour, arms and legs.</p>
<p>You fight against the computer, with keyboard, gamepad or touch buttons. ${Cap(num(d.LEVELS.length))} levels go from an opponent that stands still to one that blocks and counters. In the practice room you can try every strike on a practice robot.</p>
<h2>The robots</h2><p>${list(d.FIGHTERS, f => `<a data-out data-nav href="/robots/${f.id}">${f.name}</a> (${kind(f)})`)}. Each has a story, a fighting style and a special move of its own.</p>
<h2>The arenas</h2><p>${list(d.ARENAS, a => a.name)}.</p>
<h2>What you need</h2><p>A current version of Chrome, Edge or Safari with WebGPU. Browsers without WebGPU can play <a data-out data-nav href="/v1/">the first Knockbots</a>, which also has online play.</p>
<p class="more"><a data-out data-nav href="/about">Questions and answers</a> <a data-out data-nav href="/how-to-play">How to play</a> <a data-out data-nav href="/robots">All robots</a></p></section>`

/* ---------- the pages ---------- */
const CSS = `@font-face{font-family:Archivo;src:url(/fonts/archivo.woff2) format("woff2");font-weight:100 900;font-stretch:62% 125%;font-display:swap}
:root{--paint:#ffbb0e;--ink:#17130a;--night:#0d0e12;--paper:#f7f2e6;--m:clamp(16px,4vw,64px)}*{box-sizing:border-box;margin:0;min-width:0}html{-webkit-text-size-adjust:100%}
body{font:500 19px/1.5 Archivo,Arial,sans-serif;color:var(--night);background:var(--paper);-webkit-font-smoothing:antialiased}a{color:inherit}img{display:block;max-width:100%}:focus-visible{outline:4px solid currentColor;outline-offset:4px}
.top{background:var(--night);color:var(--paper);padding:0 var(--m);display:flex;align-items:center;gap:0 28px}.top a{min-height:56px;display:inline-flex;align-items:center;text-decoration:none;font-weight:700}.top a:hover,.top [aria-current]{text-decoration:underline;text-decoration-thickness:3px;text-underline-offset:6px}
.top .home{font-size:26px;font-weight:900;font-variation-settings:"wdth" 88;margin-right:auto}.top .play{background:#ffbb0e;color:#17130a;padding:0 24px;font-weight:900;margin-right:calc(var(--m)*-1)}
.hero{background:var(--paint);color:var(--ink);padding:clamp(28px,5vw,72px) var(--m);position:relative;overflow:hidden}h1{font-weight:900;line-height:.92;font-variation-settings:"wdth" 88;font-size:clamp(44px,9vw,136px);text-wrap:balance}.hero>p{font-size:clamp(20px,2vw,28px);line-height:1.35;font-weight:600;max-width:34em;margin-top:22px;text-wrap:pretty}
.go{display:flex;flex-wrap:wrap;gap:14px;margin-top:32px}.btn{display:inline-flex;align-items:center;min-height:60px;padding:0 28px;font-weight:800;font-size:22px;line-height:1.1;text-decoration:none;background:var(--ink);color:var(--paint);border:4px solid var(--ink)}.btn.line{background:none;color:inherit}main .btn{background:var(--night);color:var(--paper);border-color:var(--night)}.btn:hover{text-decoration:underline;text-decoration-thickness:3px;text-underline-offset:5px}
main{padding:0 var(--m) 72px}.say{font-weight:800;font-size:clamp(22px,2.2vw,28px);line-height:1.25}@media (min-width:900px){.two{display:grid;grid-template-columns:1fr 1fr;gap:0 64px}.two .all{grid-column:1/-1}}section{padding-top:52px;max-width:1240px}h2{font-weight:900;font-size:clamp(30px,3.6vw,48px);line-height:1.02;font-variation-settings:"wdth" 84;text-wrap:balance}h3{font-weight:800;font-size:22px;line-height:1.2;margin-top:28px}section>p{max-width:62ch;margin-top:14px;text-wrap:pretty}
.tiles{display:grid;grid-template-columns:repeat(5,1fr);margin:0 calc(var(--m)*-1)}.tiles a{position:relative;height:clamp(290px,25vw,420px);padding:16px 16px 18px;display:flex;flex-direction:column;justify-content:flex-start;text-decoration:none;overflow:hidden;background:var(--p);color:var(--k)}.tiles b{font-weight:900;font-size:38px;line-height:1;font-variation-settings:"wdth" 80;position:relative}.tiles span{font-weight:700;position:relative}.tiles img{position:absolute;bottom:0;left:50%;width:min(34vw,560px);height:auto;max-width:none;transform:translateX(-50%);transition:transform .2s}.tiles a:hover b,.tiles a:focus-visible b{text-decoration:underline;text-decoration-thickness:4px;text-underline-offset:5px}.tiles a:focus-visible{outline-offset:-8px}
.arenas{display:grid;grid-template-columns:repeat(auto-fill,minmax(230px,1fr));gap:22px;margin-top:22px;padding:0;list-style:none}.arenas img{width:100%;height:auto;aspect-ratio:16/9;object-fit:cover}.arenas b{display:block;font-weight:800;font-size:23px;line-height:1.1;margin-top:10px}
.wide{overflow-x:auto;margin-top:20px}table{border-collapse:collapse;width:100%}th,td{text-align:left;vertical-align:top;padding:11px 20px 11px 0;border-bottom:1px solid #c9c3b4}thead th{border-bottom:4px solid var(--night)}th{font-weight:800}td.k{white-space:nowrap}kbd{font:700 .84em/1 Archivo,Arial,sans-serif;display:inline-block;min-width:1.9em;padding:.4em .5em;text-align:center;border:2px solid currentColor}
.others{display:flex;flex-wrap:wrap;gap:8px 26px;margin-top:16px;padding:0;list-style:none;font-weight:700;font-size:21px}.others a{display:inline-flex;align-items:center;min-height:44px}
.foot{background:var(--night);color:var(--paper);padding:24px var(--m);display:flex;flex-wrap:wrap;gap:4px 28px;font-size:16px;font-weight:600}.foot a{min-height:44px;display:inline-flex;align-items:center}
.one{min-height:min(720px,calc(100vh - 56px));display:flex;flex-direction:column;justify-content:center;padding-right:46vw}.one h1{font-size:min(190px,calc(74vw/var(--n)));white-space:nowrap;position:relative;z-index:1}.one img{position:absolute;right:max(var(--m),6vw);bottom:0;height:94%;width:38vw;object-fit:contain;object-position:50% 100%}.one .style{font-weight:800;font-size:clamp(24px,3vw,40px);margin-top:8px}
@media (max-width:1000px){.tiles{grid-template-columns:repeat(2,1fr)}.tiles a{height:44vw;min-height:210px}.tiles img{width:62vw}}
@media (max-width:700px){body{font-size:18px}.top{flex-wrap:wrap;gap:0 22px}.top .home{flex:1 0 calc(100% - 150px);margin:0}.top a:not(.home,.play){order:2;min-height:44px;font-size:16px}.btn{width:100%;font-size:20px}th,td{padding-right:12px}.one{min-height:0;padding-right:var(--m)}.one img{position:static;height:auto;width:100%;max-height:56vh;margin:18px 0 calc(clamp(28px,5vw,72px)*-1)}.one h1{font-size:min(120px,calc(130vw/var(--n)))}.tiles a{height:240px}.tiles img{width:min(76vw,340px)}.tiles b{font-size:30px}}
@media (prefers-reduced-motion:reduce){*{transition:none!important}}`
const NAV = [['/robots', 'Robots'], ['/how-to-play', 'How to play'], ['/about', 'About']]
function page(d, { at, title, description, picture, graph = [], hero, body, paint, ink, two, play = '/' }) {
  return `<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
${head({ title, description, path: at, picture, graph: [{ '@type': 'WebPage', '@id': HOME + at, url: HOME + at, name: title, description, inLanguage: 'en', isPartOf: { '@type': 'WebSite', '@id': HOME + '/#site', name: 'Knockbots', url: HOME + '/' }, ...(picture && { primaryImageOfPage: HOME + picture.url }) }, ...graph] })}
<meta name="theme-color" content="#0d0e12">
<link rel="icon" href="/assets/icon.svg">
<link rel="manifest" href="/manifest.webmanifest">
<link rel="apple-touch-icon" href="/icons/apple-touch-icon.png">
<link rel="alternate icon" href="/favicon.ico">
<link rel="preload" href="/fonts/archivo.woff2" as="font" type="font/woff2" crossorigin>
<style>${CSS}</style>
</head>
<body${paint ? ` style="--paint:${paint};--ink:${ink}"` : ''}>
<nav class="top" aria-label="Knockbots"><a class="home" href="/">KNOCKBOTS</a>${NAV.map(([u, n]) => `<a href="${u}"${u === at ? ' aria-current="page"' : ''}>${n}</a>`).join('')}<a class="play" href="${play}">Play</a></nav>
${hero}
<main${two ? ' class="two"' : ''}>
${body}
</main>
<footer class="foot"><a href="/">Knockbots</a>${NAV.map(([u, n]) => `<a href="${u}">${n}</a>`).join('')}<a href="/legal/imprint">Imprint</a><a href="/legal/privacy">Privacy</a><a href="/legal/terms">Terms</a><a href="${REPO}">Source code on GitHub</a></footer>
</body>
</html>
`
}
const crumbs = (...l) => ({ '@type': 'BreadcrumbList', itemListElement: l.map(([name, at], i) => ({ '@type': 'ListItem', position: i + 1, name, item: HOME + at })) })
const tiles = d => `<div class="tiles">${d.FIGHTERS.map((f, i) => `<a href="/robots/${f.id}" style="--p:${d.ground(f)};--k:${f.ink}"><b>${f.name}</b><span>${f.style}</span><img src="/pictures/face-${f.id}.webp" width="480" height="240" alt="${esc(LOOKS[f.id])}"${i > 4 ? ' loading="lazy"' : ''}></a>`).join('')}</div>`
const arenas = d => `<ul class="arenas">${d.ARENAS.map(a => `<li><img src="/assets/thumb_${a.id}.webp" width="384" height="216" loading="lazy" alt="${esc(`The arena ${a.name}: ${low(a.place)}`)}"><b>${a.name}</b>${a.place}</li>`).join('')}</ul>`
const LOOKS = { // what the pictures show
  volt: 'Volt, a broad yellow robot with an antenna and large boxing fists', ronin: 'Ronin, a slim robot in red samurai armour with a wide hat and two golden horns', halo: 'Halo, a white and gold robot with metal feathers as wings and a ring behind her head', titan: 'Titan, a huge rusty green robot with containers as shoulders, exhaust pipes and a chain',
  viper: 'Viper, a green snake robot with an open hood and a tail', echo: 'Echo, a slender pink and grey robot with long ears and springs in her body', frost: 'Frost, a square light blue robot built from a freezer, with ice on the shoulders', anubis: 'Anubis, a tall black and gold robot with the head of a jackal and a blue collar',
  brass: 'Brass, a round copper robot with a gauge on his chest and a chimney on his back', onyx: 'Onyx, a hunched black robot with claws, spikes and a fire inside' }

const kbd = k => `<kbd>${k.replace(/^Key/, '')}</kbd>`, keys = s => s.split('+').map(k => `<kbd>${k}</kbd>`).join(' + ')
export function pages(d, share) { // address -> html. share: the sharing picture of the game
  const out = new Map(), n = num(d.FIGHTERS.length), N = Cap(n), arenasN = num(d.ARENAS.length)
  out.set('/robots', page(d, { at: '/robots', title: `The ${n} robots of Knockbots`, description: `${list(d.FIGHTERS, f => f.name)}: where the ${n} robots of Knockbots come from, how they fight and what their special moves do.`, picture: { url: '/pictures/share-robots.jpg', alt: `The ${n} robots of Knockbots` },
    graph: [crumbs(['Knockbots', '/'], ['Robots', '/robots']), { '@type': 'ItemList', name: `The ${n} robots of Knockbots`, itemListElement: d.FIGHTERS.map((f, i) => ({ '@type': 'ListItem', position: i + 1, name: f.name, url: HOME + '/robots/' + f.id })) }],
    hero: `<header class="hero"><h1>${N} robots</h1><p>Each has a past, a temper and one move that nobody else has. You can play every one of them from the start.</p></header>`,
    body: `${tiles(d)}
<section><h2>Special moves side by side</h2><div class="wide"><table><thead><tr><th>Robot</th><th>Style</th><th>Special move</th><th>What it does</th><th>Strength</th></tr></thead><tbody>${d.FIGHTERS.map(f => `<tr><th scope="row"><a href="/robots/${f.id}">${f.name}</a></th><td>${f.style}</td><td>${f.sig}</td><td>${f.sigDoes}</td><td>${f.trait}</td></tr>`).join('')}</tbody></table></div></section>
<section><h2>Which one first?</h2><p>Volt is the one you meet on the home screen, and his armour is average. He boxes with quick jabs, and jabs bring his special move back sooner. If you want to know how a robot moves before you fight with it, open the practice room and choose it there. The keys are the same for all ${n}: see <a href="/how-to-play">how to play</a>.</p></section>` }))

  d.FIGHTERS.forEach((f, i) => { const [he, who] = WHO[f.id], [his, him] = PERSON[he], at = '/robots/' + f.id, next = d.FIGHTERS[(i + 1) % d.FIGHTERS.length]
    out.set(at, page(d, { at, title: `${f.name}, the ${kind(f)} | Knockbots robots`, description: `${f.name} is the ${kind(f)} among the ${n} robots of Knockbots. ${Cap(his)} special move: ${f.sig} (${low(f.sigDoes)}). Story, fighting style and how to beat ${him}.`, two: true, paint: d.ground(f), ink: f.ink, play: '/solo/' + f.id, picture: { url: `/pictures/share-${f.id}.jpg`, alt: LOOKS[f.id] },
      graph: [crumbs(['Knockbots', '/'], ['Robots', '/robots'], [f.name, at])],
      hero: `<header class="hero one" style="--n:${f.name.length}"><h1>${f.name}</h1><p class="style">${f.style}</p><p>${esc(f.story)}</p><div class="go"><a class="btn" href="/solo/${f.id}">Fight as ${f.name}</a><a class="btn line" href="/practice/${f.id}/${f.lesson}">Practise ${f.sig}</a></div><img src="/pictures/${f.id}.webp" alt="${esc(LOOKS[f.id])}" fetchpriority="high"></header>`,
      body: `<section><h2>Who ${he} is</h2><p>${who}</p><p class="say">${esc(f.line)}</p></section>
<section><h2>How ${he} fights</h2><p>${f.note}</p><p>When the computer plays ${him}: ${esc(low(d.STYLES[f.id]))}</p></section>
<section><h2>Special move: ${f.sig}</h2><p>${f.move}</p><p>The special move is on ${kbd(d.ACTIONS.find(a => a.id === 'signature').key)}, on a gamepad on ${d.PAD.signature} and on a phone on the button ${d.TOUCH.signature}.</p></section>
<section><h2>How to beat ${him}</h2>${d.SIGNS[f.id].map(s => `<p><b>You see:</b> ${s.see}.<br><b>You do:</b> ${dot(low(s.answer))}</p>`).join('')}<p>The game shows such hints during a fight, too. You can switch them off in the settings.</p></section>
<section class="all"><h2>The others</h2><ul class="others">${d.FIGHTERS.filter(x => x !== f).map(x => `<li><a href="/robots/${x.id}">${x.name}</a></li>`).join('')}</ul><div class="go"><a class="btn" href="/robots/${next.id}">Next robot: ${next.name}</a></div></section>` })) })

  const groups = [...new Set(d.MOVES.map(m => m.group))], sp = d.MOVES.find(m => m.id === 'signature')
  out.set('/how-to-play', page(d, { at: '/how-to-play', title: 'How to play Knockbots: controls and moves', description: 'All controls of Knockbots for keyboard, gamepad and touch, the full list of strikes, guards and throws, and how a fight is won.', picture: share, graph: [crumbs(['Knockbots', '/'], ['How to play', '/how-to-play'])],
    hero: `<header class="hero"><h1>How to play</h1><p>Two robots, one round. Whoever goes down first has lost. If the clock runs out, the robot with more health wins.</p><div class="go"><a class="btn" href="/practice/volt/jab">Open the practice room</a><a class="btn line" href="/solo/volt">Fight</a></div></header>`,
    body: `<section><h2>Controls</h2><div class="wide"><table><thead><tr><th>Action</th><th>Keyboard</th><th>Gamepad</th><th>Touch</th></tr></thead><tbody>${d.ACTIONS.map(a => `<tr><th scope="row">${a.name}</th><td>${kbd(a.key)}</td><td>${d.PAD[a.id]}</td><td>${d.TOUCH[a.id]}</td></tr>`).join('')}<tr><th scope="row">Pause</th><td><kbd>Esc</kbd></td><td>Start</td><td>Pause</td></tr></tbody></table></div><p>The arrow keys also move. Every key of a fight can be changed under <a href="/settings/controls">Settings, Controls</a>.</p></section>
<section><h2>Moves</h2><p>The keys are for a robot that faces right. When it faces left, ${keys('A')} and ${keys('D')} change places.</p>${groups.map(g => `<h3>${g}</h3><div class="wide"><table><tbody>${d.MOVES.filter(m => m.group === g).map(m => `<tr><th scope="row">${m === sp ? 'Special move' : m.name}</th><td class="k">${keys(m.keys)}</td><td>${m === sp ? 'Different for every robot, see below.' : m.tip}</td></tr>`).join('')}</tbody></table></div>`).join('')}</section>
<section><h2>Special moves</h2><p>After a special move the robot needs time before it can do the next one.</p><div class="wide"><table><tbody>${d.FIGHTERS.map(f => `<tr><th scope="row"><a href="/robots/${f.id}">${f.name}</a></th><td>${f.sig}</td><td>${f.move}</td></tr>`).join('')}</tbody></table></div></section>
<section><h2>Three things that help</h2><p>Guard, then answer. A guard that comes just before the hit is a perfect guard.</p><p>A throw goes through a guard, but you have to be close and need both arms.</p><p>Look after your limbs. Arms and legs can come off, and without them some moves are gone. If you do not like that, choose “Stay whole” before the fight.</p></section>` }))

  const q = [
    ['What is Knockbots?', `Knockbots is a 3D fighting game that runs in a web browser. You choose one of ${n} robots and fight against the computer in one of ${arenasN} arenas. Hard hits tear off armour, arms and legs. You can also set the robots to stay whole.`],
    ['What does it cost?', 'Nothing. You need no account and there is nothing to install. There are no ads.'],
    ['Which browser do I need?', 'A current version of Chrome, Edge or Safari with hardware acceleration switched on. The fights are drawn with WebGPU. If your browser does not have it, you can play <a href="/v1/">the first Knockbots</a>, which runs without WebGPU.'],
    ['Does it run on a phone?', 'Yes, if the browser of the phone supports WebGPU. The game then shows touch buttons. On slow devices, a lower picture quality in the settings helps.'],
    ['Can I put it on my phone like an app?', 'Yes, and there is no store in between. On Android open the menu of Chrome and choose “Add to Home screen”. On an iPhone or iPad tap Share in Safari and choose “Add to Home Screen”. The game then opens from its own icon, without the bars of the browser. It still needs an internet connection.'],
    ['Can I use a gamepad?', 'Yes. Connect it and press a button. All controls are listed under <a href="/how-to-play">how to play</a>.'],
    ['Can I play online against other people?', 'Not in the current game yet: here you fight against the computer. The <a href="/v1/">first Knockbots</a> is still there and has online play.'],
    ['How hard is it?', `There are ${num(d.LEVELS.length)} levels: ${d.LEVELS.map(l => `${l.name} (${low(l.does)})`).join(', ')}. The <a href="/practice/volt/jab">practice room</a> lets you try every strike on a practice robot.`],
    ['Are there flashing lights?', 'Yes. The game contains bright flashes and rapid camera movement. The arena Overdrive has strobe lights; the game asks before the first fight there and offers a calmer version. “Reduce motion” in the settings makes every arena calmer. This is no guarantee. Stop playing if you feel unwell.'],
    ['Who makes it?', `Tecsteps GmbH. The code is open source under the MIT licence and can be read <a href="${REPO}">on GitHub</a>. Recordings and libraries by others keep their own licences. Some sounds, music and voices were made with AI; the <a href="/legal/credits">credits</a> say which.`],
  ]
  out.set('/about', page(d, { at: '/about', title: 'About Knockbots: questions and answers', description: `What Knockbots is, what it costs (nothing), which browsers and phones run it, whether you can play online, and who makes it.`, two: true, picture: share, graph: [crumbs(['Knockbots', '/'], ['About', '/about']), game(d), PUBLISHER],
    hero: `<header class="hero"><h1>About Knockbots</h1><p>A free fighting game with ${n} robots that you open like any other web page.</p><div class="go"><a class="btn" href="/">Play Knockbots</a><a class="btn line" href="/robots">Meet the robots</a></div></header>`,
    body: `${q.map(([a, b]) => `<section><h2>${a}</h2><p>${b}</p></section>`).join('\n')}
<section class="all"><h2>The ${arenasN} arenas</h2>${arenas(d)}</section>` }))
  return out
}

/* ---------- for machines ---------- */
// dates: address -> day of the last change of its text; an address without one gets no date
export const sitemap = (urls, dates = {}) => `<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n${urls.map(u => `<url><loc>${HOME + u}</loc>${dates[u] ? `<lastmod>${dates[u]}</lastmod>` : ''}</url>`).join('\n')}\n</urlset>\n`
export const robots = `User-agent: *\nAllow: /\n\nSitemap: ${HOME}/sitemap.xml\n`
// a proposal (llmstxt.org), not a standard; Google Search ignores it
export const llms = d => `# Knockbots

> ${summary(d)} Playable at ${HOME}/

Knockbots is made by Tecsteps GmbH and is open source (MIT). It needs a browser with JavaScript and WebGPU: a current Chrome, Edge or Safari. The current game is played against the computer. The first version, at ${HOME}/v1/, runs without WebGPU and has online play.

## Pages

- [Play](${HOME}/): the game itself
- [About](${HOME}/about): questions and answers
- [How to play](${HOME}/how-to-play): controls for keyboard, gamepad and touch, and all moves
- [Robots](${HOME}/robots): all ${num(d.FIGHTERS.length)} robots

## Robots

${d.FIGHTERS.map(f => `- [${f.name}](${HOME}/robots/${f.id}): ${kind(f)}. Special move ${f.sig}: ${dot(low(f.sigDoes))}`).join('\n')}

## Arenas

${d.ARENAS.map(a => `- ${a.name}: ${low(a.place)}`).join('\n')}

## Source code

- [GitHub](${REPO})
`
