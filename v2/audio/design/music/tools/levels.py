# Levels of the finished mixes: around the loop point, per four bars, per layer, true peaks. usage: levels.py MIX_DIR piece...
import sys,json,numpy as np,soundfile as sf;sys.path.insert(0,__import__('os').path.dirname(__import__('os').path.abspath(__file__)))
import pyloudnorm;SR=48000;M=pyloudnorm.Meter(SR);from scipy import signal
from pieces import PIECES
L=lambda x:M.integrated_loudness(x) if len(x)>SR*.5 else -99
def tp(x): return 20*np.log10(np.abs(signal.resample_poly(x,4,1,axis=0)).max())
for p in sys.argv[2:]:
    fn,bpm,bars=PIECES[p];b=240/bpm;x=sf.read(f'{sys.argv[1]}/{p}.wav')[0];s=lambda a,z:x[int(a*b*SR):int(z*b*SR)]
    out=[f'{p}: last bar {L(s(bars-1,bars)):.1f}, bar it repeats from {L(s(4,5)):.1f}, last 4 {L(s(bars-4,bars)):.1f}, repeat 4 {L(s(4,8)):.1f}']
    sec=[L(s(a,a+4)) for a in range(0,bars-3,4)];out.append('4-bar levels '+' '.join(f'{v:.0f}' for v in sec)+f', range {max(sec)-min(sec):.1f}')
    try:
        st={k:sf.read(f'{sys.argv[1]}/{p}.{k}.wav')[0] for k in ('base','fight','final')};out.append('calm %.1f, fight %.1f, final %.1f LUFS'%(L(st['base']),L(st['base']+st['fight']),L(sum(st.values()))));out.append('true peak '+' '.join(f'{k} {tp(v):.1f}' for k,v in st.items())+f' b+f {tp(st["base"]+st["fight"]):.1f}')
    except Exception: pass
    out.append(f'mix true peak {tp(x):.2f}, crest {20*np.log10(np.abs(x).max())-L(x):.1f}');print('\n  '.join(out),flush=True)
