"""Numeric report and sidecar, measured on the exported GLB (not on the solver).
   python3 tools/report.py export/fight_clips.glb export/"""
import gzip
import json
import os
import sys
sys.path[:0] = [os.path.dirname(os.path.abspath(__file__)), os.path.dirname(os.path.dirname(os.path.abspath(__file__)))]
import numpy as np
import clips
import measure as M
import pack
import pops
import solver as S

R = S.RIG
SIGN = [1, 1, -1]
ENG = lambda p: [round(float(p[0]), 4), round(float(p[2]), 4), round(-float(p[1]), 4)]


def poses(c, s, Q, H):
    G, X = S.fk(R, Q, H); X = X + s['root'][:, None]; o = dict(s); o.update(G=G, X=X, hips=H)
    o['info'] = dict(s['info']); o['foot'] = {}
    for q in 'LR':
        i = R.i['hand_' + q]; o['info']['knuckle' + q] = X[:, i] + G[:, i][:, :, 1] * S.FISTS[q] * c.info.get('hold', 1.0)
        i = R.i['foot_' + q]; D = G[:, i] @ S.T(R.R[i]); o['foot'][q] = [X[:, R.i['toe_' + q]], D]
    return o


def slip(o, q, eps=.003, cut=None):
    """Independent of the authoring data: for every pair of frames with foot vertices
    within eps of the floor in both, the smallest horizontal movement among them.
    Rolling or pivoting keeps one vertex still, sliding moves all of them."""
    m = M.mesh(); k = np.isin(m['group'], [f'foot_{q}', f'toe_{q}']); P, B, W = m['P'][k], m['B'][k], m['W'][k]
    A = o['G'] @ S.T(R.R); t = o['X'] - S.mv(A, R.h)
    V = np.stack([W[:, :1] * (np.einsum('nij,nj->ni', A[f][B[:, 0]], P) + t[f][B[:, 0]]) + W[:, 1:] * (np.einsum('nij,nj->ni', A[f][B[:, 1]], P) + t[f][B[:, 1]]) for f in range(len(A))])
    r = np.full(len(V) - 1, np.nan)
    for f in range(len(V) - 1):
        if cut and f == cut - 1:          # the engine turns the model around here
            continue
        z = (V[f][:, 2] < eps) & (V[f + 1][:, 2] < eps)
        if z.sum() >= 4:
            r[f] = np.linalg.norm(V[f + 1][z][:, :2] - V[f][z][:, :2], axis=1).min()
    return r


def main(glb, out):
    D = pack.clips(glb, R); rows, side = {}, {}; stem = os.path.basename(glb)[:-4]; NAMES = [n for n in clips.CLIPS if n in D]
    P = {n: poses(*clips.solved(n), D[n][0], D[n][1]) for n in NAMES}
    local = lambda n, f: P[n]['X'][f] - P[n]['root'][f]
    base = {k: clips.solved(k)[1]['X'][0] - clips.solved(k)[1]['root'][0] for k in ('idle', 'duck', 'jump_fall')}
    keyed = [R.i[b] for b in R.keyed]
    for n in NAMES:
        c, s = clips.solved(n); o = P[n]; Q, H, ex = D[n]
        r = M.one(c, o, o['G'], o['X']); r.pop('reach_miss_mm'); r.pop('hips_max_x')
        r['hips_x_range'] = [round(float(H[:, 0].min()), 3), round(float(H[:, 0].max()), 3)]
        r['solver_vs_glb_um'] = round(float(np.linalg.norm(o['X'] - s['X'], axis=-1)[:, keyed].max()) * 1e6, 2)
        sp = pops.spikes(o['G'], c.info.get('cut'), c.loop); r['largest_step_deg'] = dict(value=sp[3], frame=sp[4], bone=sp[5]); r['largest_isolated_step_deg'] = dict(value=sp[0], frame=sp[1], bone=sp[2])
        for k, f in (('start', 0), ('end', -1)):
            d = {b: float(np.linalg.norm((local(n, f) - v)[keyed], axis=1).max() * 1000) for b, v in base.items()}
            b = min(d, key=d.get); r[k + '_pose'] = dict(matches=b, max_joint_mm=round(d[b], 2)) if d[b] < 1 and not c.info.get('additive') else dict(matches=None, idle_max_joint_mm=round(d['idle'], 0)) if not c.info.get('additive') else 'additive'
        if c.loop:
            r['loop_gap_mm'] = round(float(np.linalg.norm(local(n, 0) - local(n, -1), axis=1).max() * 1000), 3)
        if not c.info.get('additive') and not c.info.get('air') and n[:7] != 'no_legs':
            sk = c.info.get('skid', []); sl = {}
            for q in 'LR':
                if q in M.missing(n):
                    continue
                v = slip(o, q, cut=c.info.get('cut'))
                for a, i, j in sk:
                    if a == q:
                        v[int(i):int(np.ceil(j))] = np.nan
                sl[q] = dict(contact_steps=int(np.isfinite(v).sum()), max_mm_per_frame=round(float(np.nanmax(v)) * 1000, 2) if np.isfinite(v).any() else 0, frame=int(np.nanargmax(v)) if np.isfinite(v).any() else None)
            r['foot_slip'] = sl
        if c.contacts:                                       # is the peak of the reach on the contact frame?
            a = c.contacts[0]; f = a['frame']; e = clips.effector(c, o, a['effector']) - o['root']; st, ac, du = ex['kb_startup'], ex['kb_active'], ex['kb_duration']
            r['timing'] = dict(contact_frame=f, engine_startup=st, on_time=f == st, frames=du, engine_duration=c.n == du, speed_into_contact_m_s=round(float(np.linalg.norm(e[f] - e[f - 1])) * 60, 1),
                               reach_x_before_at_after=[round(float(e[k][0]), 3) for k in (f - 2, f - 1, f, min(f + 2, c.n))], reach_x_last_active=round(float(e[st + ac - 1][0]), 3))
        rows[n] = r
        root = dict(note='reference only: the engine owns the root', x=[round(float(v), 4) for v in s['root'][:, 0]], y=[round(float(v), 4) for v in s['root'][:, 2]]) if np.abs(s['root']).max() > 0 else None
        side[n] = dict(frames=c.n, loop=bool(c.loop), **({'startup': ex['kb_startup'], 'active': ex['kb_active'], 'duration': ex['kb_duration']} if ex else {}),
                       additive=c.info.get('base') if c.info.get('additive') else None, hold_last=n in ('ko', 'ko_floor', 'win_a', 'win_b'), then=clips.THEN.get(n), start_pose=r['start_pose'], end_pose=r['end_pose'],
                       authored_distance=c.info.get('dist'), contacts=[dict(frame=a['frame'], hold_to=a['end'], effector=a['effector'], point=ENG(a['point'])) for a in c.contacts],
                       planted={q: M.planted(c, q) for q in 'LR'} if not c.info.get('additive') and not c.info.get('air') and n[:7] != 'no_legs' else None, skid=[dict(foot=a, frames=[i, j]) for a, i, j in c.info.get('skid', [])],
                       events=[dict(frame=round(float(f), 1), name=e, strength=v) for f, e, v in sorted(c.events)], face_flip=c.info.get('cut'), root=root, note=c.info.get('note', ''))
    # the grip of the matched pairs: gloves against the points they were authored to hold, on the re-read pose
    grips = {}
    for n in ('throw_lift', 'throw_lift_shoulder', 'throw_lift_vault'):
        if n in P:
            c, _ = clips.solved(n); g, pts = clips.gripgap(n, P[n]); grips[n] = g
            side[n]['victim'] = c.info['other']; side[n]['release'] = next(f for f, e, v in c.events if e == 'release')
            side[n]['grip_note'] = 'glove targets per frame, stage metres from the thrower, engine axes; glove = the thrower\'s own hand at that frame'
            if n == 'throw_lift':                             # the same holds as points of the victim's rest pose, by joint
                z, hz = R.h[R.i['spine_03']][2], R.hipz
                side[n]['grip_on_victim'] = {'note': 'names are the thrower\'s hands before the flip at 12; afterwards L and R are exchanged',
                    'L': [dict(frames=[0, 1], joint='spine_03', point=ENG((.115, .185, z + .18))), dict(frames=[5, 16], joint='hips', point=ENG((.10, .01, hz - .03)))],
                    'R': [dict(frames=[0, 1], joint='spine_03', point=ENG((.115, -.185, z + .18))), dict(frames=[6, 16], joint='spine_03', point=ENG((.135, -.03, z + .06)))]}
            side[n]['grip'] = {q: [[f, *ENG(p)] for f, p in v] for q, v in pts.items()}
    raw = os.path.getsize(glb); gz = len(gzip.compress(open(glb, 'rb').read(), 9))
    real = {k: v for k, v in rows.items() if v['frames'] and 'penetration_mm' in v}
    ct = [(n, a) for n, r in rows.items() for a in r.get('contact', [])]
    tot = dict(clips=len(rows), frames=sum(r['frames'] + 1 for r in rows.values()), glb_bytes=raw, glb_gzip9_bytes=gz, keyed_bones=len(R.keyed) - 1,
               worst_penetration_mm=max((r['penetration_mm'], n) for n, r in real.items()), worst_planted_foot_slide_mm=max((v, n) for n, r in real.items() for v in r.get('slide_mm', {}).values()), body=S.BODY,
               worst_foot_slip_mm_per_frame=max((v['max_mm_per_frame'], n, q, v['frame']) for n, r in real.items() for q, v in r.get('foot_slip', {}).items()) if any(r.get('foot_slip') for r in real.values()) else None,
               worst_contact_error_mm=max(((a['error_mm'], n) for n, a in ct), default=None), attacks_on_startup_frame=f"{sum(r['timing']['on_time'] for r in rows.values() if 'timing' in r)} of {sum('timing' in r for r in rows.values())}",
               attack_lengths_equal_engine=f"{sum(r['timing']['engine_duration'] for r in rows.values() if 'timing' in r)} of {sum('timing' in r for r in rows.values())}",
               worst_loop_gap_mm=max(((r['loop_gap_mm'], n) for n, r in rows.items() if 'loop_gap_mm' in r), default=None), sweep_height_f8_17_m=rows.get('sweep', {}).get('height_f8_17'),
               hips_x_over_contract_0_35={n: r['hips_x_range'][1] for n, r in rows.items() if r['hips_x_range'][1] > .35}, throw_grip_note='frames 1 to 4, while the lead glove changes its hold, are not counted', throw_grip_worst_gap_mm={k: max((x for x in v), default=None) for k, v in grips.items()})
    json.dump(dict(totals=tot, clips=rows), open(f'{out}/{stem}_report.json', 'w'), indent=1)
    json.dump(dict(version=1, fps=60, axes='engine: x forward, y up, z to the camera', clips=side), open(f'{out}/{stem}.json', 'w'), separators=(',', ':'))
    with open(f'{out}/{stem}_report.txt', 'w') as f:
        f.write('Measured on ' + os.path.basename(glb) + ', the skinned '+('model of VOLT' if S.BODY == 'volt' else 'stand-in for ' + S.BODY + ' (the VOLT model stretched to its proportions)') + ', engine root path applied. Lengths mm. One frame is one engine tick; the m/s column is at 60 ticks a second, the game plays 30, so halve it.\n')
        f.write('pen: deepest vertex below the floor (actuator rods and spring parts such as antennas excluded). slide: drift of the ball joint while the clip promises a planted foot.\n')
        f.write('slip: independent check, smallest horizontal movement of any sole vertex that touches the floor in two successive frames (skids excluded).\n\n')
        for k, v in tot.items():
            f.write(f'{k}: {v}\n')
        f.write('\n%-21s %6s %6s %6s %6s %9s %8s %6s %9s %7s %8s %8s\n' % ('clip', 'frames', 'pen', 'slideL', 'slideR', 'slip/fr', 'contact', 'err', 'effector', 'm/s', 'start', 'end'))
        for n, r in rows.items():
            sl = r.get('slide_mm', {}); a = (r.get('contact') or [{}])[0]; t = r.get('timing', {}); sp = r.get('foot_slip', {})
            nm = lambda p: p if isinstance(p, str) else (p['matches'] or 'own')
            f.write('%-21s %6d %6s %6s %6s %9s %8s %6s %9s %7s %8s %8s\n' % (n, r['frames'], r.get('penetration_mm', '-'), sl.get('L', '-'), sl.get('R', '-'), max((v['max_mm_per_frame'] for v in sp.values()), default='-'),
                    f"{a['frame']}/{t['engine_startup']}" if a else '-', a.get('error_mm', '-'), a.get('effector', '-'), t.get('speed_into_contact_m_s', '-'), nm(r['start_pose']), nm(r['end_pose'])))
    print(open(f'{out}/{stem}_report.txt').read())


if __name__ == '__main__':
    main(*sys.argv[1:3])
