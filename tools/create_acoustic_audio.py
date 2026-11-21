"""Render original acoustic scores with verified, portable FluidSynth; game needs only WAVs."""
from array import array
import ctypes as C
import hashlib
import json
import math
import os
from pathlib import Path
import random
import sys
import wave

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
from game.audio import CHANNELS, GACHA_SOUNDS

RATE=22050
OUT=ROOT/'assets/audio/v3'
TOOLS=ROOT/'output/audio_tools'


class Instruments:
    def __init__(self,reverb):
        binary=next((TOOLS/'fluidsynth').rglob('libfluidsynth-3.dll'))
        self.directory=os.add_dll_directory(str(binary.parent))
        self.dll=C.CDLL(str(binary))
        signatures={
            'new_fluid_settings':(C.c_void_p,[]),
            'fluid_settings_setnum':(C.c_int,[C.c_void_p,C.c_char_p,C.c_double]),
            'fluid_settings_setint':(C.c_int,[C.c_void_p,C.c_char_p,C.c_int]),
            'new_fluid_synth':(C.c_void_p,[C.c_void_p]),
            'fluid_synth_sfload':(C.c_int,[C.c_void_p,C.c_char_p,C.c_int]),
            'fluid_synth_program_change':(C.c_int,[C.c_void_p,C.c_int,C.c_int]),
            'fluid_synth_cc':(C.c_int,[C.c_void_p,C.c_int,C.c_int,C.c_int]),
            'fluid_synth_noteon':(C.c_int,[C.c_void_p,C.c_int,C.c_int,C.c_int]),
            'fluid_synth_noteoff':(C.c_int,[C.c_void_p,C.c_int,C.c_int]),
            'fluid_synth_all_sounds_off':(C.c_int,[C.c_void_p,C.c_int]),
            'fluid_synth_write_float':(C.c_int,[C.c_void_p,C.c_int,C.c_void_p,C.c_int,C.c_int,C.c_void_p,C.c_int,C.c_int]),
            'delete_fluid_synth':(None,[C.c_void_p]),
            'delete_fluid_settings':(None,[C.c_void_p]),
        }
        for name,(result,args) in signatures.items():
            fn=getattr(self.dll,name);fn.restype=result;fn.argtypes=args
        self.settings=self.dll.new_fluid_settings()
        self.dll.fluid_settings_setnum(self.settings,b'synth.sample-rate',RATE)
        self.dll.fluid_settings_setnum(self.settings,b'synth.gain',.6)
        self.dll.fluid_settings_setnum(self.settings,b'synth.reverb.level',.12)
        self.dll.fluid_settings_setint(self.settings,b'synth.reverb.active',int(reverb))
        self.dll.fluid_settings_setint(self.settings,b'synth.chorus.active',0)
        self.synth=self.dll.new_fluid_synth(self.settings)
        # FluidSynth on Windows uses narrow paths; chdir avoids the Korean workspace path.
        previous=Path.cwd()
        try:
            os.chdir(TOOLS)
            assert self.dll.fluid_synth_sfload(self.synth,b'GeneralUser-GS.sf2',1)>=0
        finally:os.chdir(previous)

    def render(self,notes,seconds,programs):
        for channel in range(16):self.dll.fluid_synth_all_sounds_off(self.synth,channel)
        for channel,program in programs.items():
            self.dll.fluid_synth_program_change(self.synth,channel,program)
            self.dll.fluid_synth_cc(self.synth,channel,10,(52,76,64,64)[channel%4])
        events=[]
        for start,duration,channel,note,velocity in notes:
            events.extend(((max(0,round(start*RATE)),1,channel,note,velocity),
                           (max(0,round((start+duration)*RATE)),0,channel,note,0)))
        events.sort()
        length=round(seconds*RATE);position=index=0
        left=(C.c_float*512)();right=(C.c_float*512)();track=array('f')
        while position<length:
            while index<len(events) and events[index][0]<=position:
                _,on,channel,note,velocity=events[index]
                if on:self.dll.fluid_synth_noteon(self.synth,channel,note,velocity)
                else:self.dll.fluid_synth_noteoff(self.synth,channel,note)
                index+=1
            stop=min(length,position+512,events[index][0] if index<len(events) else length)
            count=stop-position
            assert count>0
            self.dll.fluid_synth_write_float(self.synth,count,left,0,1,right,0,1)
            track.extend((left[i]+right[i])*.5 for i in range(count));position=stop
        return track

    def close(self):
        self.dll.delete_fluid_synth(self.synth);self.dll.delete_fluid_settings(self.settings)
        self.directory.close()


def write(name,track,peak_limit=.55,rms_limit=.12):
    peak=max(map(abs,track)) or 1
    rms=math.sqrt(sum(v*v for v in track)/len(track)) or 1
    gain=min(peak_limit/peak,rms_limit/rms)
    pcm=array('h',(round(max(-.95,min(.95,v*gain))*32767) for v in track))
    # Five milliseconds at the loop seam remove clicks without an audible pause.
    fade=min(110,len(pcm)//4)
    for i in range(fade):
        scale=.5-.5*math.cos(math.pi*i/fade)
        pcm[i]=round(pcm[i]*scale);pcm[-1-i]=round(pcm[-1-i]*scale)
    path=OUT/name;path.parent.mkdir(parents=True,exist_ok=True)
    with wave.open(str(path),'wb') as stream:
        stream.setparams((1,2,RATE,0,'NONE','not compressed'));stream.writeframes(pcm.tobytes())
    return dict(file=name,seconds=round(len(pcm)/RATE,3),peak=max(map(abs,pcm))/32767,
                rms=math.sqrt(sum(v*v for v in pcm)/len(pcm))/32767,
                sha256=hashlib.sha256(path.read_bytes()).hexdigest())


def score(tempo,bars,energy,seed):
    rng=random.Random(seed);beat=60/tempo;notes=[]
    chords=((50,57,61,64,66),(47,54,57,61,66),(43,50,54,57,62),
            (45,52,55,59,66),(42,49,52,57,61),(40,47,50,54,59))
    harmony=(0,1,2,3,0,4,2,3,5,4,2,3,1,2,3,0)
    theme=((78,81,76),(74,73),(71,74,78),(76,73),
           (78,85,83),(81,78),(79,78,74),(76,73),
           (76,78,83),(81,78),(79,74,71),(73,76),
           (78,76,73),(74,78),(76,73,69),(74,))
    def add(at,duration,channel,note,velocity):
        notes.append((max(0,at+rng.uniform(-.014,.014))*beat,duration*beat,channel,note,
                      max(1,min(110,velocity+rng.randint(-5,5)))))
    for repeat in range(2):
        for bar in range(bars):
            start=(repeat*bars+bar)*4;chord=chords[harmony[bar%16]]
            for j,note in enumerate(chord[1:4]):add(start+.025*j,2.7,0,note,43 if not energy else 50)
            for j,timing in enumerate((.5,1.75,3.0) if not energy else (0,.75,1.5,2.5,3.25)):
                add(start+timing,.95 if not energy else .5,1,chord[1+j%4],48 if not energy else 61)
            add(start,3.5 if not energy else 1.6,2,chord[0]-12,49 if not energy else 65)
            if energy:add(start+2,1.3,2,chord[0],55)
            melody=theme[bar%16]
            for j,note in enumerate(melody):
                add(start+.25+j*(1 if len(melody)==3 else 1.5),.85 if energy else 1.2,0,note,63 if energy else 58)
            if energy:
                for tick in range(4):
                    add(start+tick,.08,9,36 if tick%2==0 else 37,39 if tick%2==0 else 28)
                    add(start+tick+.5,.045,9,42,20)
    return notes,bars*4*beat


def rustle(track,gain,seed,frequency=1400):
    rng=random.Random(seed);low=0.;coefficient=1-math.exp(-math.tau*frequency/RATE)
    for i in range(len(track)):
        u=i/len(track);low+=coefficient*(rng.uniform(-1,1)-low)
        envelope=math.sin(math.pi*u)**1.5*math.exp(-2*u)
        track[i]+=low*gain*envelope


def main():
    OUT.mkdir(parents=True,exist_ok=True);files=[]
    instrument=Instruments(True)
    try:
        for name,title,tempo,bars,energy,seed in (
            ('campus_stroll','벤치에 남은 햇볕',78,16,False,73),
            ('jelly_rush','수업 끝난 뒤의 발걸음',108,24,True,91),
            ('sunset_record','주머니 속 낙엽',70,12,False,32)):
            notes,seconds=score(tempo,bars,energy,seed)
            (OUT/(name+'.score.json')).write_text(json.dumps(dict(title=title,tempo=tempo,notes=notes),ensure_ascii=False),encoding='utf-8')
            track=instrument.render(notes,seconds*2,{0:0,1:24,2:43,9:40})
            track=track[round(seconds*RATE):round(2*seconds*RATE)]
            entry=write('bgm/'+name+'.wav',track,.46,.075);entry['title']=title;files.append(entry)
            print('Rendered BGM:',name,round(seconds,2),flush=True)
    finally:instrument.close()
    instrument=Instruments(False)
    try:
        specs={
            'click':(.08,115,72,.025,55), 'pickup':(.18,108,69,.06,49),
            'empty':(.10,115,52,.035,40),'no_target':(.10,115,57,.035,34),
            'countdown':(.12,115,64,.045,53),'land':(.12,116,43,.04,47),
            'enemy_hit':(.14,115,55,.035,66),'enemy_death':(.24,116,48,.06,53),
            'hurt':(.23,116,42,.07,65),'cat_death':(.65,24,50,.35,49),
            'heal':(.65,24,62,.25,46),'unlock':(.8,24,66,.4,48),
            'clear':(1.2,0,62,.7,54),'magpie_attack':(.35,123,76,.1,66),
            'squirrel_attack':(.23,115,84,.025,52),
        }
        variants={'shot','enemy_hit','land','pickup','click'}
        for name in CHANNELS:
            if name in GACHA_SOUNDS:continue
            for variant in range(3 if name in variants else 1):
                duration,program,note,length,velocity=specs.get(name,(.24,115,58,.015,1))
                offset=variant-1 if name in variants else 0
                notes=[] if name in ('shot','dash','jump','snake_attack','bee_attack','siren') else [(0,length,0,note+offset,velocity)]
                if name in ('heal','unlock','clear'):
                    notes.extend((.025*j,length,0,note+interval,velocity-8) for j,interval in enumerate((4,7),1))
                track=instrument.render(notes,duration,{0:program})
                if name in ('shot','dash','jump','snake_attack','bee_attack','siren','hurt','enemy_hit','enemy_death','land'):
                    rustle(track,.45 if name in ('shot','dash','snake_attack') else .18,113+variant*19+len(name),
                           1800 if name in ('shot','snake_attack') else 850)
                if name=='bee_attack':
                    for i in range(len(track)):
                        t=i/RATE;track[i]+=.06*math.sin(math.tau*175*t)*(1+.3*math.sin(math.tau*43*t))*math.sin(math.pi*i/len(track))
                suffix='' if variant==0 else f'_{variant+1}'
                files.append(write(f'sfx/{name}{suffix}.wav',track,.40 if name in ('click','pickup','land') else .58,
                                   .055 if name=='shot' else .10))
    finally:instrument.close()
    manifest=dict(generator='Original score rendered locally by FluidSynth 2.6.2 with GeneralUser GS 2.0.3',
                  style='Nylon guitar, soft piano, upright bass, brushed percussion; woody and cloth-like SFX; no square-wave melody or jackpot arpeggios',
                  soundfont_source='https://github.com/mrbumpy409/GeneralUser-GS',
                  license='Original project compositions; GeneralUser GS license permits rendered music, including commercial use',
                  files=files)
    (OUT/'manifest.json').write_text(json.dumps(manifest,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
    (OUT/'GeneralUser-GS-LICENSE.txt').write_bytes((TOOLS/'GeneralUser-GS-LICENSE.txt').read_bytes())
    print('ACOUSTIC AUDIO PASS:',len(files),'WAV files; original audio preserved',flush=True)


if __name__=='__main__':main()
