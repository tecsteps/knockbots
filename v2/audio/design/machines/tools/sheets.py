#!/usr/bin/env python3
"""Writes the raw references next to the renders and one sheet per robot: v2 | v1 | real recording.

  python sheets.py [../review]      (after render.mjs)
"""
import os, sys
import numpy as np, soundfile as sf
import matplotlib; matplotlib.use('Agg')
import matplotlib.pyplot as plt
here = os.path.dirname(os.path.abspath(__file__)); root = os.path.abspath(sys.argv[1] if len(sys.argv) > 1 else os.path.join(here, '../review')); LIB = os.path.join(here, '../../../library')
S = ['idle', 'joints', 'steps', 'jump', 'strikes', 'faults', 'power']
# The nearest real machine doing the same thing. A robot that walks has none, so steps show the heaviest real footfall or blow we have.
REF = dict(
    volt=dict(idle='hum/transformer_house_01', joints='motor/gantry_move_04', steps='foot/concrete_heavy_02', jump='impact/gate_close_01', strikes='motor/crane_start_stop_01', faults='electric/weld_sparks_01', power='electric/lamps_power_up_01'),
    ronin=dict(idle='gear/tower_clock_01', joints='gear/generator_crank_02', steps='debris/ringing_clicks_01', jump='chain/smash_hall_01', strikes='ratchet/hoist_pawl_01', faults='chain/grind_01', power='gear/generator_crank_01'),
    halo=dict(idle='jet/tank_turbine_whine_01', joints='airtool/drill_start_05', steps='foot/stone_step_02', jump='jet/pass_01', strikes='airtool/nut_runner_ramp_02', faults='fan/noisy_bearing_01', power='jet/tank_turbine_whine_01'),
    titan=dict(idle='engine/diesel_idle_04', joints='hydraulic/loader_bucket_01', steps='impact/concrete_slam_01', jump='impact/tank_machine_01', strikes='engine/diesel_rev_01', faults='hydraulic/loader_shake_02', power='engine/diesel_crank_01'),
    viper=dict(idle='ambience/broadcast_racks_01', joints='servo/lens_focus_14', steps='foot/paving_run_02', jump='motor/drill_start_hold_stop_01', strikes='servo/lens_focus_07', faults='servo/receipt_printer_01', power='servo/printer_axis_01'),
    echo=dict(idle='motor/industrial_cycle_03', joints='motor/industrial_whirr_01', steps='foot/paving_run_01', jump='spring/release_01', strikes='spring/scissor_spring_01', faults='spring/scissor_spring_02', power='pneumatic/air_burst_02'),
    frost=dict(idle='ambience/vacuum_pumps_01', joints='pneumatic/compressor_run_01', steps='ice/crack_01', jump='steam/burst_04', strikes='airtool/chisel_start_05', faults='ice/crack_08', power='pneumatic/compressor_cycle_01'),
    anubis=dict(idle='hum/wind_generator_inside_01', joints='motor/elevator_door_01', steps='foot/stone_step_01', jump='impact/on_concrete_02', strikes='impact/brake_drum_hung_01', faults='debris/rocks_bucket_01', power='bell/gong_sabi_02'),
    brass=dict(idle='steam/loco_run_01', joints='motor/belt_drive_cycle_01', steps='impact/barrel_boom_02', jump='steam/burst_01', strikes='steam/loco_start_02', faults='steam/hiss_01', power='steam/loco_start_02'),
    onyx=dict(idle='fire/furnace_roar_01', joints='scrape/metal_strokes_02', steps='impact/pipe_fist_01', jump='impact/metal_boom_01', strikes='fire/torch_ignition_02', faults='fire/hot_steel_on_wood_01', power='fan/extractor_01'))


def panel(a, b, x, sr, title, span):
    k = max(1, len(x) // 900); y = x[:len(x) // k * k].reshape(-1, k); t = np.arange(len(y)) * k / sr; a.fill_between(t, y.min(1), y.max(1), color='#1f4e79', lw=0); m = max(1e-4, np.abs(x).max()); a.set_ylim(-m, m); a.set_xlim(0, span); a.set_title(title, fontsize=7, loc='left', pad=2); a.axis('off')
    nf = 2048; h = max(64, int(span * sr / 700)); X = np.pad(x, (nf // 2, nf)); fr = np.lib.stride_tricks.sliding_window_view(X, nf)[::h] * np.hanning(nf); s = 20 * np.log10(np.abs(np.fft.rfft(fr)).T + 1e-7); f = np.fft.rfftfreq(nf, 1 / sr); g = np.geomspace(40, 20000, 150)
    s = s[np.searchsorted(f, g).clip(0, len(f) - 1)]; b.imshow(s, origin='lower', aspect='auto', cmap='magma', vmin=s.max() - 75, vmax=s.max(), extent=(0, len(x) / sr, 0, 150)); b.set_xlim(0, span); b.set_facecolor('black'); b.set_yticks([np.searchsorted(g, v) for v in (100, 1000, 10000)], ['100', '1k', '10k'], fontsize=5); b.tick_params(axis='x', labelsize=5, length=2)


for r, refs in REF.items():
    if not os.path.isdir(f'{root}/{r}'): continue
    fig, ax = plt.subplots(len(S) * 2, 3, figsize=(16, 17), gridspec_kw=dict(height_ratios=[1, 2.6] * len(S), hspace=.28, wspace=.07))
    for i, s in enumerate(S):
        x, sr = sf.read(f'{LIB}/{refs[s]}.flac', always_2d=True); sf.write(f'{root}/{r}/{s}_raw.wav', x[:7 * sr].mean(1), sr, subtype='PCM_16')
        span = len(sf.read(f'{root}/{r}/{s}_v2.wav')[0]) / sr
        for c, v in enumerate(('v2', 'v1', 'raw')):
            a, b = ax[2 * i, c], ax[2 * i + 1, c]; p = f'{root}/{r}/{s}_{v}.wav'
            if os.path.exists(p): y, q = sf.read(p); panel(a, b, y, q, f"{s}  {dict(v2='v2', v1='v1 (audio.js)', raw='real recording: ' + refs[s])[v]}   peak {20 * np.log10(np.abs(y).max() + 1e-6):.0f} dBFS", max(span, len(y) / q) if v == 'v2' else len(y) / q)
            else: a.axis('off'); b.axis('off'); b.text(.5, .5, 'v1 has no sound for this', ha='center', fontsize=8, color='#777', transform=b.transAxes)
    fig.suptitle(r.upper(), fontsize=13, y=.905); fig.savefig(f'{root}/{r}.png', dpi=80, bbox_inches='tight'); plt.close(fig); print(r)
