"""Publish the first and last pages of the invitation and its silent camera move."""
import argparse
import json
from pathlib import Path
from struct import unpack
import subprocess
from tempfile import TemporaryDirectory

from films import FPS

HERE = Path(__file__).resolve().parent
WEB = HERE.parents[1] / 'frontend/public/panorama'
FRAMES = 8*FPS


def source(folder, f):
    image = folder / f'{f:04d}.png'
    with image.open('rb') as file:
        header = file.read(24)
    if header[:8] != b'\x89PNG\r\n\x1a\n' or unpack('>II',header[16:24])!=(1920,1152):
        raise SystemExit(f'Expected a full-size Cycles frame at {image}.')
    return image


def posters(folder, dest):
    dest.mkdir(exist_ok=True,parents=True)
    with TemporaryDirectory(dir=dest) as temp:
        for f,name in [(1,'closed'),(FRAMES,'open')]:
            output = Path(temp)/f'book-{name}.webp'
            subprocess.run(['cwebp','-quiet','-q','88','-m','6','-resize','1280','768',
                            source(folder,f),'-o',output],check=True)
            print(f'{output.name}  {output.stat().st_size/1024:.0f} KiB')
            output.replace(dest/output.name)


def encode(folder, dest, width, crf):
    dest.parent.mkdir(exist_ok=True,parents=True)
    with TemporaryDirectory(dir=dest.parent) as temp:
        output = Path(temp)/'book.mp4'
        subprocess.run([
            'ffmpeg','-v','error','-xerror','-framerate',str(FPS),'-start_number','1',
            '-i',folder/'%04d.png','-an','-frames:v',str(FRAMES),
            '-vf',f'scale={width}:-2:flags=lanczos:out_color_matrix=bt709:out_range=tv',
            '-pix_fmt','yuv420p','-c:v','libx264','-preset','slow','-threads','6',
            '-crf',str(crf),'-g','48','-color_primaries','bt709','-color_trc','bt709',
            '-colorspace','bt709','-movflags','+faststart',
            '-metadata','title=Camerino Story · Pip and the pop-up town',output,
        ],check=True)
        video, = json.loads(subprocess.check_output([
            'ffprobe','-v','error','-show_streams','-of','json',output,
        ]))['streams']
        if (video['codec_name']!='h264' or int(video['nb_frames'])!=FRAMES or
                video['width']!=width or video['height']!=width*3//5 or
                video['r_frame_rate']!='24/1' or float(video['duration'])!=8):
            raise SystemExit(f'Unexpected streams for {dest}.')
        subprocess.run(['ffmpeg','-v','error','-xerror','-i',output,'-f','null','-'],check=True)
        print(f'{dest.name}  {width}x{video["height"]}  {output.stat().st_size/1024:.0f} KiB')
        output.replace(dest)


if __name__ == '__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument('--source',type=Path,default=HERE/'renders'/'book')
    parser.add_argument('--web',type=Path,default=WEB)
    parser.add_argument('--posters-only',action='store_true')
    parser.add_argument('--master',type=Path)
    args = parser.parse_args()
    posters(args.source,args.web)
    if not args.posters_only:
        for f in range(1,FRAMES+1):
            source(args.source,f)
        encode(args.source,args.web/'book.mp4',1440,23)
        encode(args.source,args.web/'book-small.mp4',800,23)
        if args.master:
            encode(args.source,args.master,1920,14)
