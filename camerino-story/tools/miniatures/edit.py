"""Cut the animated Cycles scenes and packed score into one native project."""
from pathlib import Path
import argparse
from shutil import copyfile
import sys
from tempfile import TemporaryDirectory

import bpy

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from films import FILMS, FPS, SHOT_FRAMES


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
    if scene.render.fps != FPS or (scene.frame_start, scene.frame_end) != (1, SHOT_FRAMES):
        raise ValueError(f'Expected a six-second chapter in {path}')
    movie.timeline_markers.new(title, frame=first)
    strip = movie.sequence_editor.strips.new_scene(title, scene, channel=2, frame_start=first)
    strip.scene_input = 'CAMERA'
    cameras = [m for m in scene.timeline_markers if m.camera]
    if strip.duration != SHOT_FRAMES or not any(m.frame == 1 for m in cameras):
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


def assemble(source, dest, film):
    # A strip stores its own source path even after the audio is packed.
    # Give Blender a temporary project root so both paths can be relative.
    with TemporaryDirectory() as work:
        bpy.ops.wm.read_factory_settings(use_empty=True)
        copyfile(source / film.score, Path(work) / film.score)
        bpy.ops.wm.save_as_mainfile(filepath=str(Path(work) / 'work.blend'))
        cut(source, dest, film)


def cut(source, dest, film):
    movie = bpy.context.scene
    movie.name = '00 ' + film.title
    movie.frame_start, movie.frame_end = 1, film.frames
    output = movie.render
    output.fps = FPS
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
    output.filepath = '//renders/' + film.title + '-'
    editor = movie.sequence_editor_create()
    audio = editor.strips.new_sound('Music and foley', '//' + film.score, 1, 1)
    audio.show_waveform = True
    if audio.duration != movie.frame_end:
        raise ValueError('Expected the soundtrack length to match the footage.')
    audio.sound.pack()
    for n, (key, title) in enumerate(zip(film.shots, film.titles, strict=True)):
        shot = insert_shot(movie, source / film.footage / (key + '.blend'),
                           f'{n+1:02} {title}', 1+n*SHOT_FRAMES)
        shot.color_tag = f'COLOR_{(3, 5, 2, 4, 1, 6)[n]:02}'
    fade(editor.strips, 'Fade in', 1, 7, 1, 0)
    fade(editor.strips, 'Fade out', film.frames-10, film.frames, 0, 1)
    for strip in editor.strips:
        strip.select = False
    # Imported meshes are local. Keep their optional provenance references
    # pointed at the bundled chapter files for future Blender appends.
    for block in bpy.data.user_map():
        ref = block.library_weak_reference
        if ref and (key := Path(ref.filepath).stem) in film.shots:
            ref.filepath = f'//{film.projects}/{film.shots.index(key)+1:02} {key}.blend'
    movie.frame_set(73)
    timeline()
    dest.parent.mkdir(parents=True, exist_ok=True)
    bpy.context.preferences.filepaths.save_version = 0
    bpy.ops.wm.save_as_mainfile(filepath=str(dest), relative_remap=False, compress=True)
    print(f'{len(bpy.data.scenes)} scenes, {len(editor.strips)} strips, {audio.sound.packed_file.size} bytes packed')


if __name__ == '__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument('--studio', type=Path, default=HERE / 'renders')
    parser.add_argument('--out', type=Path)
    parser.add_argument('--film', choices=FILMS, default='palio')
    args = parser.parse_args(sys.argv[sys.argv.index('--')+1:] if '--' in sys.argv else [])
    film = FILMS[args.film]
    output = args.out or args.studio / 'portable' / (film.title + '.blend')
    assemble(args.studio.resolve(), output.resolve(), film)
