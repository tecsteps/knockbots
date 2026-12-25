"""Acquire one of N flock slots, then exec Blender (see blender.sh)."""
import fcntl, os, random, sys, time

lock_dir = os.environ['KB_LOCK_DIR']
slots = max(1, int(os.environ.get('KB_BLENDER_SLOTS', '2')))
limit = float(os.environ.get('KB_BLENDER_WAIT', '0'))
paths = [os.path.join(lock_dir, f'slot{i}.lock') for i in range(slots)]


def note(path):
    try:
        with open(path) as f:
            return f.read().strip().replace('\n', ' ') or 'starting'
    except OSError:
        return 'unknown'


def grab(path):
    fd = os.open(path, os.O_RDWR | os.O_CREAT, 0o666)
    try:
        fcntl.flock(fd, fcntl.LOCK_EX | fcntl.LOCK_NB)
        return fd
    except OSError:
        os.close(fd)
        return None


args = sys.argv[1:]
if args == ['--status']:
    for p in paths:
        fd = grab(p)
        print(os.path.basename(p), 'free' if fd is not None else 'BUSY ' + note(p))
        if fd is not None:
            os.close(fd)
    sys.exit(0)
if not args or args[0] in ('-h', '--help'):
    sys.exit('usage: blender.sh [scene.blend] script.py [args...] | --status')

blend = args.pop(0) if args[0].endswith('.blend') else None
if not args or not os.path.isfile(args[0]):
    sys.exit(f'blender.sh: script not found: {args[0] if args else "(none)"}')
script, rest = os.path.abspath(args[0]), args[1:]
if rest[:1] == ['--']:
    rest = rest[1:]

start = last = time.time()
fd = None
while fd is None:
    for p in random.sample(paths, len(paths)):
        fd = grab(p)
        if fd is not None:
            break
    else:
        now = time.time()
        if limit and now - start > limit:
            sys.exit(f'blender.sh: no free slot after {limit:.0f}s')
        if now - last > 30:
            last = now
            print('blender.sh: waiting for a slot:', ' | '.join(note(q) for q in paths), file=sys.stderr, flush=True)
        time.sleep(0.4 + random.random() * 0.4)

os.ftruncate(fd, 0)
os.write(fd, f'pid={os.getpid()} since={time.strftime("%H:%M:%S")} {script}\n'.encode())
os.set_inheritable(fd, True)
art = os.environ['KB_ART']
blender = os.environ['KB_BLENDER']
cmd = [blender, '-b', '--factory-startup', '--python-exit-code', '1']
if blend:
    cmd.append(blend)
cmd += ['--python-expr', f'import sys; sys.dont_write_bytecode = True; sys.path.insert(0, {art!r})', '-P', script, '--'] + rest
os.execv(blender, cmd)
