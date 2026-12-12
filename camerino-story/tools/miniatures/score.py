"""A little waltz for the festival film, synthesised locally without samples.

Usage: python score.py renders/score.wav   (NumPy and SciPy)
Four bars of 3/4 at 120 beats per minute give one six-second chapter.
"""
from pathlib import Path
import sys
import numpy as np
from scipy import signal
from scipy.io import wavfile

from films import FPS, LEAVES

RATE = 48000
PI = np.pi
TAU = np.pi*2
rng = np.random.default_rng(815)
mix = np.zeros((RATE*36,2))


def play(when, mono, gain, pan=0):
    start = int(when*RATE)
    length = min(len(mono),len(mix)-start)
    if length <= 0:
        return
    angle = (pan+1)*PI/4
    gains = np.column_stack((np.cos(angle),np.sin(angle)))
    mix[start:start+length] += (gain*mono[:length])[:,None]*gains[:length]


def seconds(n):
    return np.arange(round(n*RATE))/RATE


def pitch(note):
    return 440*2**((note-69)/12)


def hiss(t, lo, hi):
    filtered = signal.butter(2,[lo,hi],'bandpass',output='sos',fs=RATE)
    noise = signal.sosfilt(filtered,rng.standard_normal(len(t)))
    return noise/np.std(noise)


def pluck(at, note, volume, pan):
    """Two strings of a course with individual tuning, decay and pick noise."""
    t = seconds(1.64)
    freq = pitch(note)
    envelope = (1-np.exp(-t*778))*np.minimum(1,(1.64-t)*15)
    point = rng.uniform(.16,.27)
    for detune,position in [(-.002,pan-.13),(.002,pan+.13)]:
        phase = TAU*freq*(1+detune)*t
        wave = np.zeros(len(t))
        for n in range(1,12):
            fall = np.exp(-t*(3.7+.51*n+freq/985))
            wave += np.sin(phase*n*(1+.000036*n*n))*np.sin(PI*n*point)*fall/(n**1.36)
        wave += .124*hiss(t,920,5400)*np.exp(-t*144)
        play(at+rng.uniform(0,.009),wave*envelope,volume*.76,position)


def chime(at,note,volume,pan=0):
    """A felt mallet with short, inharmonic upper partials."""
    t = seconds(2.4)
    freq = pitch(note)
    wave = sum(amp*np.sin(TAU*freq*n*t)*np.exp(-t*fall) for n,amp,fall in [
        (1,1,2.7),(2.003,.14,4),(2.74,.224,8),(4.07,.098,13),(6.129,.052,22)])
    play(at,wave*(1-np.exp(-t*390))*np.minimum(1,(2.4-t)*10),volume,pan)


def bows(at,note,duration,volume,pan):
    """Small ensemble. Individual players swell into a quiet, shared note."""
    t = seconds(duration+.38)
    wave = np.zeros_like(t)
    for detune in (-.0031,.001,.004):
        vibrato = .0025*np.sin(TAU*rng.uniform(4.1,5.1)*t+rng.uniform(0,TAU))
        phase = np.cumsum(TAU*pitch(note)*(1+detune+vibrato)/RATE)
        phase += rng.uniform(0,TAU)
        for k in range(1,8):
            wave += np.sin(k*phase)*.34/(k**1.62)
    gain = np.sin(PI*np.clip(t/.35,0,1)/2)**2*np.cos(PI*np.clip((t-duration)/.38,0,1)/2)**2
    play(at,wave*gain,volume,pan)


def drum(at,volume,pan,rim=False):
    t = seconds(.72)
    pitch_drop = 4.3*(1-np.exp(-72*t))
    root = 183 if rim else 101
    wave = np.sin(TAU*(root*t+pitch_drop*.216))*np.exp(-13*t)
    wave += .51*np.sin(TAU*root*1.52*t)*np.exp(-24*t)
    wave += (.44 if rim else .18)*hiss(t,700,5350)*np.exp(-25*t)
    play(at,wave*(1-np.exp(-t*960)),volume,pan)


# A recurring opening call, its minor variation for the vigil, a passing
# answer in the procession and a final quiet statement from the library.
CHORDS = {
    'D': (38, 57,62,66), 'G': (43,55,59,62), 'A': (45,57,61,64),
    'Bm': (35,54,59,62), 'Em': (40,55,59,64), 'F#m': (42,54,57,61),
    'D/F#': (42,57,62,66), 'Asus': (45,57,62,64),
}
HARMONY = ('D G Bm A  Bm F#m G A  D D/F# G A  Bm G Em A  D G A D  Bm G Asus D').split()
# A rest lets the previous note ring out. Each slot is an eighth note.
TUNE = [
    [69,74,78,0,76,74], [71,0,74,0,0,69], [66,69,71,0,74,0], [73,0,69,0,0,0],
    [0,0,66,0,71,0], [69,0,0,0,66,0], [67,0,71,0,74,0], [76,0,73,0,69,0],
    [74,0,78,76,74,69], [73,74,78,0,81,0], [79,0,78,76,74,71], [73,0,76,0,81,0],
    [78,74,71,74,78,81], [79,78,74,71,74,79], [76,71,67,71,76,79], [81,0,76,73,69,73],
    [74,0,78,0,81,0], [83,0,81,79,78,74], [76,0,81,0,73,0], [74,0,0,0,0,0],
    [0,0,66,0,69,71], [67,0,71,0,74,0], [76,0,74,0,69,0], [74,0,0,0,0,0],
]


def music():
    for bar,notes in enumerate(TUNE):
        at = 1.5*bar
        act = bar//4
        strength = [1,.68,.92,1.,1.05,.72][act]
        bass,*tones = CHORDS[HARMONY[bar]]
        bows(at,bass,1.22,.13*strength,-.08)
        pluck(at,bass+12,.136*strength,-.16)
        for j,tone in enumerate(tones):
            bows(at+j*.013,tone,1.31,.064*strength,j*.48-.51)
        for i,k in enumerate([0,2,1,2,0,1]):
            if (act == 1 and i%2) or (bar==23 and i>1):
                continue
            pluck(at+i*.25,tones[k],(.072 if i%2 else .095)*strength,-.4)
        for i,note in enumerate(notes):
            if not note:
                continue
            when = at+i*.25+rng.uniform(0,.012)
            volume = (.181 if i%2 == 0 else .153)*strength*rng.uniform(.92,1.05)
            pluck(when,note,volume,.24)
            if act in (0,4,5) or i in (0,4):
                chime(when+.017,note,volume*.37,.1)
        if act in (1,2,3,4):
            for i in range(3):
                if act == 4 and i:
                    continue
                drum(at+.5*i,.197 if not i else .135,(i-1)*.34,i==1)
                if act in (2,3) and i != 1:
                    drum(at+.5*i+.245,.057,.33,True)
            if bar in (7,15):
                for i in range(5):
                    drum(at+1.178+.062*i,.034+.014*i,(-1)**i*.26,True)
    chime(4.64,86,.034,-.4)
    chime(24,86,.052,.25)
    chime(34.56,81,.034,-.16)
    chime(34.74,86,.028,.16)


def foley():
    """Layer quiet natural sounds a few decibels behind the lead instrument."""
    # A couple of brief spring calls over rustling leaves.
    for start,pan in ((.09,-.54),(3.96,.6)):
        t = seconds(1.94)
        play(start,hiss(t,1250,5250)*np.sin(PI*t/1.94)**2,.004,pan)
        for k in range(3):
            t = seconds(.152)
            hz = 1760+150*k+610*np.sin(t*23)-318*np.cos(t*42)
            wave = np.sin(TAU*np.cumsum(hz)/RATE)*np.sin(PI*t/.152)**2
            play(start+.17+k*.193,wave,.016,pan)
    # Logs settling and occasional pops from the fire.
    t = seconds(6.32)
    fire = .006*hiss(t,70,263)+.004*hiss(t,1090,4400)
    play(5.83,fire*np.sin(PI*t/6.32)**.34,1,.28)
    for _ in range(108):
        t = seconds(.079)
        env = (1-np.exp(-1600*t))*np.exp(-rng.uniform(72,265)*t)
        play(6+rng.uniform(0,5.87),hiss(t,750,6100)*env,rng.uniform(.012,.036),rng.uniform(-.6,.6))
    # Three runners moving at nine cycles per shot. Offset the contacts to
    # match the different phases in chapters.corsa().
    for j in (-1,0,1):
        for beat in range(18):
            when = ((8*beat-5*j)%144)/24
            t = seconds(.184)
            sound = hiss(t,96,274)*np.exp(-30*t)+.64*hiss(t,660,2760)*np.exp(-65*t)
            sound *= 1-np.exp(-t*990)
            play(18+when,sound,.061-.022*when/6,j*.435)
    # Sparkle on the three leaps, then a short rustle as the book opens.
    for t0 in (24,26,28):
        for n,note in enumerate([86,90,93]):
            chime(t0+.073*n,note,.021,(n-1)*.44)
    # Centre the rustle on the apex of each curl. Move the sound from the
    # right page to the left on the way out and back as the leaves return.
    for middle in sorted((p[j]+p[j+1])*.5 for p in LEAVES for j in (0,2)):
        start = 30+middle/FPS-.263
        t = seconds(.526)
        level = .87*np.sin(PI*t/.526)**3+.26*np.sin(PI*t/.526)**.8
        wave = .59*hiss(t,360,1950)+.41*hiss(t,2150,7990)
        pan = (.5-t/.526)*(.92 if middle<72 else -.92)
        play(start,wave*level,.022,pan)


def master(path,gain_db=0):
    # A short stereo room response and a very gentle high-pass below the bass.
    t = seconds(1.72)
    track = mix.copy()
    for channel in (0,1):
        room = hiss(t,140,5690)*np.exp(-4.83*t)*(1-np.exp(-53*t))
        room[:1152] = 0
        room /= np.linalg.norm(room)
        track[:,channel] += .208*signal.fftconvolve(mix.mean(axis=1),room)[:len(track)]
    track = signal.sosfilt(signal.butter(2,42,'highpass',fs=RATE,output='sos'),track,axis=0)
    track[:480] *= np.linspace(0,1,480)[:,None]
    track[-RATE:] *= np.cos(np.linspace(0,PI/2,RATE))[:,None]**2
    track = .59*np.tanh(track*1.39/np.max(np.abs(track)))
    track *= 10**(gain_db/20)
    wavfile.write(str(path),RATE,(track*32767).astype('<i2'))


if __name__ == '__main__':
    music()
    foley()
    master(Path(sys.argv[1]))
