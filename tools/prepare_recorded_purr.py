"""Edit a public-domain cat recording into gently faded game cues; no synthesis."""
from array import array
import ctypes
import hashlib
import json
import math
from pathlib import Path
import sys
import wave

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
import pico2d as p

OUT=ROOT/'assets/audio/v7'
RATE=22050
SOURCE_PAGE="https://commons.wikimedia.org/wiki/File:Whiskers%27_purr.ogg"


def main():
    source=OUT/'source/whiskers_purr.ogg'
    if not source.is_file():raise FileNotFoundError('Download the approved source recording first')
    p.SDL_Init(p.SDL_INIT_AUDIO)
    if p.Mix_OpenAudio(RATE,p.AUDIO_S16SYS,1,1024):raise RuntimeError('Could not open SDL audio decoder')
    try:
        chunk=p.Mix_LoadWAV(str(source).encode('utf-8'))
        if not chunk:raise RuntimeError('Could not decode source Ogg recording')
        try:
            decoded=array('h',ctypes.string_at(chunk.contents.abuf,chunk.contents.alen))
        finally:p.Mix_FreeChunk(chunk)
    finally:
        p.Mix_CloseAudio();p.SDL_QuitSubSystem(p.SDL_INIT_AUDIO)
    # Remove handling rumble and recording hiss; preserve the cat's uneven breath rhythm.
    hp=previous=low=0.
    high_coefficient=math.exp(-math.tau*12/RATE)
    low_coefficient=1-math.exp(-math.tau*1800/RATE)
    filtered=[]
    for sample in decoded:
        hp=high_coefficient*(hp+sample-previous);previous=sample
        low+=low_coefficient*(hp-low)
        filtered.append(low)
    (OUT/'sfx').mkdir(parents=True,exist_ok=True)
    files=[]
    for index,start in enumerate((.5,3.9,7.3)):
        segment=filtered[round(start*RATE):round((start+3.0)*RATE)]
        if len(segment)<RATE*2.9:raise ValueError('Source recording is too short')
        gain=.32*32767/max(abs(x) for x in segment)
        samples=array('h')
        for i,sample in enumerate(segment):
            fade=min(1.,i/(RATE*.18),(len(segment)-1-i)/(RATE*.3))
            samples.append(round(sample*gain*max(0.,fade)))
        name='pet'+(f'_{index+1}' if index else '')+'.wav'
        path=OUT/'sfx'/name
        with wave.open(str(path),'wb') as stream:
            stream.setparams((1,2,RATE,0,'NONE','not compressed'));stream.writeframes(samples.tobytes())
        files.append(dict(file='sfx/'+name,source_start_seconds=start,seconds=len(samples)/RATE,
                          peak=max(abs(x) for x in samples)/32768,
                          rms=math.sqrt(sum(x*x for x in samples)/len(samples))/32768,
                          sha256=hashlib.sha256(path.read_bytes()).hexdigest()))
    (OUT/'manifest.json').write_text(json.dumps(dict(
        generator='Excerpted and lightly filtered real purr recording; no oscillator or synthesized noise',
        source=dict(title="Whiskers' purr",author='Adam Cuerden',page=SOURCE_PAGE,
                    license='Public domain (PD-self)',file='source/whiskers_purr.ogg',
                    sha256=hashlib.sha256(source.read_bytes()).hexdigest()),files=files),indent=2)+'\n',encoding='utf-8')
    print('Prepared three real recorded purr cues in assets/audio/v7/sfx')


if __name__=='__main__':main()
