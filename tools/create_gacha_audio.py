"""Short wooden chest cue and restrained result chords; existing music/SFX are preserved."""
import json
import create_acoustic_audio as audio

OUT=audio.ROOT/'assets/audio/v5'


def main():
    OUT.mkdir(parents=True,exist_ok=True);audio.OUT=OUT
    engine=audio.Instruments(False);files=[]
    try:
        opening=engine.render([(0,.055,0,55,77),(.28,.04,0,67,53),(.36,.07,1,50,41)],.7,{0:115,1:24})
        audio.rustle(opening,.24,719,850)
        files.append(audio.write('sfx/gacha_open.wav',opening,.55,.12))
        for rarity,notes,seconds,velocity in (
            ('common',(55,59,62),.65,62),('rare',(57,60,64),.8,68),
            ('unique',(57,61,64,66),.95,65),('legendary',(55,59,62,66,69),1.2,68)):
            score=[(.018*i,.35 if rarity=='common' else .6,0,note,velocity-i*3) for i,note in enumerate(notes)]
            track=engine.render(score,seconds,{0:24 if rarity in ('common','rare') else 0})
            files.append(audio.write(f'sfx/gacha_{rarity}.wav',track,.55,.12))
    finally:engine.close()
    (OUT/'manifest.json').write_text(json.dumps(dict(
        generator='Original cues rendered locally with FluidSynth and GeneralUser GS',
        style='Wooden latch and lid rustle; low nylon/piano chord on reveal, no jackpot arpeggio',
        files=files),ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
    (OUT/'GeneralUser-GS-LICENSE.txt').write_bytes((audio.TOOLS/'GeneralUser-GS-LICENSE.txt').read_bytes())
    print('GACHA AUDIO PASS: opening and four result cues; existing audio untouched')


if __name__=='__main__':main()
