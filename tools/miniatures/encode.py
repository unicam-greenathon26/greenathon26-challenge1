"""Master either short from Cycles frames and a stereo WAV."""
import argparse
import json
from pathlib import Path
from struct import unpack
import subprocess
from tempfile import TemporaryDirectory
import wave

from films import FILMS, FPS, PALIO

HERE = Path(__file__).resolve().parent
STAGE = HERE.parents[1] / 'frontend/public/game/assets/stage'


def check_sources(source, film=PALIO):
    for frame in range(1, film.frames + 1):
        path = source / film.footage / f'{frame:04d}.png'
        if not path.is_file():
            raise SystemExit(f'Missing frame {path}. Resume the {film.title} render.')
        with path.open('rb') as image:
            header = image.read(24)
        if (len(header) < 24 or header[:8] != b'\x89PNG\r\n\x1a\n' or
                unpack('>II', header[16:24]) != (1920, 1080)):
            raise SystemExit(f'Expected a 1920x1080 PNG at {path}.')
    with wave.open(str(source / film.score)) as score:
        if (score.getnchannels(), score.getframerate(), score.getnframes()) != (2, 48000, 48000 * film.frames // FPS):
            raise SystemExit(f'Expected exactly {film.frames//FPS} seconds of 48 kHz stereo audio.')


def encode(source, dest, width, crf, bitrate, film=PALIO):
    dest.parent.mkdir(parents=True, exist_ok=True)
    # Write on the destination volume so partial files never replace a good film.
    with TemporaryDirectory(dir=dest.parent) as temp:
        output = Path(temp) / 'short.mp4'
        filters = (f'scale={width}:-2:flags=lanczos:out_color_matrix=bt709:out_range=tv,'
                   f'format=yuv420p,fade=in:st=0:d=0.25,fade=out:st={film.frames/FPS-.45:.2f}:d=0.45')
        subprocess.run([
            'ffmpeg', '-v', 'error', '-xerror', '-framerate', str(FPS), '-start_number', '1',
            '-i', str(source / film.footage / '%04d.png'), '-i', str(source / film.score),
            '-map', '0:v:0', '-map', '1:a:0', '-t', str(film.frames // FPS),
            '-vf', filters, '-c:v', 'libx264', '-threads', '6', '-preset', 'slow',
            '-crf', str(crf), '-g', '48', '-force_key_frames', 'expr:gte(t,n_forced*6)',
            '-pix_fmt', 'yuv420p', '-color_primaries', 'bt709', '-color_trc', 'bt709',
            '-colorspace', 'bt709', '-c:a', 'aac', '-b:a', bitrate, '-ar', '48000',
            '-movflags', '+faststart', '-metadata', f'title=Camerino Kids · {film.title}',
            str(output),
        ], check=True)
        video, audio = json.loads(subprocess.check_output([
            'ffprobe', '-v', 'error', '-show_streams', '-of', 'json', str(output),
        ]))['streams']
        if (video['codec_name'] != 'h264' or int(video['nb_frames']) != film.frames or
                video['width'] != width or video['height'] != width * 9 // 16 or
                video['r_frame_rate'] != '24/1' or audio['codec_name'] != 'aac' or
                audio['channels'] != 2 or abs(float(audio['duration']) - film.frames / FPS) > .02):
            raise SystemExit(f'Unexpected streams for {dest}.')
        output.replace(dest)
        print(f'{dest}  {width}x{video["height"]}  {dest.stat().st_size / 10**6:.1f} MB', flush=True)


if __name__ == '__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument('--source', type=Path, default=HERE / 'renders')
    parser.add_argument('--web', type=Path, default=STAGE, help='Destination folder for the two site sizes')
    parser.add_argument('--master', type=Path, help='Optional path for a high-quality 1080p MP4')
    parser.add_argument('--film', choices=FILMS, default='palio')
    args = parser.parse_args()
    film = FILMS[args.film]
    check_sources(args.source, film)
    encode(args.source, args.web / f'{film.web}.mp4', 1600, 21, '192k', film)
    encode(args.source, args.web / f'{film.web}-small.mp4', 960, 22, '128k', film)
    if args.master:
        encode(args.source, args.master, 1920, 14, '256k', film)
