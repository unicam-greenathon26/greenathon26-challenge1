"""Run inside Blender 5.3. See README for the command and output paths."""
import argparse
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
import chapters
from track import SUBFRAMES
from model import reset
from studio import save, export

CHAPTERS = ('camerino', 'vigilia', 'corteo', 'corsa', 'spada', 'archivio')
parser = argparse.ArgumentParser()
parser.add_argument('scenes',nargs='*')
parser.add_argument('--glb', type=Path, default=HERE.parents[1]/'frontend/public/game/assets/stage')
parser.add_argument('--studio', type=Path, default=HERE/'renders')
parser.add_argument('--preview', action='store_true')
parser.add_argument('--ao',type=int,default=16)
args = parser.parse_args(sys.argv[sys.argv.index('--')+1:] if '--' in sys.argv else [])
for name in args.scenes or CHAPTERS:
    if name not in CHAPTERS:
        parser.error('Unknown scene '+name)
    scene = reset(6)
    lens = getattr(chapters,name)()
    export(scene,name,args.glb.resolve(),args.ao,rate=SUBFRAMES if name in ('corsa','spada') else 1)
    save(scene,name,args.studio.resolve(),args.preview,**lens)
