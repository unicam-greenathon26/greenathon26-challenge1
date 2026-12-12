"""Cut the six animated Cycles scenes and packed score into one native project."""
from pathlib import Path
import argparse
from shutil import copyfile
import sys
from tempfile import TemporaryDirectory

import bpy

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from package_sets import CHAPTERS

TITLES = ('Meet Pip', 'The bonfire', 'The procession', 'The footrace', 'The podium', 'The archive')
TITLE = 'Pip and the Palio'


def insert_shot(movie, path, title, first):
    with bpy.data.libraries.load(str(path), link=False) as (source, target):
        if len(source.scenes) != 1:
            raise ValueError(f'Expected one scene in {path}')
        target.scenes = source.scenes
    scene = target.scenes[0]
    scene.name = title
    scene.render.filepath = '//renders/' + path.stem + '-'
    scene.render.use_persistent_data = False
    scene.display.shading.color_type = 'VERTEX'
    if scene.render.fps != 24 or (scene.frame_start, scene.frame_end) != (1, 144):
        raise ValueError(f'Expected a six-second chapter in {path}')
    movie.timeline_markers.new(title, frame=first)
    strip = movie.sequence_editor.strips.new_scene(title, scene, channel=2, frame_start=first)
    strip.scene_input = 'CAMERA'
    if strip.duration != 144 or len(scene.timeline_markers) != 2:
        raise ValueError(f'Unexpected edit in {path}')
    return strip


def fade(strips, name, first, last, start_alpha, end_alpha):
    strip = strips.new_effect(name, 'COLOR', 3, first, length=last - first + 1)
    strip.color = (0, 0, 0)
    strip.blend_type = 'ALPHA_OVER'
    for frame, alpha in ((first, start_alpha), (last, end_alpha)):
        strip.blend_alpha = alpha
        strip.keyframe_insert(data_path='blend_alpha', frame=frame)


def timeline():
    area = next(a for a in bpy.context.screen.areas if a.type == 'VIEW_3D')
    area.type = 'SEQUENCE_EDITOR'
    view = area.spaces.active
    view.view_type = 'SEQUENCER_PREVIEW'
    view.show_region_ui = False
    region = next(r for r in area.regions if r.type == 'WINDOW')
    with bpy.context.temp_override(area=area, region=region):
        if bpy.ops.sequencer.view_all.poll():
            bpy.ops.sequencer.view_all()


def assemble(source, dest):
    # A strip stores its own source path even after the audio is packed.
    # Give Blender a temporary project root so both paths can be relative.
    with TemporaryDirectory() as work:
        bpy.ops.wm.read_factory_settings(use_empty=True)
        copyfile(source / 'score.wav', Path(work) / 'score.wav')
        bpy.ops.wm.save_as_mainfile(filepath=str(Path(work) / 'work.blend'))
        cut(source, dest)


def cut(source, dest):
    movie = bpy.context.scene
    movie.name = '00 ' + TITLE
    movie.frame_start, movie.frame_end = 1, 864
    output = movie.render
    output.fps = 24
    output.fps_base = 1
    output.resolution_x, output.resolution_y, output.resolution_percentage = 1920, 1080, 100
    output.use_sequencer = True
    output.use_sequencer_override_scene_strip = False
    output.sequencer_gl_preview = 'SOLID'
    movie.display.shading.color_type = 'VERTEX'
    movie.view_settings.view_transform = 'AgX'
    movie.view_settings.look = 'AgX - Medium High Contrast'
    output.image_settings.media_type = 'VIDEO'
    output.ffmpeg.format = 'MPEG4'
    output.ffmpeg.codec = 'H264'
    output.ffmpeg.constant_rate_factor = 'PERC_LOSSLESS'
    output.ffmpeg.audio_codec = 'AAC'
    output.ffmpeg.audio_mixrate = 48000
    output.ffmpeg.audio_bitrate = 256
    output.filepath = '//renders/' + TITLE + '-'
    editor = movie.sequence_editor_create()
    audio = editor.strips.new_sound('Music and foley', '//score.wav', 1, 1)
    audio.show_waveform = True
    if audio.duration != movie.frame_end:
        raise ValueError('Expected exactly 36 seconds of music.')
    audio.sound.pack()
    for n, (key, title) in enumerate(zip(CHAPTERS, TITLES)):
        shot = insert_shot(movie, source / 'film' / (key + '.blend'), f'{n+1:02} {title}', 1+n*144)
        shot.color_tag = f'COLOR_{(3, 5, 2, 4, 1, 6)[n]:02}'
    fade(editor.strips, 'Fade in', 1, 7, 1, 0)
    fade(editor.strips, 'Fade out', 854, 864, 0, 1)
    for strip in editor.strips:
        strip.select = False
    # Imported meshes are local. Keep their optional provenance references
    # pointed at the bundled chapter files for future Blender appends.
    for block in bpy.data.user_map():
        ref = block.library_weak_reference
        if ref and (key := Path(ref.filepath).stem) in CHAPTERS:
            ref.filepath = f'//Shots/{CHAPTERS.index(key)+1:02} {key}.blend'
    movie.frame_set(73)
    timeline()
    dest.parent.mkdir(parents=True, exist_ok=True)
    bpy.context.preferences.filepaths.save_version = 0
    bpy.ops.wm.save_as_mainfile(filepath=str(dest), relative_remap=False, compress=True)
    print(f'{len(bpy.data.scenes)} scenes, {len(editor.strips)} strips, {audio.sound.packed_file.size} bytes packed')


if __name__ == '__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument('--studio', type=Path, default=HERE / 'renders')
    parser.add_argument('--out', type=Path, default=HERE / 'renders' / 'portable' / (TITLE + '.blend'))
    args = parser.parse_args(sys.argv[sys.argv.index('--')+1:] if '--' in sys.argv else [])
    assemble(args.studio.resolve(), args.out.resolve())
