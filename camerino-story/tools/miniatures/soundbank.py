"""Original effects for the Web Audio walk. Use the same venv as score.py."""
import json
from pathlib import Path
import subprocess

import numpy as np
from scipy import signal
from scipy.io import wavfile

import score
from ambience import Air
from score import RATE, TAU, seconds, hiss, play

HERE = Path(__file__).resolve().parent
DEST = HERE.parents[1] / 'frontend/public/game/assets/stage'
rng = np.random.default_rng(814)


class Bank:
    def __init__(self):
        self.audio = []
        self.length = 0
        self.cues = {}

    def add(self, name, duration, level, loop=False):
        n = round(duration*RATE)
        # A mild stereo response evokes stone courtyards. For loops, fold
        # the reverb tail back across the seam before writing sample offsets.
        audio = score.mix[:n].copy()
        score.mix.fill(0)
        mono = audio.mean(axis=1)
        for channel in (0,1):
            t = seconds(min(duration, 1.17))
            room = hiss(t, 184, 5770)*np.exp(-5.72*t)
            room[:1710] = 0
            echo = signal.fftconvolve(mono, room/np.linalg.norm(room))
            audio[:,channel] += .22*echo[:n]
            if loop:
                audio[:len(echo)-n,channel] += .22*echo[n:]
        if not loop:
            audio[-1920:] *= np.cos(np.linspace(0,np.pi/2,1920))[:,None]**2
        # Target RMS, with headroom left for overlapping notes and footsteps.
        gain = min(level / np.sqrt(np.mean(audio**2)), .34/np.max(np.abs(audio)))
        audio *= gain
        assert np.isfinite(audio).all()
        pad = 4096
        if loop:
            piece = np.vstack((audio[-pad:],audio,audio[:pad]))
        else:
            piece = np.pad(audio, ((pad,pad),(0,0)))
        self.audio.append(piece)
        self.cues[name] = [(self.length+pad)/RATE, duration]
        self.length += len(piece)

    def write(self):
        path = HERE / 'renders/foley.wav'
        path.parent.mkdir(exist_ok=True, parents=True)
        data = np.round(np.vstack(self.audio)*32767).astype('<i2')
        wavfile.write(path,RATE,data)
        DEST.mkdir(exist_ok=True, parents=True)
        subprocess.run(['ffmpeg','-v','error','-y','-i',str(path),'-ar',str(RATE),
                        '-c:a','libmp3lame','-b:a','128k',str(DEST/'foley.mp3')],check=True)
        (DEST/'foley.json').write_text(json.dumps(self.cues, indent=2)+'\n')


def meadow(bank):
    air = Air(945)
    air.breeze()
    for i, t in enumerate((2.41,12.25,18.48,24.17)):
        air.reply(t, 1920+i*107, .61*(-1)**i, .029, 2+i%2)
    score.mix[:len(air.audio)] += air.audio
    # Sparse phrases from the film. Leave space between the answering parts.
    for i, start in enumerate((.5, 3.5, 9.5, 15.5, 18.5, 24.5)):
        notes = score.TUNE[(0,1,7,9,10,23)[i]]
        for k,note in enumerate(notes):
            if note:
                score.pluck(start+.39*k,note,.059+.017*(k==0),.34*(-1)**i)
                if not k:
                    score.bows(start,note-24,1.97,.052,-.31)
    bank.add('air',30,.021,loop=True)


def courtyard(bank):
    for i in range(4):
        # The heel lands first. The softer leather sole follows it.
        t = seconds(.25)
        pan = .107*(-1)**i
        heel = hiss(t, 119, 373)*np.exp(-31*t)+.64*hiss(t, 461, 3260)*np.exp(-64*t)
        play(0,heel*(1-np.exp(-1440*t)),.1,pan)
        sole = .52*hiss(t, 148, 544)+.46*hiss(t, 1200, 4630)
        play(.046+.007*i,sole*np.exp(-30*t)*(1-np.exp(-172*t)),.074,pan)
        bank.add('step'+str(i),.33,.038)
    for i in (0,1):
        score.drum(.003,1,-.28 if i else .26,bool(i))
        bank.add(('drum','rim')[i],.79,.042 if i else .058)
    for k in range(3):
        t = seconds(.395)
        wave = .59*hiss(t, 373, 2170)+.41*hiss(t, 2297, 7840)
        play(.104*k, wave*np.sin(np.pi*t/.395)**(1.65+k), .12, (k-1)*.43)
    bank.add('pages',.68,.041)
    for k in range(3):
        t = seconds(.264)
        wave = hiss(t, 120, 668)+.46*hiss(t, 714, 2370)
        play(.174*k,wave*np.sin(np.pi*t/.264)**3,.1-.022*k,.28*k)
    bank.add('wings',.71,.034)
    for i, note in enumerate((74,78,81,86)):
        score.chime(i*.106,note,.147-.018*i,(i-1.5)*.24)
        score.pluck(i*.106,note-12,.132,(1.5-i)*.21)
    bank.add('cheer',2.52,.045)
    air = Air(814)
    air.bell(0,62,.027,.24)
    score.mix[:len(air.audio)] += air.audio
    bank.add('bell',6.5,.034)
    air = Air(712)
    air.owl(0,-.17)
    score.mix[:len(air.audio)] += air.audio
    bank.add('pip',3.04,.034)


def loop_noise(n, lo, hi):
    """Use equal-power fades within one period for steady wind and water."""
    wave = hiss(seconds(n+.5), lo, hi)
    count = RATE//2
    ramp = np.arange(count)*np.pi/(2*count)
    wave[:count] = wave[:count]*np.sin(ramp) + wave[-count:]*np.cos(ramp)
    return wave[:-count]


def elements(bank):
    for pan in (-.79,.79):
        play(0,loop_noise(6,87,312)+.68*loop_noise(6,1041,4240),.061,pan)
    for _ in range(101):
        t = seconds(.092)
        envelope = (1-np.exp(-1441*t))*np.exp(-rng.uniform(78,241)*t)
        play(rng.uniform(.09,5.86),hiss(t,770,6570)*envelope,rng.uniform(.11,.38),rng.uniform(-.68,.7))
    bank.add('fire',6,.029,loop=True)
    for pan in (-.72,.72):
        play(0,loop_noise(5,311,738)+.89*loop_noise(5,1510,6620),.059,pan)
    for _ in range(280):
        t = seconds(.094)
        f = rng.uniform(420,1980)
        wave = np.sin(TAU*f*(t+2.3*t*t)) * np.exp(-81*t)
        play(rng.uniform(.1,4.89),wave*(1-np.exp(-1410*t)),.17,rng.uniform(-.94,.94))
    bank.add('water',5,.025,loop=True)


if __name__ == '__main__':
    bank = Bank()
    meadow(bank)
    courtyard(bank)
    elements(bank)
    bank.write()
