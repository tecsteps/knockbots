"""Cook new pictures and put them under the cooked mesh that is already there: vertices, LODs and bones stay byte for byte.

    python3 retex.py KBCOOK EXPORT WORK [QUALITY]       EXPORT has <robot>.glb, textures/, runtime/<robot>.kbm
Values.py leaves the normals alone, so their old file is kept under the new name. QUALITY is a list, 23,21: a file that came out larger than the one it replaces is taken from the next cook. If one is still larger nothing
is written."""
import glob
import os
import re
import shutil
import subprocess
import sys
HERE = os.path.dirname(os.path.abspath(__file__))


def main(cook, export, work, quality='23,21'):
    name = os.path.basename(HERE)
    rt = f'{export}/runtime'
    os.makedirs(work, exist_ok=True)
    subprocess.run([sys.executable, f'{HERE}/slim.py', f'{export}/{name}.glb', f'{work}/{name}.glb'], check=True, stdout=subprocess.DEVNULL)
    pick = lambda blob: re.findall(rb'%s_[a-z]_[0-9a-f]{12}\.ktx2' % name.encode(), blob[:8192])
    old = open(f'{rt}/{name}.kbm', 'rb').read()
    was, new = pick(old), {}
    size = lambda f: os.path.getsize(f)
    for q in quality.split(','):
        if len(new) == len(was):
            break
        d = f'{work}/q{q}'
        shutil.rmtree(d, ignore_errors=True)
        os.makedirs(d)
        subprocess.run([cook, 'model', f'{work}/{name}.glb', f'{d}/{name}.kbm', '--quality', q, '--mode', 'xuastc6', '--tex', '2048', '--force'], check=True, stdout=subprocess.DEVNULL)
        now = pick(open(f'{d}/{name}.kbm', 'rb').read())
        assert [a.split(b'_')[1] for a in was] == [b.split(b'_')[1] for b in now]
        for i, (a, b) in enumerate(zip(was, now)):
            path = f'{d}/{b.decode()}'
            if a.split(b'_')[1] in ((b'n', b'e') if name == 'titan' else (b'n',)):      # not repainted: the old file, under the name the new ORM gives it
                shutil.copy(f'{rt}/{a.decode()}', path)
            if i not in new and size(path) <= size(f'{rt}/{a.decode()}'):
                new[i] = (b, path)
                print(q, a.decode(), size(f'{rt}/{a.decode()}'), '->', b.decode(), size(path), flush=True)
    bad, out = len(was) - len(new), old
    for i, (b, _) in new.items():
        out = out.replace(was[i], b)
    if bad:
        sys.exit(f'{bad} files are still larger, nothing written')
    for a in was:
        if os.path.exists(f'{rt}/{a.decode()}'):
            os.remove(f'{rt}/{a.decode()}')
    for b, path in new.values():
        shutil.copy(path, rt)
    open(f'{rt}/{name}.kbm', 'wb').write(out)
    print('total', sum(os.path.getsize(f) for f in glob.glob(f'{rt}/*')))


if __name__ == '__main__':
    main(*sys.argv[1:])
