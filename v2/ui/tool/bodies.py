"""The bodies the menus show, from the finished robots in art/robots: app/assets/<robot>.glb, loaded when a menu needs them.
   GLTF_TOOLS=<node_modules with @gltf-transform/{core,extensions,functions} and meshoptimizer> python3 tool/bodies.py [robot ...]
What the engine does to the paint while it draws (src/app/own.h, shaders/mesh.wgsl) is baked in here: tone, darker machinery between
the plates, gold. The alpha of the colour map says where the second paint goes: 128 none, 255 full (app/stage.js, `own`)."""
import io, json, os, re, struct, subprocess, sys, tempfile
import numpy as np
from PIL import Image
HERE = os.path.dirname(os.path.abspath(__file__)); V2 = os.path.normpath(HERE + '/../..'); ROBOTS = V2 + '/art/robots'
CLIPS = ['idle', 'select', 'jab_hook_R', 'win_b', 'win_b_hold']
own_h = open(V2 + '/engine/src/app/own.h').read()
num = lambda s: [float(x.strip(' f').rstrip('f')) for x in s.split(',')]


def finish(name):
    a = re.search(name + r'\{\{([^}]*)\}, \{([^}]*)\}, \{([^}]*)\}', own_h); own, key, tone = (num(a[i]) for i in (1, 2, 3)); return own, np.array(key[:3]), np.array(tone)


lin = lambda x: np.where(x <= .04045, x / 12.92, ((x + .055) / 1.055) ** 2.4)
srgb = lambda x: np.where(x <= .0031308, x * 12.92, 1.055 * np.clip(x, 0, 1) ** (1 / 2.4) - .055)
luma = lambda c: c @ np.array([.2126, .7152, .0722])
def step(a, b, x): t = np.clip((x - a) / (b - a), 0, 1); return t * t * (3 - 2 * t)
def image(p, s, how=Image.BOX): return np.asarray(Image.open(p).convert('RGB').resize((s, s), how), np.float32) / 255
def png(a): f = io.BytesIO(); Image.fromarray(np.clip(a * 255 + .5, 0, 255).astype(np.uint8)).save(f, 'PNG', compress_level=1); return f.getvalue()


def maps(name, k, d):
    own, key, tone = finish(name); s = 1536 if k == 'a' else 1280; t = f'{d}/textures/{name}_{k}_'
    c = lin(image(t + 'bc.png', s, Image.LANCZOS)); paint = image(t + 'wm.png', s)[..., 2:]; m = image(t + 'orm.png', s)[..., 2]
    c = c * (paint * tone + (1 - paint) * (1 - .45 * own[1])); K = key * tone
    hue = c / np.maximum(c.max(-1, keepdims=True), 1e-3) - K / K.max(); same = (1 - step(.34, .60, np.linalg.norm(hue, axis=-1))) * paint[..., 0] * step(.004, .02, luma(c))
    if own[3]: g = np.maximum(c[..., 0], 1e-3); c = c * (1 + (np.array([1.45, 1.05, .5]) - 1) * (own[3] * step(.22, .45, (c[..., 0] - c[..., 2]) / g) * step(.3, .7, m))[..., None])
    o = image(t + 'orm.png', 1024); p = image(t + 'wm.png', 1024)[..., 2]; o[..., 2] *= 1 - .7 * own[1] * p; o[..., 1] += (np.maximum(o[..., 1], .42) - o[..., 1]) * own[1]
    glow = {}
    if name == 'brass': import bodies_brass; c, o, e = bodies_brass.wear(f'{d}/{name}.glb', k, c, o); glow = {f'{name}_{k}_em': png(srgb(e))}      # his own rows of mesh.wgsl
    return {f'{name}_{k}_bc': png(np.dstack([srgb(c), .5 + .5 * same])), f'{name}_{k}_orm': png(o), f'{name}_{k}_nm': png(image(t + 'nm.png', 1024)), **glow}


for name in sys.argv[1:] or ['brass', 'viper', 'halo', 'titan', 'echo', 'ronin', 'frost', 'anubis', 'onyx']:
    d = f'{ROBOTS}/{name}/export'; own, key, tone = finish(name)
    with tempfile.TemporaryDirectory() as tmp:
        for k in 'ab':
            for n, b in maps(name, k, d).items():
                open(f'{tmp}/{n}.png', 'wb').write(b); q = {'bc': 81 if name == 'viper' else 88, 'nm': 86, 'orm': 78, 'em': 80}[n.split('_')[-1]]      # Viper: 13 rows of scratched scales, or her file grows by a quarter MB
                subprocess.run(['cwebp', '-quiet', '-m', '6', '-q', str(q), '-alpha_q', '80', '-exact', '-sharp_yuv', f'{tmp}/{n}.png', '-o', f'{tmp}/{n}.webp'], check=True)
        for f in os.listdir(d + '/textures'):
            if f.endswith('em.png'): subprocess.run(['cwebp', '-quiet', '-m', '6', '-q', '86', '-sharp_yuv', f'{d}/textures/{f}', '-o', f'{tmp}/{f[:-4]}.webp'], check=True)
        out = f'{V2}/ui/app/assets/{name}.glb'; subprocess.run(['node', HERE + '/bodies.mjs', f'{d}/{name}.glb', f'{d}/{name}_clips.glb', tmp, out, json.dumps({'name': name, 'clips': CLIPS, 'key': [round(float(x), 4) for x in key * tone]})], check=True)
