"""Pip over Camerino. Twenty bars in 6/8 for woodwind, plucked strings and bells."""
from pathlib import Path
import sys

import numpy as np

import score
from score import TAU, RATE, PI, rng, seconds, hiss, play, pitch, pluck, chime, bows, drum

CHORDS = {
    **score.CHORDS,
    'A/C#': (37,57,61,64),
    'G6': (43,55,59,64),
    'D9': (38,54,57,64),
}
# One character's four-bar tune, heard first as a rising call and finally
# in half-time as the feet come down. Slots are eighths, 0 ties, -1 rests.
CHANGES = 'D A/C# Bm G  Em F#m G A  D/F# G D9 A  Bm G6 Em A  D/F# G Asus D'.split()
CALL = [
    [69,74,78,0,0,-1], [76,0,73,69,0,-1], [71,74,78,81,0,78], [79,0,0,0,0,-1],
    [76,0,74,71,0,67], [69,0,73,78,0,-1], [74,76,79,83,0,81], [81,0,0,76,0,-1],
    [81,0,0,0,78,76], [79,0,74,71,0,69], [69,74,76,81,0,78], [76,0,73,69,0,-1],
    [71,74,78,83,81,78], [79,76,74,71,74,76], [79,76,74,71,74,79], [81,0,76,73,0,-1],
    [74,0,0,69,0,66], [67,0,0,71,0,74], [76,0,74,69,0,-1], [62,0,0,0,0,-1],
]


def flute(start,note,duration,level,pan):
    """Breath noise, a soft pitch attack and the onset of a slow vibrato."""
    t = seconds(duration+.083)
    onset = 1-np.exp(-53*t)
    release = np.minimum(1,np.maximum(0,(duration+.082-t)/.119))
    tremolo = np.sin(TAU*5.326*t+rng.uniform(-PI,PI))*(1-np.exp(-3.2*t))
    freq = pitch(note)*(1-.034*np.exp(-78*t)+.00372*tremolo)
    phase = TAU*np.cumsum(freq)/RATE
    air = .082*hiss(t,418,2373)*np.exp(-22*t)+.014*hiss(t,694,5310)
    harmonics = .164*np.sin(2*phase+.383)+.061*np.sin(3*phase)-.037*np.cos(4*phase)
    wave = np.sin(phase)+(.86+.14*tremolo)*harmonics+air
    play(start,wave*onset*release*(1+.047*tremolo),level,pan)


def ensemble():
    for i,notes in enumerate(CALL):
        at = i*1.5
        chapter = i//4
        bass,*tones = CHORDS[CHANGES[i]]
        accent = (.92,.823,.964,1.08,.72)[chapter]
        bows(at,bass,1.34,.174*accent,-.165)
        for k,tone in enumerate(tones):
            bows(at+k*.013,tone,1.362,.091*accent,.482*k-.44)
        pluck(at,bass+12,.132*accent,-.215)
        if i not in (0,19):
            for j,k in enumerate((0,1,2,1,2,0)):
                pluck(at+j*.25,tones[k],(.103 if j%3==0 else .069)*accent,-.432)
        for j,note in enumerate(notes):
            if note<1:
                continue
            offset = at+j*.25+rng.uniform(.004,.012)
            end = next((k for k in range(j+1,6) if notes[k]),6)
            strength = accent*(1.093 if j%3==0 else .936)
            pluck(offset,note,strength*(.162 if chapter==3 else .101),.391)
            if chapter!=3 or not j%3:
                flute(offset+.022,note,.25*(end-j)-.019,.063*strength,.116)
            if j==0 or i in (0,2,7,10,19):
                chime(offset+.036,note,.038*strength,-.089)
        if 2<=i<=16:
            drum(at,.137*accent,.198)
            drum(at+.751,.087*accent,-.335,True)
            if 12<=i<=15:
                for j in (2,4,5):
                    drum(at+j*.25,.052+(.059 if j==2 else 0),.21,True)
    chime(22.479,85,.036,.47)
    chime(22.585,88,.034,.15)
    chime(22.686,93,.028,-.24)
    chime(28.64,74,.069,-.08)
    chime(28.78,81,.033,.31)
