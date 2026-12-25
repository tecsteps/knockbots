"""Who stands on the boardwalk at the Sleeper's side: numbers shared by the geometry (jungle.py) and the movement (life.py). No Blender in here."""
WALK = (-1.0, 7.6, -38.4, -4.45)      # x from, x to, z, height of the boardwalk
# name: x, size (1 = 1.9 m), turn in degrees (0 looks at us, 180 at the Sleeper), colours (body, second, hat), kind of arms
FOLK = dict(
    guide=dict(x=1.0, s=.95, ry=70, c=('sand', 'pack', 'straw'), arms='flag'),
    tall=dict(x=3.05, s=1.08, ry=200, c=('teal', 'sand', None), arms='camera'),
    scratch=dict(x=4.45, s=.92, ry=118, c=('sky', 'dark', 'straw'), arms='scratch'),
    small=dict(x=5.25, s=.56, ry=232, c=('rust', 'leafy', None), arms='point'),
    hips=dict(x=6.45, s=.98, ry=14, c=('leafy', 'pack', 'sand'), arms='selfie'))
HIP, NECK, SHOULDER = .82, 1.50, 1.36      # heights at size 1
