"""Pip over Camerino. Twenty bars in 6/8 for woodwind, plucked strings and bells."""
from pathlib import Path
import sys

import numpy as np

import score
from films import BAR, BELLS, FLIGHT, FPS, SHOT_FRAMES, drum_slots, strikes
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
        at = i*BAR/FPS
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
        for slot in drum_slots(i):
            hit = at+slot/FPS
            if slot==0:
                drum(hit,.137*accent,.198)
            elif slot==BAR//2:
                drum(hit+.001,.087*accent,-.335,True)
            else:
                drum(hit,.052+(.059 if slot==12 else 0),.21,True)
    chime(22.479,85,.036,.47)
    chime(22.585,88,.034,.15)
    chime(22.686,93,.028,-.24)
    chime(28.64,74,.069,-.08)
    chime(28.78,81,.033,.31)


def wings(start,duration,pan,gain):
    # The glides and downstrokes follow companion.animate()'s four-second cycle.
    t = seconds(duration)
    a = TAU*t/4
    stroke = np.sin(12*a+.46*np.sin(2*a))
    effort = 1-(.5+.5*np.cos(2*a-1.621))**6
    motion = effort*(np.maximum(0,stroke)**3+.264*np.maximum(0,-stroke)**3)
    pulse = np.clip(t*4,0,1)*np.clip((duration-t)*2.1,0,1)
    sound = hiss(t,105,647)+.46*hiss(t,1007,6116)
    play(start,sound*motion*pulse,gain,pan)


def location_sound():
    from ambience import Air

    landscape = Air(978)
    landscape.breeze()
    landscape.reply(.315,1948,-.52,.022,2)
    landscape.reply(4.529,1539,.65,.017,3)
    rooftops = FLIGHT.shots.index('rooftops')*SHOT_FRAMES/FPS
    for toll in BELLS:
        landscape.bell(rooftops+toll.at,toll.note,toll.level,toll.pan)
    landscape.crickets(24.314,5.044,.654,.008)
    landscape.crickets(25.735,3.376,-.653,.0064)
    score.mix += landscape.audio*.789
    wings(37/24,6-37/24,.174,.017)
    for start,length,pan,level in [(6,6,-.135,.018),(12,6,.067,.012),
                                   (18,6,.24,.013),(24,116/24,-.047,.017)]:
        wings(start,length,pan,level)
    # Light air movement underneath the glide. The sound opens up through
    # the courtyard, then gets louder again when the camera passes the roofs.
    for at,span,pan,level in [(2.076,1.71,-.07,.0085),(6.681,2.035,-.44,.012),
                               (10.3,1.724,.482,.007),(12.093,5.87,-.133,.013),
                               (18.152,2.517,.271,.0084),(23.73,2.478,-.177,.01)]:
        t = seconds(span)
        air = hiss(t,97,473)+.465*hiss(t,575,2090)
        play(at,air*np.sin(PI*t/span)**2,level,pan)
    # Match the stride phases, including the staggered outside runners.
    for side in (-1,0,1):
        for p in strikes(side):
            t = seconds(.219)
            step = hiss(t,108,311)*np.exp(-29*t)+.64*hiss(t,701,2346)*np.exp(-72*t)
            heard = .29+.71*np.clip(p-2.37,0,1)
            play(18+p,step*(1-np.exp(-926*t)),.044*heard,.456*side)
    # Water droplets, and two soft contacts with the book cover.
    t = seconds(6.118)
    water = hiss(t,412,1054)+hiss(t,2685,6791)
    play(23.862,water*np.sin(PI*t/6.118)**1.39,.00384,-.426)
    for _ in range(101):
        t = seconds(.118)
        bubble = TAU*rng.uniform(690,2540)*(t+1.236*t*t)
        wave = np.sin(bubble)*np.exp(-61*t)*(1-np.exp(-1236*t))
        play(rng.uniform(24.461,29.4),wave,rng.uniform(.005,.017),rng.uniform(-.7,.1))
    for delay,pan in [(0,-.061),(.035,.117)]:
        t = seconds(.114)
        play(24+116/24+delay,hiss(t,420,2033)*np.exp(-52*t),.046,pan)


if __name__ == '__main__':
    score.mix = np.zeros((RATE*30,2))
    ensemble()
    location_sound()
    # Match the measured loudness of the first film when switching reels.
    score.master(Path(sys.argv[1]),gain_db=-1.24)
