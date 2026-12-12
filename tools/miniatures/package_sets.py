"""Prepare portable, camera-framed copies of the editable Blender projects."""
import argparse
from pathlib import Path
import sys

import bpy

HERE = Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
from films import PALIO, FLIGHT

CHAPTERS = PALIO.shots
INTERACTIVE = ('medal', 'cumulus', 'ducale', 'swift', 'mercato', 'guide', 'pip', 'piazza', 'navata', 'palazzo', 'duomo', 'santamaria', 'rocca', 'festa')


def studio_view(scene):
    # The models are hand coloured with mesh attributes. Show those in Solid
    # without waiting for shader compilation or a Cycles preview on opening.
    for area in bpy.context.screen.areas:
        if area.type != 'VIEW_3D':
            continue
        view = area.spaces.active
        view.camera = scene.camera
        view.region_3d.view_perspective = 'CAMERA'
        view.region_3d.view_camera_zoom = 11
        view.shading.type = 'SOLID'
        view.shading.color_type = 'VERTEX'
        view.shading.show_cavity = True
        view.overlay.show_overlays = False
        view.show_gizmo = False


def portable(source, dest):
    if not source.is_file() or source.resolve() == dest.resolve():
        raise ValueError(f'Expected an existing project and a separate output for {source}')
    bpy.ops.wm.open_mainfile(filepath=str(source), load_ui=True, use_scripts=False)
    scene = bpy.context.scene
    scene.frame_set(scene.frame_start)
    meshes = [obj for obj in scene.objects if obj.type == 'MESH']
    if not meshes or not scene.camera or not bpy.data.actions:
        raise ValueError(f'Missing geometry, camera or animation in {source}')
    scene.render.filepath = '//renders/' + source.stem + '-'
    studio_view(scene)
    dest.parent.mkdir(parents=True, exist_ok=True)
    bpy.context.preferences.filepaths.save_version = 0
    bpy.ops.wm.save_as_mainfile(filepath=str(dest), relative_remap=False, compress=True)
    print(f'{dest.name}  {len(meshes)} meshes  {len(bpy.data.actions)} actions  '
          f'{scene.frame_start}..{scene.frame_end} at {scene.render.fps} fps', flush=True)


if __name__ == '__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument('--studio', type=Path, default=HERE / 'renders')
    parser.add_argument('--out', type=Path, default=HERE / 'renders' / 'portable')
    parser.add_argument('--with-flight', action='store_true', help='Also include the five flight scenes')
    parser.add_argument('--with-book', action='store_true', help='Also include the pop-up illustration')
    args = parser.parse_args(sys.argv[sys.argv.index('--')+1:] if '--' in sys.argv else [])
    source, dest = args.studio.resolve(), args.out.resolve()
    for name in CHAPTERS + INTERACTIVE:
        portable(source / (name + '.blend'), dest / 'Sets' / (name + '.blend'))
    if args.with_book:
        portable(source/'book/storybook.blend', dest/'Sets/storybook.blend')
    for film in ((PALIO,FLIGHT) if args.with_flight else (PALIO,)):
        for i, name in enumerate(film.shots, 1):
            portable(source / film.footage / (name + '.blend'),
                     dest / film.projects / f'{i:02} {name}.blend')
