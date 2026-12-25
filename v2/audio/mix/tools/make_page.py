#!/usr/bin/env python3
"""make_page.py FIGHTS ITEMS: turns rendered sounds into ../../listen (audio/*.mp3 and data.json).
FIGHTS: folder of render.mjs --v1. ITEMS: robots/, hits/, world/ from the tracks' render tools run on mix/dist (see make_page.sh).
Old and new version of the same thing are brought to the same loudness, so that louder does not win. Files are only encoded when they changed."""
import hashlib, json, os, re, subprocess, sys
import numpy as np, soundfile as sf
me = os.path.dirname(os.path.abspath(__file__)); L = os.path.abspath(me + '/../../listen'); D = os.path.abspath(me + '/../dist'); SR = 48000
fights, items = sys.argv[1:3]; os.makedirs(L + '/audio', exist_ok=True); used, cache = set(), {}
CACHE = items + '/.cache.json'; cache = json.load(open(CACHE)) if os.path.exists(CACHE) else {}
def read(p):
    if p.endswith('.f32'): return np.fromfile(p, 'f4').reshape(-1, 2)
    x, sr = sf.read(p, dtype='float32', always_2d=True); assert sr == SR, p; return np.repeat(x, 2, 1) if x.shape[1] == 1 else x
def lufs(x):
    t = subprocess.run(['ffmpeg', '-hide_banner', '-nostats', '-f', 'f32le', '-ar', '48000', '-ac', '2', '-i', '-', '-af', 'apad=whole_dur=1,ebur128', '-f', 'null', '-'], input=x.astype('f4').tobytes(), capture_output=True).stderr.decode(); return float(re.findall(r'I:\s+(-?[\d.]+)', t)[-1])
def put(name, x, target=-19.0, kbps=160):
    """Writes one file. Gain to the target, never above -1.5 dBFS."""
    if isinstance(x, str): x = read(x)
    key = hashlib.sha1(x.tobytes() + f'{target} {kbps}'.encode()).hexdigest(); out = f'{L}/audio/{name}.mp3'; used.add(name + '.mp3')
    if cache.get(name, {}).get('key') == key and os.path.exists(out): return cache[name]['entry']
    g = target - lufs(x) if target is not None else 0; g = min(g, -1.5 - 20 * np.log10(np.abs(x).max() + 1e-9)); y = x * 10 ** (g / 20)
    os.makedirs(os.path.dirname(out), exist_ok=True); subprocess.run(['ffmpeg', '-v', 'error', '-y', '-f', 'f32le', '-ar', '48000', '-ac', '2', '-i', '-', '-c:a', 'libmp3lame', '-b:a', f'{kbps}k', '-map_metadata', '-1', out], input=y.astype('f4').tobytes(), check=True)
    n = 320; e = np.array([np.sqrt(np.mean(b ** 2)) for b in np.array_split(y, n)]); w = np.clip((20 * np.log10(e + 1e-9) + 48) / 40 * 100, 0, 100).astype(int)
    entry = dict(file=name + '.mp3', seconds=round(len(x) / SR, 2), wave=w.tolist()); cache[name] = dict(key=key, entry=entry); return entry
def pair(name, new, old, **o):
    """Both versions at one loudness: the one that can be brought up less decides."""
    a, b = read(new) if isinstance(new, str) else new, read(old) if isinstance(old, str) and os.path.exists(old) else None if isinstance(old, str) else old
    if b is None: return dict(v2=put(name + '.v2', a, o.get('target', -19)))
    room = [-1.5 - 20 * np.log10(np.abs(x).max() + 1e-9) + lufs(x) for x in (a, b)]; t = min(o.get('target', -19), *room); return dict(v2=put(name + '.v2', a, t), v1=put(name + '.v1', b, t))
part = lambda id, name, files, **o: dict(id=id, name=name, files=files, **o)
ARENAS = {'neon-heights': ('neon_heights', 'Neon Heights'), 'sunset-shrine': ('sunset_shrine', 'Sunset Shrine'), 'ironworks': ('ironworks', 'Ironworks'), 'earthrise': ('earthrise', 'Earthrise'), 'lost-circuit': ('lost_circuit', 'Lost Circuit')}
ROBOTS = dict(volt='VOLT', ronin='RONIN', halo='HALO', titan='TITAN', viper='VIPER', echo='ECHO', frost='FROST', anubis='ANUBIS', brass='BRASS', onyx='ONYX')
ABOUT = dict(volt='Electric service machine, 420 kg.', ronin='Swordsman, 310 kg.', halo='Light ceramic machine on jets, 180 kg.', titan='Old, rusty hydraulic loader, 900 kg.', viper='Thin and fast, 210 kg.', echo='Plastic and speakers, 190 kg.', frost='Cooling machine, 480 kg.', anubis='Turbine and bronze, 290 kg.', brass='Steam engine, 700 kg.', onyx='Stone and glowing metal, 540 kg.')
# ---- Fights
MOVES = dict(jab='Jab', boot='Boot', throw='Throw', low='Low kick', sweep='Sweep', dive='Dive kick', upper='Uppercut', airjab='Air jab', roundhouse='Roundhouse', headbutt='Headbutt', backfist='Backfist')
PART = dict(arm_L='an arm', arm_R='an arm', leg_L='a leg', leg_R='a leg', head='the head', pauldron_L='shoulder armour', pauldron_R='shoulder armour', shin='shin armour')
def story(log, robots):
    out = []; last = {}
    for e in log:
        if e['type'] != 'event': continue
        k, _, rest = e['event'].partition('.'); who, foe = (robots[e['side']], robots[1 - e['side']]) if e['side'] in (0, 1) else ('', ''); m = MOVES.get(rest, 'Special move' if rest.startswith('signature') else rest); text = None
        if e['event'] == 'round.fight': text = 'Fight starts'
        elif k == 'hit': text = f'{who}: {m}'
        elif k == 'block': text = f'{foe} blocks: {m}'
        elif k == 'parry': text = f'{foe} perfect guard: {m}'
        elif k == 'clash': text = 'Both hit at once'
        elif k == 'break': text = f'{who} loses {PART.get(rest, rest)}'
        elif k == 'slam': text = f'{who} hits the floor'
        elif k == 'wall': text = f'{who} hits the edge'
        elif e['event'] == 'ko': text = f'{who} knocked out'
        elif k == 'timeup': text = 'Time is up'
        elif k == 'result': text = 'Result'
        if text and last.get(text, -9) < e['t'] - 0.3: out.append(dict(t=round(e['t'], 2), name=text)); last[text] = e['t']
    return sorted(out, key=lambda e: e['t'])
F = []
for id, (a, name) in ARENAS.items():
    f = json.load(open(f'{me}/../fights/{a}.json')); r = [ROBOTS[x] for x in f['fighters']]; log = json.load(open(f'{fights}/{a}.log.json'))['log']
    F.append(dict(id=id, name=f'{r[0]} against {r[1]}, {name}', parts=[part('full', 'Whole fight', pair(f'fights/{a}', f'{fights}/{a}.wav', f'{fights}/{a}.v1.wav'), together=True, events=story(log, r), listen=['Can you follow the fight with your eyes closed?', 'Do hits, blocks and lost parts sound different enough?', 'Is the music at the right level under the fight?'])] + ([part('music', 'Music under it', dict(v2=put(f'fights/{a}.music.v2', f'{fights}/{a}.music.wav', -21)), about='The same moment of the same fight, music alone, with every step back that the hits cause.', together=True, alone='New version only.', events=story(log, r))] if os.path.exists(f'{fights}/{a}.music.wav') else [])))
# ---- Robots
R = []
for i, (r, name) in enumerate(ROBOTS.items()):
    b = f'{items}/robots/{r}/'; h = f'{items}/hits/'; P = lambda id, title, new, old, **o: part(id, title, pair(f'robots/{r}/{id}', new, old, target=-20), **o)
    no = 'The old version has no sound for this: no motor, no joints, no steps.'
    R.append(dict(id=r, name=name, about=ABOUT[r], parts=[P('moving', 'Moving', b + 'demo_v2.wav', b + 'none', alone=no, listen=['Would you know this robot with your eyes closed?', 'Is it a machine, or does anything sound like a voice or an animal?']),
        P('strikes', 'Own blows', b + 'strikes_v2.wav', b + 'strikes_v1.wav', about='Two jabs, uppercut, boot, roundhouse, special move. Only the robot, no contact.'),
        P('special', 'Special move', f'{h}{50 + i}_signature_{r}__v2.f32', f'{h}{50 + i}_signature_{r}__v1.f32', listen=['Does it fit this robot and no other?']),
        P('armour', 'Being hit', f'{h}{10 + i}_armour_{r}__v2.f32', f'{h}{10 + i}_armour_{r}__v1.f32', about='Jab, boot and roundhouse land on this robot.', listen=['Which material do you hear?']),
        P('failing', 'Badly damaged', b + 'faults_v2.wav', b + 'faults_v1.wav', about='Under a third of its health: standing, walking, one arm movement.', listen=['Does the motor sound broken, or only different?']),
        P('power', 'Power up and down', b + 'power_v2.wav', b + 'power_v1.wav', about='Switched on before the fight, then knocked out after 5 seconds.')]))
# ---- Hits
def hit(id, scene, name, about, **o): h = f'{items}/hits/{scene}__'; return dict(id=id, name=name, about=about, parts=[part('sound', 'Sound', pair(f'hits/{id}', h + 'v2.f32', h + 'v1.f32', target=-19), **o)])
H = [hit('light-to-heavy', '03_light_to_heavy', 'Light to heavy', 'Jab, low kick, air jab, sweep, boot, backfist, roundhouse.', listen=['Does the weight grow from the first to the last?']),
     hit('all-moves', '08_moves', 'Other moves', 'Headbutt, backfist, uppercut, sweep, dive kick, boot.'), hit('exchange', '06_exchange', 'Quick exchange', 'Seventeen hits in twelve seconds.', listen=['Do hits sound too much alike after a while?']),
     hit('jabs', '01_jabs_repeated', 'Eight jabs', 'The same jab eight times.'), hit('boots', '02_boots_repeated', 'Six boots', 'The same kick six times.'),
     hit('hit-block-guard', '07_jab_block_parry_kick', 'Hit, block, perfect guard', 'A jab lands, a jab is blocked, a jab meets a perfect guard, a roundhouse lands.', listen=['Do you know at once which one was blocked?']),
     hit('blocks', '21_block_light_heavy', 'Blocks', 'Two jabs, a boot and a roundhouse, all blocked.'), hit('perfect-guard', '22_perfect_guard', 'Perfect guard', 'Twice, light and heavy.'), hit('clash', '23_clash_guardbreak', 'Clash, guard break', 'Both hit at once, then a boot goes through the guard.'),
     hit('throw', '24_throw_grab_carry_slam', 'Throw', 'TITAN grabs, lifts and slams FROST.', listen=['Is the slam heavy enough?']), hit('bare-frame', '20_bare_frame', 'Without armour', 'Hits on the bare frame after the plates are gone.'),
     hit('lose-armour', '40_lose_pauldron_shin', 'Losing armour', 'A shoulder plate, then a shin plate.'), hit('lose-arm', '41_lose_arm', 'Losing an arm', 'ONYX loses an arm.'), hit('lose-leg', '43_lose_leg', 'Losing a leg', 'TITAN loses a leg.'), hit('lose-head', '42_lose_head', 'Losing the head', 'VOLT loses the head.'), hit('knock-out', '44_ko', 'Knock-out blow', 'The last hit and the fall.', listen=['Is it clearly the biggest moment of the fight?']),
     *[hit('floor-' + id, f'{30 + i}_floor_{a}', 'Floor of ' + n, 'Thrown down, tripped, a lost leg lands' + ', edge of the stage.') for i, (id, (a, n)) in enumerate(ARENAS.items())]]
# ---- Arenas
W = items + '/world/'; A = []
for id, (a, name) in ARENAS.items():
    A.append(dict(id=id, name=name, parts=[part('place', 'The place', pair(f'arenas/{a}.place', f'{W}arena_{a}.wav', f'{W}v1_arena_{a}.wav', target=-24), about='The arena alone for a minute. The fight gets more intense from 10 to 50 seconds.', listen=['Where are you, with your eyes closed?', 'Does anything repeat too often?']),
        part('round', 'Start, clock, knock-out', pair(f'arenas/{a}.round', f'{W}round_{a}.wav', f'{W}v1_round.wav', target=-20), about='New: ready, start at 4 s, three beats of the clock from 8 s, knock-out at 15 s, time up at the end. Old: ready, fight, knock-out, win; the same in every arena.')]))
A.append(dict(id='menu', name='Menu sounds', parts=[part('sound', 'Sound', pair('arenas/menu', W + 'ui_all.wav', W + 'v1_ui.wav', target=-24), about='New: moving, tabs, slider, choosing, confirming, back, on, off, error, open, close, pause, resume, match, start. Old: one sound for everything.')]))
# ---- Music: put together from the shipped files exactly as the game does it
C = json.load(open(D + '/content.json')); dec = {}
def clip(id):
    if id not in dec: dec[id] = np.frombuffer(subprocess.run(['ffmpeg', '-v', 'error', '-i', f"{D}/{C['clips'][id]['file']['opus']}", '-f', 'f32le', '-ac', '2', '-ar', '48000', '-'], capture_output=True, check=True).stdout, 'f4').reshape(-1, 2)
    return dec[id]
def piece(n, stems, bars, first=0):
    m = C['music'][n]; ln = m['length'] * SR; y = np.zeros((int(ln * (bars + 1)) + 9 * SR, 2), 'f4')
    for s in stems:
        ids = m['stems'][s][first:first + bars]
        for i, id in enumerate(ids): x = clip(id); a = int(round(i * ln)); x = x[:len(y) - a]; y[a:a + len(x)] += x
    end = int(ln * len(m['stems'][stems[0]][first:first + bars])); y = y[:end].copy(); k = SR * 2; y[-k:] *= np.linspace(1, 0, k)[:, None] ** 2; return y
M = []; old = items + '/music_v1/'
for id, n, name in [*((i, a, x) for i, (a, x) in ARENAS.items()), ('menu', 'menu', 'Menu'), ('select', 'select', 'Choosing a robot')]:
    st = C['music'][n]['stems']; full = len(st['base']); P = []
    if 'fight' in st:
        P = [part('fight', 'In the fight', pair(f'music/{n}.fight', piece(n, ['base', 'fight'], full - 1), f'{old}v1_{n}.wav', target=-19), about='The whole piece once. In the game it comes back without the introduction.', listen=['Does it fit the arena?', 'Do the instruments sound played, or programmed?']), part('final', 'Last seconds of a fight', dict(v2=put(f'music/{n}.final', piece(n, ['base', 'fight', 'final'], 5, 4), -18.5)), alone='New version only.', about='All layers, as when one robot is nearly beaten.'), part('calm', 'Calm layer', dict(v2=put(f'music/{n}.calm', piece(n, ['base'], 5), -22)), alone='New version only.', about='Before the start and after the result.')]
        for k, t in (('win', 'Won'), ('lose', 'Lost'), ('draw', 'Draw')):
            x = clip(C['music'][f'{n}_{k}']['stems']['base'][0]); P.append(part(k, t, dict(v2=put(f'music/{n}.{k}', x, -20)), alone='New version only.'))
    else: P = [part('piece', 'Piece', pair(f'music/{n}.piece', piece(n, ['base'], full - 1), f'{old}v1_{n}.wav', target=-20))]
    M.append(dict(id=id, name=name, parts=P))
S = [dict(id='fights', name='Fights', about='Five whole fights, one in each arena. Every robot fights once. Change between old and new while it plays: it stays at the same moment.', items=F), dict(id='robots', name='Robots', about='Each robot alone.', items=R), dict(id='hits', name='Hits', about='Blows, blocks, throws, lost parts and floors.', items=H), dict(id='arenas', name='Arenas', about='The places, their signals, and the menu sounds.', items=A), dict(id='music', name='Music', about='One piece for each arena, with layers and endings, and two for the menus.', items=M)]
show = f'{L}/../mix/showcase/knockbots-v2-showcase.wav'
if os.path.exists(show): S.append(dict(id='showcase', name='Showcase', about='The new sound in about a minute.', items=[dict(id='showcase', name='Showcase', parts=[part('sound', 'Sound', dict(v2=put('showcase', show, None, 256)), alone='New version only.', events=json.load(open(show[:-4] + '.json')) if os.path.exists(show[:-4] + '.json') else [])])]))
data = dict(intro='The same fight from the same game engine, once with the old sound and once with the new one. Both play at the new half speed and at the same loudness, so that only the sound itself differs.', sections=S,
    questions=[dict(href='/fights/neon-heights/full/v2', text='Is this the sound of real machines, and is it fun for a whole fight?'), dict(href='/hits/hit-block-guard/sound/v2', text='Can you tell a hit, a block and a perfect guard apart?'), dict(href='/robots/halo/moving/v2', text='Does HALO sound like a jet, or like a voice?'), dict(href='/robots/volt/failing/v2', text='Does a badly damaged robot sound broken?'), dict(href='/hits/throw/sound/v2', text='Is a slam heavy enough?'), dict(href='/music/neon-heights/fight/v2', text='Does this music sound like a city at night?'), dict(href='/music/ironworks/fight/v2', text='Is the Ironworks music good enough?'), dict(href='/arenas/earthrise/place/v2', text='Is this a moon station?')],
    notes=['Use headphones once, then laptop speakers, then a phone.', 'The old game was never played at half speed. Its sounds are unchanged; only the moments are further apart.', 'The orange marks under the curve are hits and other events of the fight. A click on an event plays from there.', 'These are MP3 files made from the game sound. The game itself uses Opus.', 'Robot voices, the arenas Overdrive and Blackout, and the practice room are not part of this page.'])
json.dump(data, open(L + '/data.json', 'w'), ensure_ascii=False, separators=(',', ':')); json.dump(cache, open(CACHE, 'w'))
for d, _, fs in os.walk(L + '/audio'):                                    # files that no view uses any more
    for f in fs:
        if os.path.relpath(f'{d}/{f}', L + '/audio') not in used: os.remove(f'{d}/{f}')
print(len(used), 'files,', round(sum(os.path.getsize(f'{L}/audio/{f}') for f in used) / 1e6, 1), 'MB')
