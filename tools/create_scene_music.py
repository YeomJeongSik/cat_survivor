"""Compose separate lobby/gameplay pieces; never rewrite the approved intro or SFX."""
import hashlib
import json
from pathlib import Path
import random
import create_acoustic_audio as audio

OUT=audio.ROOT/'assets/audio/v4'


def lobby_score():
    beat=60/88;bars=24;notes=[];rng=random.Random(417)
    chords=((41,52,57,60),(38,53,57,60),(46,53,57,62),
            (48,52,57,62),(45,52,55,60),(43,53,57,62))
    harmony=(0,1,2,3,0,4,5,3,1,4,2,3,5,2,3,0,0,4,2,5,1,2,3,0)
    themes=(((69,72,74),(72,69),(65,69,70),(67,64),
             (69,72),(71,72,69),(70,69,67),(67,64,65)),
            ((74,76,77),(76,72),(74,70,69),(72,67),
             (70,74,72),(69,65),(67,69,64),(65,)))
    def add(at,length,channel,note,velocity):
        notes.append((max(0,at+rng.uniform(-.018,.018))*beat,length*beat,channel,note,
                      velocity+rng.randint(-4,4)))
    for repeat in range(2):
        for bar in range(bars):
            start=(repeat*bars+bar)*3;chord=chords[harmony[bar]]
            add(start,2.65,2,chord[0],53)
            for tick in (1,2):
                for j,note in enumerate(chord[1:]):add(start+tick+j*.028,.65,1,note,35)
            phrase=themes[1 if 8<=bar<16 else 0][bar%8]
            for j,note in enumerate(phrase):
                add(start+.12+j*.83,1.05 if j==len(phrase)-1 else .7,0,note,63 if bar<16 else 58)
            if bar%4 in (1,3):add(start+2.55,.12,9,37,18)
    return notes,bars*3*beat,{0:24,1:0,2:43,9:40}


def play_score():
    beat=60/112;bars=24;notes=[];rng=random.Random(811)
    chords=((38,50,53,57,60),(46,53,57,62,65),(41,53,57,60,64),
            (48,52,55,60,64),(43,50,55,58,62),(45,52,55,61,64))
    harmony=(0,0,1,3,0,2,4,5,0,1,2,3,4,1,5,5,0,2,1,3,4,1,5,0)
    phrases=((62,65,69,67,65),(62,60,62,65),(65,69,74,72),(67,64,60,64),
             (69,67,65,62),(65,64,60,57),(67,70,69,67),(64,61,57,61))
    def add(at,length,channel,note,velocity):
        notes.append((max(0,at+rng.uniform(-.012,.012))*beat,length*beat,channel,note,
                      velocity+rng.randint(-4,4)))
    for repeat in range(2):
        for bar in range(bars):
            start=(repeat*bars+bar)*4;chord=chords[harmony[bar]]
            phrase=phrases[bar%8]
            for j,note in enumerate(phrase):
                add(start+(.15,.85,1.5,2.5,3.25)[j],.46 if j<len(phrase)-1 else .65,0,note,74 if bar%8<4 else 67)
            for timing in (.5,1.75,3.0):
                for j,note in enumerate(chord[2:4]):add(start+timing+j*.025,.42,1,note,46)
            for timing,note in ((0,chord[0]),(1.5,chord[0]+7),(2,chord[0]+12),(3.5,chord[0]+7)):
                add(start+timing,.38,2,note,65 if timing in (0,2) else 49)
            for tick in range(4):
                add(start+tick,.08,9,36 if tick%2==0 else 37,45 if tick%2==0 else 35)
                add(start+tick+.5,.055,9,42,23 if bar%4 else 28)
            if bar%8==7:
                add(start+3.5,.07,9,38,28);add(start+3.75,.07,9,38,20)
    return notes,bars*4*beat,{0:45,1:25,2:33,9:40}


def main():
    intro=audio.ROOT/'assets/audio/v3/bgm/campus_stroll.wav'
    before=hashlib.sha256(intro.read_bytes()).hexdigest()
    OUT.mkdir(parents=True,exist_ok=True);audio.OUT=OUT;files=[]
    for name,title,builder in (('lobby_afternoon','산책을 준비하는 오후',lobby_score),
                               ('campus_chase','운동장 한 바퀴',play_score)):
        notes,seconds,programs=builder()
        engine=audio.Instruments(True)
        try:track=engine.render(notes,seconds*2,programs)
        finally:engine.close()
        track=track[round(seconds*audio.RATE):round(seconds*audio.RATE*2)]
        entry=audio.write('bgm/'+name+'.wav',track,.46,.075)
        entry.update(title=title,scene='LOBBY' if name=='lobby_afternoon' else 'PLAY')
        files.append(entry)
        (OUT/(name+'.score.json')).write_text(json.dumps(dict(title=title,programs=programs,notes=notes),ensure_ascii=False),encoding='utf-8')
        print('Rendered',name,round(seconds,2),'seconds',flush=True)
    assert hashlib.sha256(intro.read_bytes()).hexdigest()==before,'Approved intro changed'
    manifest=dict(generator='Local FluidSynth 2.6.2 / GeneralUser GS 2.0.3; original compositions',
                  intro_sha256=before,intro_preserved=True,
                  styles=dict(LOBBY='88 BPM 3/4 nylon guitar waltz, soft piano and upright bass',
                              PLAY='112 BPM 4/4 pizzicato strings, steel guitar, finger bass, brushed percussion'),
                  files=files)
    (OUT/'manifest.json').write_text(json.dumps(manifest,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
    (OUT/'GeneralUser-GS-LICENSE.txt').write_bytes((audio.TOOLS/'GeneralUser-GS-LICENSE.txt').read_bytes())
    print('SCENE MUSIC PASS: two new pieces; approved intro and all v3 assets untouched',flush=True)


if __name__=='__main__':main()
