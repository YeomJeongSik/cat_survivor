"""Short original impact cues, synthesized locally without downloads or services."""
from array import array
import hashlib
import json
import math
from pathlib import Path
import random
import wave

ROOT=Path(__file__).resolve().parents[1]
OUT=ROOT/'assets/audio/combat_hits_v1'
RATE=22050


def main():
    OUT.mkdir(parents=True,exist_ok=True)
    files=[]
    for name in ('hurt','enemy_hit'):
        for index in range(3):
            player=name=='hurt'
            rng=random.Random((721 if player else 921)+index)
            seconds=(.28 if player else .17)+index*.008
            samples=[];low=phase=0.
            for i in range(round(seconds*RATE)):
                t=i/RATE
                low+=(.18 if player else .36)*(rng.uniform(-1,1)-low)
                frequency=(115 if player else 210)*(1+.04*index)*math.exp(-t*9)
                phase+=math.tau*frequency/RATE
                body=math.sin(phase)*math.exp(-t*(19 if player else 35))
                impact=low*math.exp(-t*(32 if player else 55))
                grit=rng.uniform(-1,1)*math.exp(-t*160)*(.16 if player else .3)
                envelope=min(1.,t/.0025)*min(1.,(seconds-t)/.025)
                samples.append((.65*body+.8*impact+grit)*envelope)
            peak=max(abs(x) for x in samples)
            pcm=array('h',(round(x/peak*(.5 if player else .42)*32767) for x in samples))
            pcm[0]=pcm[-1]=0
            filename=name+(f'_{index+1}' if index else '')+'.wav'
            path=OUT/filename
            with wave.open(str(path),'wb') as stream:
                stream.setparams((1,2,RATE,0,'NONE','not compressed'));stream.writeframes(pcm.tobytes())
            files.append(dict(file=filename,seconds=len(pcm)/RATE,
                              peak=max(abs(x) for x in pcm)/32768,
                              rms=math.sqrt(sum(x*x for x in pcm)/len(pcm))/32768,
                              sha256=hashlib.sha256(path.read_bytes()).hexdigest()))
    (OUT/'manifest.json').write_text(json.dumps(dict(
        generator='Local original synthesis: low body thud for player, short dry impact for enemy',
        license='Original project audio; no third-party recordings or paid services',files=files),indent=2)+'\n',encoding='utf-8')
    print('Created six impact cues in assets/audio/combat_hits_v1')


if __name__=='__main__':main()
