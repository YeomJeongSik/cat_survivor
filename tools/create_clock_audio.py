"""Generate an original quiet mechanical clock tick locally, with no sample downloads."""
from array import array
from pathlib import Path
import math
import random
import wave


def main():
    folder=Path(__file__).resolve().parents[1]/'assets/audio/time_skip_v1'
    folder.mkdir(parents=True,exist_ok=True)
    rate=22050
    rng=random.Random(90)
    samples=array('h')
    for i in range(round(.045*rate)):
        t=i/rate
        envelope=min(1.,t/.0015)*math.exp(-t*170)*min(1.,(.045-t)/.004)
        value=(.12*math.sin(math.tau*1800*t)+.06*math.sin(math.tau*3400*t)+.05*rng.uniform(-1,1))*envelope
        samples.append(round(value*32767))
    samples[0]=samples[-1]=0
    with wave.open(str(folder/'clock_tick.wav'),'wb') as stream:
        stream.setparams((1,2,rate,0,'NONE','not compressed'))
        stream.writeframes(samples.tobytes())
    print('Generated assets/audio/time_skip_v1/clock_tick.wav (original local synthesis)')


if __name__=='__main__':main()
