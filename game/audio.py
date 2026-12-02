"""Cached SDL_mixer playback; independent live BGM/SFX volume controls."""
from pathlib import Path
import time
import pico2d as p
import pico2d.pico2d as native

ROOT=Path(__file__).resolve().parents[1]/'assets/audio'
PET_AUDIO_VERSION='v6'
TRACKS={'TITLE':'campus_stroll','LOBBY':'lobby_afternoon','PLAY':'campus_chase','RESULT':'sunset_record'}
TRACK_FILES={
    'campus_stroll':ROOT/'v3/bgm/campus_stroll.wav',
    'lobby_afternoon':ROOT/'v4/bgm/lobby_afternoon.wav',
    'campus_chase':ROOT/'v4/bgm/campus_chase.wav',
    'sunset_record':ROOT/'v3/bgm/sunset_record.wav',
}
COMBAT_SOUNDS=('shot','hurt','jump','enemy_hit','magpie_attack','squirrel_attack','bee_attack','snake_attack')
GACHA_SOUNDS=('gacha_open','gacha_reveal','gacha_common','gacha_rare','gacha_unique','gacha_legendary')
VARIANTS=('shot','enemy_hit','land','pickup','click')
HIT_SOUNDS=('hurt','enemy_hit')
REPEAT_GAP={'shot':.10,'enemy_hit':.055,'pickup':.07,'land':.09}
GAINS={'shot':.72,'enemy_hit':.9,'hurt':1.,'click':.65,'pickup':.7,'land':.6,
       'magpie_attack':.7,'squirrel_attack':.7,'bee_attack':.65,'snake_attack':.7,'pet':.7,'clock_tick':.65,
       'gacha_reveal':.7}
CHANNELS={'shot':0,'dash':1,'jump':2,'land':2,'enemy_death':3,'magpie_attack':4,'bee_attack':11,
          'squirrel_attack':12,'snake_attack':13,'enemy_hit':14,'siren':5,'click':6,'countdown':6,
          'hurt':7,'cat_death':7,'pickup':8,'heal':8,'unlock':9,'clear':9,'empty':10,'no_target':10}
CHANNELS.update({name:15 if name=='gacha_open' else 16 for name in GACHA_SOUNDS})
CHANNELS['gacha_reveal']=19
CHANNELS['pet']=17
CHANNELS['clock_tick']=18


class Audio:
    def __init__(self,profile):
        self.available=native.audio_on
        self.music,self.sounds={},{}
        self.variants,self.cursors,self.last_played={},{},{}
        self.current=None
        if not self.available:
            return
        p.Mix_AllocateChannels(max(CHANNELS.values())+1)
        for name in set(TRACKS.values()):
            self.music[name]=p.load_music(str(TRACK_FILES[name]))
        for name in CHANNELS:
            folder=ROOT/(f'{PET_AUDIO_VERSION}/sfx' if name=='pet' else 'v5/sfx' if name in GACHA_SOUNDS else 'v3/sfx')
            if name=='clock_tick':folder=ROOT/'time_skip_v1'
            if name in HIT_SOUNDS:folder=ROOT/'combat_hits_v1'
            self.sounds[name]=p.load_wav(str(folder/f'{name}.wav'))
            self.variants[name]=[self.sounds[name]]
            if name in VARIANTS or name=='pet' or name in HIT_SOUNDS:
                self.variants[name].extend(p.load_wav(str(folder/f'{name}_{index}.wav')) for index in (2,3))
        self.volumes(profile)

    def volumes(self,profile):
        self.pet_volume=round(profile['sfx_volume']/100*128*GAINS['pet'])
        if self.available:
            p.Mix_VolumeMusic(round(profile['bgm_volume']/100*128))
            p.Mix_Volume(-1,round(profile['sfx_volume']/100*128))
            for name,gain in GAINS.items():
                p.Mix_Volume(CHANNELS[name],round(profile['sfx_volume']/100*128*gain))

    def scene(self,scene):
        if scene!='LOBBY':self.stop_petting()
        name=TRACKS[scene]
        if self.available and name!=self.current:
            p.Mix_FadeInMusic(self.music[name].music,-1,800)
            self.current=name

    def play(self,name):
        if name=='footstep':
            name='land'
        if self.available and name in self.sounds:
            if name=='pet':
                if self.pet_volume==0:return
                if p.Mix_Playing(CHANNELS['pet']):
                    if p.Mix_FadingChannel(CHANNELS['pet'])!=p.MIX_FADING_OUT:return
                    p.Mix_HaltChannel(CHANNELS['pet'])
                # Fade-out mutates the channel volume; restore the user's intended level.
                p.Mix_Volume(CHANNELS['pet'],self.pet_volume)
            now=time.monotonic()
            if now-self.last_played.get(name,-float('inf'))<REPEAT_GAP.get(name,0):return
            self.last_played[name]=now
            choices=self.variants[name]
            index=self.cursors.get(name,0)
            sound=choices[index%len(choices)];self.cursors[name]=index+1
            p.Mix_PlayChannel(CHANNELS[name],sound.wav,0)

    def stop_petting(self):
        if self.available and p.Mix_Playing(CHANNELS['pet']):
            if self.pet_volume==0:
                p.Mix_HaltChannel(CHANNELS['pet'])
            elif p.Mix_FadingChannel(CHANNELS['pet'])!=p.MIX_FADING_OUT:
                p.Mix_FadeOutChannel(CHANNELS['pet'],160)

    def close(self):
        if self.available:
            p.Mix_HaltMusic()
            p.Mix_HaltChannel(-1)
            self.music.clear()
            self.sounds.clear()
            self.variants.clear()
