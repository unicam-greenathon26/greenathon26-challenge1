"""Original 30-second stereo soundscapes for the three painted skies.

Use NumPy, SciPy and FFmpeg. Every voice is synthesized, including the birds.
The output wraps around the loop point before applying the outdoor reflections.
"""
from pathlib import Path
import subprocess

import numpy as np
from scipy import signal
from scipy.io import wavfile

HERE = Path(__file__).resolve().parent
SR = 48000
T = 30
N = SR*T
TAU = np.pi*2


def seconds(duration):
    return np.arange(round(duration*SR))/SR


class Air:
    def __init__(self, seed):
        self.rng = np.random.default_rng(seed)
        self.audio = np.zeros((N, 2))

    def noise(self, time, low, high):
        band = signal.butter(2, (low, high), btype='bandpass', fs=SR, output='sos')
        a = signal.sosfilt(band, self.rng.standard_normal(len(time)))
        return a/np.std(a)

    def mix(self, start, wave, pan, level):
        # Split audio crossing the end of the buffer back to sample zero.
        pos = round(start*SR) % N
        split = min(len(wave), N-pos)
        gains = np.sqrt([.5-.5*pan, .5+.5*pan])*level
        self.audio[pos:pos+split] += wave[:split, None]*gains
        if split < len(wave):
            self.audio[:len(wave)-split] += wave[split:, None]*gains

    def breeze(self):
        for j, pan in enumerate((-.86, .86, 0)):
            time = seconds(T+1)
            phase = TAU*time/T
            leaves = self.noise(time, 710, 3840)
            wind = self.noise(time, 109, 342)
            swell = np.sin(2*phase+2.31*j)+np.sin(5*phase+j)+.48*np.sin(11*phase-.73*j)
            wave = wind*(.61+.106*swell)+leaves*(.364+.109*swell+.029*np.sin(33*phase+5*j))
            x = np.arange(SR)*np.pi/(2*SR)
            wave[:SR] = wave[:SR]*np.sin(x) + wave[N:]*np.cos(x)
            self.mix(0, wave[:N], pan, .011)
        for _ in range(54):
            t = seconds(self.rng.uniform(.09, .43))
            wave = self.noise(t, 1540, 5910)*np.sin(np.pi*t/(t[-1]+1/SR))**3
            self.mix(self.rng.uniform(0, T), wave, self.rng.uniform(-.94, .94), .003)

    def bell(self, start, note, level, pan):
        # The hum below the strike note and minor third above it give the
        # characteristic bell colour. Slightly split modes create a slow beat.
        t = seconds(10)
        freq = 440*2**((note-69)/12)
        signal_sum = np.zeros_like(t)
        for factor, amp, fall in [
            (.501, .68, .47), (1, 1, .59), (1.191, .44, .68), (1.498, .24, .93),
            (2.002, .644, 1.15), (2.514, .178, 1.44), (2.741, .124, 1.44),
            (3.014, .21, 1.76), (3.982, .063, 1.85), (5.18, .046, 3.74),
        ]:
            angle = TAU*freq*factor*t
            pair = np.sin(angle)+.307*np.sin(angle+TAU*(.653+.16*factor)*t+.27)
            signal_sum += pair*amp*np.exp(-fall*t)
        soft = (1-np.exp(-58*t))*np.minimum(1, 10-t)
        clapper = .18*self.noise(t, 336, 1600)*np.exp(-54*t)
        self.mix(start, (signal_sum+clapper)*soft, pan, level)

    def reply(self, start, frequency, pan, level, count):
        for i in range(count):
            duration = self.rng.uniform(.086, .204)
            t = seconds(duration)
            x = t/duration
            curve = .23*np.sin(4*x-1.11)+.039*np.sin(16*x) + self.rng.uniform(-.1, .1)
            pitch = frequency*(1+curve)+self.rng.uniform(-520, 380)*x
            angle = TAU*np.cumsum(pitch)/SR
            air = self.noise(t, frequency*.69, frequency*1.6)
            call = np.sin(angle)+.058*np.sin(2*angle)+.025*air
            self.mix(start, call*np.sin(np.pi*x)**1.72, pan, level*self.rng.uniform(.43, 1))
            start += duration+self.rng.uniform(.018, .125)

    def crickets(self, start, length, pan, level):
        freq = self.rng.uniform(3210, 4080)
        end = start+length
        while start < end:
            t = seconds(self.rng.uniform(.172, .244))
            angle = TAU*(freq+self.rng.uniform(-34, 34))*t
            pulses = (.5+.5*np.cos(TAU*t*23))**1.83
            noise = self.noise(t, freq-308, freq+504)
            wave = (np.sin(angle)+.086*noise)*pulses*np.sin(np.pi*t/t[-1])**2
            self.mix(start, wave, pan, level*self.rng.uniform(.43,1))
            start += self.rng.uniform(.398, .496)

    def owl(self, start, pan):
        for shift, length, frequency, volume in [(0, .54, 396, .018), (1.545, .18, 482, .012),
                                                 (1.85, .91, 443, .016)]:
            t = seconds(length)
            x = t/length
            f = frequency*(1-.218*np.exp(-18*x)-.117*x+.012*np.sin(TAU*19*t))
            phase = TAU*np.cumsum(f)/SR
            wave = np.sin(phase)+.102*np.sin(2*phase)+.08*self.noise(t, 290, 650)
            self.mix(start+shift, wave*np.sin(np.pi*x)**1.312, pan, volume)

    def export(self, name):
        # Circular convolution preserves tails across the loop boundary.
        mono = self.audio.mean(axis=1)
        for channel in (0, 1):
            t = seconds(2.9)
            ir = self.noise(t, 150, 4900)*np.exp(-2.817*t)
            ir[:2208] = 0
            echo = signal.fftconvolve(mono, ir/np.linalg.norm(ir))
            echo[:len(echo)-N] += echo[N:]
            self.audio[:, channel] += .477*echo[:N]
        track = self.audio*.029/np.sqrt(np.mean(self.audio**2))
        assert np.max(np.abs(track)) < .88
        source = HERE/'renders'/(name+'.wav')
        source.parent.mkdir(parents=True, exist_ok=True)
        wavfile.write(source, SR, np.round(track*32767).astype('<i2'))
        dest = HERE.parents[1]/'frontend/public/panorama'/(name+'.mp3')
        dest.parent.mkdir(parents=True, exist_ok=True)
        subprocess.run(['ffmpeg', '-v', 'error', '-y', '-i', str(source), '-c:a',
                        'libmp3lame', '-b:a', '96k', '-ar', str(SR), str(dest)], check=True)


def compose():
    dawn = Air(326)
    dawn.breeze()
    for i, t in enumerate((.31, 2.73, 4.52, 7.93, 11.47, 14.2, 17.635, 18.782, 23.62, 26.53, 29.37)):
        dawn.reply(t, (1727, 2531, 2210)[i%3], .71*np.sin(1.38*i-1), .047, 2+i%4)
    dawn.bell(8.7, 62, .036, .17)
    dawn.bell(11, 62, .031, .17)
    dawn.export('day')

    dusk = Air(774)
    dusk.breeze()
    dusk.reply(.39, 1741, -.56, .046, 3)
    dusk.reply(14.36, 1612, .47, .029, 4)
    dusk.reply(23.04, 1893, -.35, .038, 3)
    for t, note, level, pan in [(1.74, 57, .057, .23), (4.72, 57, .046, .23),
                                (6.91, 62, .024, -.36), (20.226, 57, .037, .23)]:
        dusk.bell(t, note, level, pan)
    dusk.crickets(9.63, 5.13, .701, .011)
    dusk.crickets(24.68, 3.71, -.604, .012)
    dusk.export('sunset')

    night = Air(632)
    night.breeze()
    night.crickets(.38, 15, -.63, .028)
    night.crickets(5.52, 9.68, .27, .017)
    night.crickets(18.813, 9.238, .62, .022)
    night.crickets(21.22, 7.73, -.52, .018)
    night.owl(1.61, .471)
    night.owl(17.37, -.38)
    night.bell(10.731, 50, .031, .11)
    night.export('night')


if __name__ == '__main__':
    compose()
