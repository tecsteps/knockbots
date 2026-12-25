"""Knockbots v2 Blender kit. Run scripts with v2/tools/blender.sh; see README.md."""
import sys
from .geo import *            # noqa: F401,F403
from .geo import Geo, Group, Loft, M, look
from .quality import Q, quality, set_quality
from .rig import Skeleton, swap, module_of, MODULES, HIERARCHY
from .scene import Robot, reset, obj, show_loss
from . import geo, parts, materials, rig, scene, render


def args():
    """Arguments after the script name."""
    return sys.argv[sys.argv.index('--') + 1:] if '--' in sys.argv else []
