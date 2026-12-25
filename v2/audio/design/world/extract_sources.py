#!/usr/bin/env python3
"""Cuts the passages we use out of the downloaded originals into sources/*.flac and writes sources.json
(page, author, licence, original hash). Refuses items whose own metadata is not CC0 or public domain.
usage: extract_sources.py DOWNLOAD_DIR ..."""
import datetime, hashlib, json, os, subprocess, sys
HERE = os.path.dirname(os.path.abspath(__file__)); raws = sys.argv[1:]
# name: (item, start s, end s)
CUTS = {
    'forge_hammers': ('aporee_68068_78821', 1.5, 43.0),
    'roof_vent':     ('aporee_52653_60164', 6.0, 66.0),
    'jungle_day':    ('aporee_55408_63311', 0.5, 79.0),
    'jungle_fiji':   ('aporee_53938_61659', 28.0, 150.0),
    'leaves_oak':    ('aporee_26999_31125', 2.0, 60.0),
    'shrine_meiji':  ('aporee_32960_37864', 3.0, 62.0),
    'crickets_aso':  ('aporee_52725_60237', 1.0, 54.0),
    'station_contact_mic': ('aporee_66188_76528', 1.0, 55.0),
    'bridge_engine': ('aporee_62026_71375', 0.5, 95.0),      # engine room of a lifting bridge, Antwerp
    'bridge_door':   ('aporee_62028_71377', 0.0, 45.0),      # another one: door, motor, valves
    'gong_smiths':   ('aporee_53801_61505', 33.0, 59.5),     # gong forge near Solo
    'boat_hull':     ('aporee_49881_56890', 0.0, 95.0),      # steel boat, two contact microphones
    'steel_geophone': ('aporee_63922_73698', 26.0, 79.0),    # ventilation shaft of an underground plant room, geophone on its steel
    'jungle_fiji_b': ('aporee_53938_61659', 213.0, 311.0),   # the same morning, three minutes later
    'sub_shelter':   ('aporee_58998_67705', 17.5, 63.0),     # abandoned submarine tunnel: two sharp cracks, then blows on big hollow steel
    'sub_base_rain': ('aporee_52327_59730', 4.0, 34.0),      # rain running through a ruined submarine base
    'bunker_birds':  ('aporee_50175_57249', 0.0, 42.0),      # birds living in a concrete ruin
    'stream_ito':    ('aporee_69243_80489', 25.0, 58.0),     # small river and cicadas, Ito
    'transformer':   ('aporee_33859_38950', 0.0, 40.0),
    'steelworks':    ('aporee_52741_60256', 0.6, 178.0),     # Meiji steel works, Kitakyushu: presses at work, through an open window
    'rail_yard_a':   ('aporee_66065_76378', 0.0, 72.0),      # magnet crane of a rail mill lifts and drops rails, Brandenburg
    'rail_yard_b':   ('aporee_66065_76378', 104.0, 198.0),
    'rail_yard_c':   ('aporee_66065_76378', 404.0, 450.0),
    'rail_yard_d':   ('aporee_66065_76378', 504.0, 516.0),
    'shipyard_far':  ('aporee_67885_78577', 28.0, 217.0),    # Gdansk shipyard, hammers from a distance
    'shipyard_doors': ('aporee_67880_78572', 98.0, 116.0),
    'estate_echo':   ('aporee_10272_27480', 118.0, 124.5),   # last bangs of a firework between a dozen tower blocks, Poznan
    'field_bang':    ('aporee_64960_75032', 10.0, 17.0),     # gas gun of a farm, between hedges and trees, Suffolk
    'castle_claps':  ('aporee_13191_15423', 13.0, 95.0),     # claps in an empty square stone room, Ujazdow castle
    'cave_stones':   ('aporee_38484_43990', 112.0, 163.6),   # stones thrown in a cave with pools, Faris caves
    'lava_drips':    ('aporee_72102_84204', 0.0, 42.0),      # drips in a lava tube at Mount Fuji
    'miidera':       ('aporee_31518_36212', 19.0, 168.5),    # the evening bell of Mii-dera, seven strokes
    'phuquoc_bell':  ('aporee_66215_76558', 20.0, 74.0),     # bell of the Sung Duc temple
    'tachiki_gongs': ('aporee_43031_49054', 84.0, 108.5),    # wood block and gong of the Tachiki Kannon temple
    'shitennoji':    ('aporee_17360_20205', 4.0, 54.0),      # visitors throw coins and ring the bell of a shrine
    'ema_plaques':   ('aporee_66487_76878', 70.0, 109.0),    # wooden prayer plaques in the wind
    'banners':       ('aporee_52726_60238', 38.0, 100.0),    # banners on bamboo canes
}
OK = ('creativecommons.org/publicdomain/mark/1.0', 'creativecommons.org/publicdomain/zero/1.0')
man = {}; out = {}
for raw in raws:
    for m in json.load(open(os.path.join(raw, 'manifest.json'))): m['meta'] = os.path.join(raw, m['item'], 'metadata.json'); m['file'] = os.path.join(raw, m['item'], os.path.basename(m['file'])); man[m['item']] = m
os.makedirs(os.path.join(HERE, 'sources'), exist_ok=True)
for name, (item, a, b) in CUTS.items():
    m = man.get(item)
    if not m or not os.path.exists(m['file']): print('missing', name); continue
    meta = json.load(open(m['meta']))['metadata']
    if not any(o in meta.get('licenseurl', '') for o in OK): sys.exit(f'{item}: licence is {meta.get("licenseurl")}')
    f = os.path.join(HERE, 'sources', name + '.flac')
    subprocess.run(['ffmpeg', '-v', 'error', '-y', '-ss', str(a), '-t', str(b - a), '-i', m['file'], '-map', '0:a:0', '-map_metadata', '-1', '-ac', '2', '-ar', '48000', '-sample_fmt', 's16', f], check=True)
    sha = lambda p: hashlib.sha256(open(p, 'rb').read()).hexdigest()
    out[name] = dict(title=m['title'], author=m['author'], url=m['page'], download=m['url'], license=m['licenseurl'], evidence='field "licenseurl" of https://archive.org/metadata/' + item,
                     retrieved=datetime.date.fromtimestamp(os.path.getmtime(m['file'])).isoformat(), original_sha1_by_archive=m['original_sha1'], fetched_bytes_sha256=sha(m['file']), fetched_part=m['excerpt_bytes'] or 'whole file', excerpt_s=[a, b], sha256=sha(f))
json.dump(out, open(os.path.join(HERE, 'sources.json'), 'w'), indent=1, ensure_ascii=False); print(len(out), 'sources')
