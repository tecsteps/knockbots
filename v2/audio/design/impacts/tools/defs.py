#!/usr/bin/env python3
"""Writes the sound definitions of ../content (sounds/impacts.json, events.json, robots, arenas, clips.json).
Levels: the packer brings every clip to the same loudest 50 ms, so all gains here compare directly. TRIM moves the whole track.
Order in a hit: the struck machine's armour leads, contact edge and weight stay 4 to 9 dB below it, loose parts come later and one by one."""
import json, os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from recipes import C
import armour as A, floors as F, signatures        # noqa: F401
ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), '../content'); TRIM = 1.0
t = lambda name: [f'{name}_{i + 1:02d}' for i in range(C[name][0])]
part = lambda name, i, k=3: t(name)[i::k]            # layers that sound together draw from separate takes: the runtime avoids repeats within a layer only
E = lambda *p, to='energy': {'param': to, 'curve': [list(x) for x in p]}
duck = lambda music, machines, ambience, hold, rel: [{'bus': b, 'db': d, 'attack': .005, 'hold': hold, 'release': r} for b, d, r in (('music', music, rel), ('machines', machines, rel * .6), ('ambience', ambience, rel)) if d]
def L(name, gain=0, **o): return {'clips': t(name) if isinstance(name, str) else name, 'gain': gain, 'gainRange': [-1, 1], 'pitchRange': [-.7, .7], **o}
def S_(bus_priority, voices, layers, **o): return {'bus': 'impacts', 'priority': bus_priority, 'max': voices, **o, 'layers': layers}
STRIKER = [[180, 2.5], [420, 0], [900, -3.5]]; OWN = E(*STRIKER, to='mass'); STRUCK = [[180, 2.5], [420, 0], [900, -3.5]]
S = {}

# ------------------------------------------------------------------------------------------------- blows
FIST = ['arm', 'torso']; HIT = dict(align='hit')
# The struck material must be there from the first millisecond: the less it has in common with a steel plate, the further back goes the steel fist.
FRONT = ((['volt', 'titan', 'brass', 'onyx'], 0), (['frost', 'anubis', 'ronin'], -3), (['viper', 'halo', 'echo'], -6))
S['impact.contact'] = S_(92, 3, [L(clip, g + x, **HIT, by={'gain': E(*c), 'pitch': E(*STRIKER, to='mass')}, when={**w, 'other': who}) for who, x in FRONT for clip, g, c, w in (
    ('impacts/contact/light', -9, ((.15, -5), (.35, 0), (.45, 1.5)), {'limb': FIST, 'energy': [None, .4499]}), ('impacts/contact/hard', -10, ((.45, 0), (.8, 3), (1.15, 5)), {'limb': FIST, 'energy': [.45, None]}), ('impacts/contact/sole', -3, ((.3, -2), (.6, 0), (1.1, 2)), {'limb': ['leg']}))],
    duck=duck(-2.5, -3, 0, .05, .22), note='edge of the blow: fist or head, for kicks heel and ball of the foot')
S['impact.weight'] = S_(86, 3, [L('impacts/weight', -8, **HIT, wet=.15, by={'gain': E((180, -9), (300, -4), (420, 0), (540, 1.5), (900, 4), to='target'), 'pitch': E((180, 6), (420, 0), (900, -5), to='target')}, when={'energy': [.45, .7999]}),
    L('impacts/weight', -5, **HIT, wet=.15, by={'gain': E((180, -9), (300, -4), (420, 0), (540, 1.5), (900, 4), to='target'), 'pitch': E((180, 6), (420, 0), (900, -5), to='target')}, when={'energy': [.8, None]})], duck=duck(-5, -5, -3, .1, .32), note='floor and air under the struck machine: follows its mass')
S['impact.head'] = S_(80, 2, [L('impacts/shell', -6, **HIT, by={'gain': E((.2, -5), (.6, 0), (1.1, 3)), 'pitch': E((180, 2), (420, 0), (900, -4), to='target')}, when={'zone': ['head']})], note='hollow sensor housing, only for hits to the head')
for name, clip, g, note in (('headbutt', 'skull', -2, 'two closed housings meet'), ('backfist', 'backhand', -3, 'slap, then the knuckle row'), ('upper', 'rising', -5, 'the fist rides up the plate'), ('sweep', 'slide', -5, 'shin and sole slide through'), ('dive', 'stamp', -2, 'both soles, one after the other')):
    S[f'move.{name}'] = S_(84, 2, [L(f'impacts/{clip}', g, **HIT, by={'pitch': OWN, 'gain': E((.4, -3), (.8, 0), (1.1, 1.5))})], note=note)
S['impact.open'] = S_(50, 2, [L('impacts/buckle', -9, pitch=-2, delay=.012), L(part('impacts/fragments', 0), -13, delay=.1, delayRange=[0, .12]), L(part('impacts/fragments', 1), -17, delay=.3, delayRange=[0, .25], chance=.6)], cooldown=.1, note='counter, punish, anti-air: caught unprotected, plate bends and something flies')

# ------------------------------------------------------------------------------------------------- guard
S['guard.hit'] = S_(90, 3, [L('impacts/guard', -1.5, **HIT, by={'gain': E((.12, -4), (.35, 0), (.8, 4)), 'pitch': E(*STRIKER, to='mass')}), L('impacts/weight', -12, pitch=3, wet=.15, **HIT, by={'gain': E((.3, -4), (.8, 3))}, when={'energy': [.3, None]})], duck=duck(-2, -3, 0, .05, .2))
S['guard.parry'] = S_(94, 2, [L('impacts/parry', 2, wet=.9, **HIT), L('impacts/weight', -12, wet=0, highpass=80, **HIT)], duck=duck(-7, -8, -5, .22, .5), note='long ring, nothing broken: must never be confused with a block')
S['guard.clash'] = S_(92, 2, [L('impacts/clash', 2, **HIT), L('impacts/weight', -5, wet=.15, **HIT), L('impacts/fragments', -16, delay=.14, delayRange=[0, .15])], duck=duck(-6, -6, -4, .15, .4))
S['guard.break'] = S_(93, 1, [L('impacts/guardbreak', 1), L(part('impacts/fragments', 0), -14, delay=.2, delayRange=[0, .15]), L(part('impacts/fragments', 1), -18, delay=.45, delayRange=[0, .3])], duck=duck(-8, -7, -5, .25, .5))

# ------------------------------------------------------------------------------------------------- throw
LOAD = E((180, 2.5), (420, 0), (900, -4), to='load')
S['throw.grab'] = S_(88, 2, [L('impacts/grab', -2, by={'pitch': OWN})], duck=duck(-3, -4, 0, .1, .3))
S['throw.carry'] = S_(60, 2, [L('impacts/carry', -7, pitchRange=[-1.5, 1.5], by={'pitch': LOAD})], until='contact', fadeOut=.08)

# ------------------------------------------------------------------------------------------------- failure
S['break.small'] = S_(84, 2, [L('impacts/shear/small', -3, by={'pitch': OWN}), L(part('impacts/fragments', 0), -12, delay=.12, delayRange=[0, .3], gainRange=[-3, 1], chance=.8), L(part('impacts/fragments', 1), -16, delay=.4, delayRange=[0, .5], chance=.6), L('impacts/bolts', -13, delay=.1, delayRange=[0, .3], gainRange=[-3, 1], pitchRange=[-3, 0], chance=.75)], duck=duck(-5, -4, -3, .15, .4))
# What falls after a joint has torn comes in another order and number every time: nothing is certain but the tear and the weight.
def broken(g): return [L('impacts/shear/big', g, by={'pitch': OWN}), L('impacts/weight', g - 4, wet=.15, **HIT, by={'pitch': OWN}), L(part('impacts/fragments', 0), g - 9, delay=.2, delayRange=[0, .45], gainRange=[-4, 1], chance=.85), L(part('impacts/fragments', 1), g - 12, delay=.4, delayRange=[0, .7], gainRange=[-4, 1], chance=.65),
    L(part('impacts/fragments', 2), g - 15, delay=.7, delayRange=[0, .9], gainRange=[-4, 1], chance=.5), L('impacts/bolts', g - 14, delay=.15, delayRange=[0, .6], gainRange=[-4, 1], pitchRange=[-4, 0], chance=.6)]
S['break.arm'] = S_(96, 2, broken(-4), duck=duck(-9, -7, -5, .4, .6), note='arm torn off')
S['break.big'] = S_(96, 2, broken(-1.5), duck=duck(-10, -8, -6, .5, .7), note='leg or head torn off')
S['break.wiring'] = S_(58, 2, [L(part('impacts/arcs', 0), -8, delay=.12, delayRange=[0, .1], pitchRange=[-1.5, 1.5]), L(part('impacts/arcs', 1), -10, delay=1.05, delayRange=[0, .5], pitchRange=[-3, 0], length=.5, fadeIn=.003, fadeOut=.2, lowpass=8000), L(part('impacts/arcs', 2), -13, delay=2.1, delayRange=[0, .8], pitchRange=[-4, 0], length=.4, fadeIn=.003, fadeOut=.2, lowpass=6500, chance=.7)], note='hanging cables arc in shorter and weaker bursts')
S['break.hose'] = S_(55, 2, [L('impacts/fluid', -9, delay=.06, delayRange=[0, .05], gainRange=[-2, 1], pitchRange=[-2, 1])])
S['ko.hit'] = S_(98, 1, [L('impacts/ko', 6, **HIT), L('impacts/weight', 0, wet=.15, pitch=-4, **HIT), L('impacts/arcs', -14, delay=.35, delayRange=[0, .2]), L(part('impacts/fragments', 0), -9, delay=.4, delayRange=[0, .15]), L(part('impacts/fragments', 1), -12, delay=.75, delayRange=[0, .3])], duck=duck(-14, -12, -8, 1.0, 1.2))
S['ko.settle'] = S_(50, 1, [L('impacts/settle', -11, delay=.35), L('impacts/arcs', -19, delay=1.4, delayRange=[0, .5])])

HITS = ['@other.armour', 'impact.contact', 'impact.weight', 'impact.head', '@other.loose']; BLOCKED = ['guard.hit', '@other.armour_block']
EV = {'hit': HITS, **{f'hit.{m}': HITS + [f'move.{m}'] for m in ('headbutt', 'backfist', 'upper', 'sweep', 'dive')}, 'hit.throw': ['throw.grab'], 'hit.signature': ['@self.signature_hit', '@other.armour', '@other.loose'],
      **{f'hit.signature.{r}': ['@self.signature_hit', '@other.armour_block', '@other.loose'] for r in ('halo', 'echo', 'viper')},      # machines of 200 kg: the struck plate answers lightly
      'block': BLOCKED, 'block.signature': BLOCKED + ['@self.signature_block'], 'parry': ['guard.parry'], 'clash': ['guard.clash'],
      'feedback.guardbreak': ['guard.break'], 'feedback.counter': ['impact.open'], 'feedback.punish': ['impact.open'], 'feedback.antiair': ['impact.open'],
      'throw.lift': ['throw.carry'], 'slam.throw': ['@arena.slam', '@self.body', '@self.loose'], 'slam.trip': ['@arena.fall', '@self.body', '@self.loose'], 'land.hurt': ['@self.loose'],
      'break': ['break.big', 'break.wiring', 'break.hose'], 'break.arm_L': ['break.arm', 'break.wiring', 'break.hose'], 'break.arm_R': ['break.arm', 'break.wiring', 'break.hose'], 'break.head': ['break.big', 'break.wiring'], 'break.pauldron_L': ['break.small'], 'break.pauldron_R': ['break.small'], 'break.shin': ['break.small', 'break.hose'],
      'debris': ['@arena.part_land'], 'ko': ['ko.hit'], 'ko.fall': ['@arena.slam', '@self.body', '@self.loose', 'ko.settle'],
      'attack.signature': ['@self.signature_charge'], 'swing.signature': ['@self.signature_release', '@self.signature_wave']}
if "'wall'" in open(os.path.join(ROOT, '../../../runtime/content.js')).read(): EV['wall'] = ['@arena.wall', '@self.body', '@self.loose']      # the packer refuses events the runtime does not know; until ../runtime/director.patch is in, wall.js adds this one

# ------------------------------------------------------------------------------------------------- robots
BODY = dict(volt='steel', ronin='lamella', halo='ceramic', titan='plate', viper='alloy', echo='polymer', frost='enamel', anubis='bronze', brass='boiler', onyx='forged')
FOOT = dict(volt='rubber', ronin='steel', halo='steel', titan='steel', viper='rubber', echo='rubber', frost='steel', anubis='steel', brass='steel', onyx='steel')
bots = {'default': {'slots': {k: None for k in ('armour', 'armour_block', 'body', 'loose', 'signature_charge', 'signature_release', 'signature_wave', 'signature_hit', 'signature_block')}}}
# charge, release, hit. Steam, jet and scrape noise need less level than steel at equal RMS; the hit follows mass.
SIG = {'volt': (-5, -1, 3), 'ronin': (-7, -3, 3), 'halo': (-3, -3, 1), 'titan': (-3, 3.5, 4.5), 'viper': (-4, -2, .5), 'echo': (-5, -2, 1), 'frost': (-6, -3, 3), 'anubis': (-6, -1, 3), 'brass': (-5, -1, 4), 'onyx': (-5, -3, 3)}
LEVEL = {}                                           # dB, evens out how loud the ten armours are in a finished kick; measured with levels in check
HARD = ['concrete', 'stone', 'steel']
for r in A.P:
    p = f'robots/{r}'; g = LEVEL.get(r, 0); frame = lambda k: {'frame': t('impacts/frame'), '*': t(f'{p}/{k}')}
    S[f'armour.{r}'] = S_(88, 3, [L(frame('light'), -3 + g - (2 if r == 'echo' else 0), wet=.6, choose='material', **HIT, by={'gain': E((.15, -5), (.325, 0), (.45, 1.5))}, when={'energy': [None, .4499]}), L(frame('heavy'), g + (1.5 if r == 'echo' else 0), wet=.5, gainRange=[-.5, .5], choose='material', **HIT, by={'gain': E((.45, -1.5), (.76, 1), (.975, 3), (1.2, 4))}, when={'energy': [.45, None]})])
    S[f'armour.{r}.block'] = S_(75, 2, [L(f'{p}/light', -11 + g, pitch=1, **HIT, by={'gain': E((.12, -6), (.8, 2))})])
    S[f'body.{r}'] = S_(84, 2, [L(f'{p}/heavy', -9 + g, **HIT, when={'floor': HARD}), L(f'{p}/heavy', -12 + g, lowpass=1800, **HIT, when={'floor': ['grass']})], note='armour against the floor; the surface itself stays in front')
    c0, q = {'onyx': (.45, -3), 'ronin': (.4, -4), 'anubis': (.6, -3), 'echo': (.8, -2), 'halo': (1, -2), 'viper': (.8, -2)}.get(r, (1, 0))      # a forged block has nothing to lose, a shell a lot
    S[f'loose.{r}'] = S_(40, 2, [L(f'{p}/loose', -18, gainRange=[-3, 1], pitchRange=[-1.5, 1.5], delay=.07, delayRange=[0, .13], lowpass=6000, chance=.3 * c0, when={'energy': [.2, .4499]}),
        L(part(f'{p}/loose', 0), -10 + q, gainRange=[-3, 1], pitchRange=[-1.5, 1.5], delay=.09, delayRange=[0, .16], chance=.85 * c0, by={'gain': E((.45, -3), (1.1, 1))}, when={'energy': [.45, None], 'floor': HARD}),
        L(part(f'{p}/loose', 1), -13 + q, gainRange=[-4, 1], pitchRange=[-2, 1], delay=.24, delayRange=[0, .24], chance=.6 * c0, by={'gain': E((.45, -3), (1.1, 1))}, when={'energy': [.6, None], 'floor': HARD}),
        L(part(f'{p}/loose', 2), -16 + q, gainRange=[-4, 1], pitchRange=[-2.5, .5], delay=.5, delayRange=[0, .45], chance=.5 * c0, when={'energy': [.8, None], 'floor': HARD})], note='small parts of this machine, one by one, never at the same moments twice; moss swallows what falls')
    c, rel, h = SIG[r]; half = dict(pitchRange=[-.5, .5])
    S[f'signature.{r}.charge'] = S_(70, 1, [L(f'{p}/charge', c, **half)], at='self', follow=True, until='contact', fadeOut=.06)
    S[f'signature.{r}.release'] = S_(85, 1, [L(f'{p}/release', rel, **half)], at='self', follow=True, duck=duck(-4, -4, -2, .15, .35))
    S[f'signature.{r}.hit'] = S_(95, 1, [L(f'{p}/hit', h, **HIT, **half), L('impacts/weight', -5, wet=.15, **HIT, by={'pitch': OWN, 'gain': E((180, -9), (220, -8), (310, -4), (420, 0), (900, 3), to='mass')})], duck=duck(-9, -8, -6, .3, .55))
    S[f'signature.{r}.block'] = S_(85, 1, [L(f'{p}/hit', -4, highpass=140, length=.6, fadeOut=.3, **HIT, **half)])
    slots = {'armour': f'armour.{r}', 'armour_block': f'armour.{r}.block', 'body': f'body.{r}', 'loose': f'loose.{r}', **{f'signature_{k}': f'signature.{r}.{k}' for k in ('charge', 'release', 'hit', 'block')}}
    if f'{p}/wave' in C: S[f'signature.{r}.wave'] = S_(72, 1, [L(f'{p}/wave', {'titan': -3, 'ronin': -6, 'frost': -3}[r], **half)], at='wave', follow=True, until='contact', fadeOut=.12); slots['signature_wave'] = f'signature.{r}.wave'
    b = BODY[r]; bots[r] = {'mass': A.KG[r], 'materials': {'head': b, 'body': b, 'legs': b, 'fist': 'steel', 'foot': FOOT[r], 'bare': 'frame'}, 'slots': slots}

# ------------------------------------------------------------------------------------------------- arenas
arenas = {}; DOWN = E((180, 1.5), (420, 0), (900, -2.5), to='mass'); HEFT = E((180, -4), (420, 0), (900, 2.5), to='mass')
for a in F.BODY:
    f = f'floors/{a}'; wet = {'ironworks': .6}.get(a, 1)
    S[f'floor.{a}.slam'] = S_(95, 2, [L(f + '/slam', 3, wet=wet, **HIT, by={'pitch': DOWN, 'gain': HEFT})], duck=duck(-9, -8, -5, .25, .5))
    S[f'floor.{a}.fall'] = S_(85, 2, [L(f + '/fall', 0, wet=wet, **HIT, by={'gain': E((.3, -5), (.75, 0)), 'pitch': DOWN})], duck=duck(-5, -5, -3, .15, .35))
    S[f'floor.{a}.part'] = S_(65, 3, [L(f + '/part', -1, wet=wet, **HIT, by={'gain': E((.05, -14), (.3, -5), (.8, 0)), 'pitch': E((6, 4), (30, 1.5), (60, 0), (145, -3), to='mass')})])
    S[f'floor.{a}.wall'] = S_(80, 1, [L(f + '/wall', 0, wet=wet, **HIT, by={'gain': E((.2, -8), (.8, 0)), 'pitch': DOWN})], cooldown=.3, duck=duck(-4, -4, -2, .1, .3), note='event "wall", see ../runtime')
    arenas[a] = {'slots': {'slam': f'floor.{a}.slam', 'fall': f'floor.{a}.fall', 'part_land': f'floor.{a}.part', 'wall': f'floor.{a}.wall'}}
arenas['default'] = {'floor': 'concrete', 'reverb': {'level': -13, 'rt60': 1.1, 'damping': .45, 'predelay': 12}, 'slots': {'slam': None, 'fall': None, 'part_land': None, 'wall': None}}
for s in S.values():
    for l in s['layers']: l['gain'] += TRIM

CLIPS = {'impacts/*': {'kbps': 56}, 'robots/*': {'kbps': 56}, 'floors/*': {'kbps': 56}, 'impacts/weight*': {'kbps': 32}, 'impacts/contact/*': {'kbps': 64}, 'robots/*/loose*': {'kbps': 48}, 'impacts/arcs*': {'kbps': 72}, 'impacts/settle*': {'kbps': 48}}


def dump(name, o):
    f = os.path.join(ROOT, name); os.makedirs(os.path.dirname(f), exist_ok=True); clean = lambda v: {k: clean(x) for k, x in v.items()} if isinstance(v, dict) else [clean(x) for x in v] if isinstance(v, list) else round(v, 4) if isinstance(v, float) else v
    lines = ',\n'.join(f'  {json.dumps(k)}: {json.dumps(clean(v))}' for k, v in o.items()); open(f, 'w').write('{\n' + lines + '\n}\n')


if __name__ == '__main__':
    dump('sounds/impacts.json', S); dump('events.json', EV); dump('clips.json', CLIPS)
    for k, v in bots.items(): dump(f'robots/{k}.json', v)
    for k, v in arenas.items(): dump(f'arenas/{k}.json', v)
    print(len(S), 'sounds', len(EV), 'events')
