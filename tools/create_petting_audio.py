"""Original synthesized purrs; standard library only, no recordings or services."""
from array import array
import hashlib
import json
import math
from pathlib import Path
import random
import wave

ROOT=Path(__file__).resolve().parents[1]
OUT=ROOT/'assets/audio/v6'
RATE=22050


def main():
    (OUT/'sfx').mkdir(parents=True,exist_ok=True)
    files=[]
    for variant in range(3):
        rng=random.Random(871+variant)
        seconds=1.25+variant*.08
        track=[];phase=low=warm=0.
        for i in range(round(seconds*RATE)):
            t=i/RATE
            phase+=math.tau*(25+variant*1.5+1.8*math.sin(math.tau*1.7*t))/RATE
            pulse=(.5+.5*math.sin(phase))**2
            low+=.10*(rng.uniform(-1,1)-low)
            warm+=.025*(low-warm)
            rumble=(math.sin(phase*3)+.42*math.sin(phase*5)+.22*math.sin(phase*7))
            breath=.68+.32*math.sin(math.pi*t/seconds)**2
            envelope=min(1.,t/.09)*min(1.,(seconds-t)/.22)
            envelope=max(0.,envelope)**2
            track.append(envelope*breath*(.30*rumble*(.4+.6*pulse)+2.2*low*pulse+.8*warm))
        peak=max(abs(x) for x in track)
        samples=array('h',(round(x/peak*.38*32767) for x in track))
        samples[0]=samples[-1]=0
        name='pet'+(f'_{variant+1}' if variant else '')+'.wav'
        path=OUT/'sfx'/name
        with wave.open(str(path),'wb') as stream:
            stream.setparams((1,2,RATE,0,'NONE','not compressed'))
            stream.writeframes(samples.tobytes())
        files.append(dict(file='sfx/'+name,seconds=len(samples)/RATE,
                          peak=max(abs(x) for x in samples)/32768,
                          rms=math.sqrt(sum(x*x for x in samples)/len(samples))/32768,
                          sha256=hashlib.sha256(path.read_bytes()).hexdigest()))
    (OUT/'manifest.json').write_text(json.dumps(dict(
        generator='Original local Python synthesis: irregular low vocal pulses and filtered breath noise',
        source='No third-party samples, AI service, API, or paid tools',files=files),indent=2)+'\n',encoding='utf-8')
    print('Created three original purr variants in assets/audio/v6/sfx')


if __name__=='__main__':main()
