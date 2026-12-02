from array import array
import json
import hashlib
import unittest
import wave
import pico2d as p
from types import SimpleNamespace
from unittest.mock import patch
from game.model import ROOT
from game.audio import Audio, GACHA_SOUNDS, CHANNELS, VARIANTS, TRACKS, TRACK_FILES, PET_AUDIO_VERSION


class AudioAssetsTest(unittest.TestCase):
    def test_new_player_and_monster_impacts_are_distinct_valid_wavs(self):
        folder=ROOT/'assets/audio/combat_hits_v1'
        entries=json.loads((folder/'manifest.json').read_text())['files']
        self.assertEqual({e['file'] for e in entries},{name+suffix+'.wav' for name in ('hurt','enemy_hit') for suffix in ('','_2','_3')})
        hashes=set()
        for entry in entries:
            path=folder/entry['file']
            digest=hashlib.sha256(path.read_bytes()).hexdigest();hashes.add(digest)
            self.assertEqual(digest,entry['sha256'])
            with wave.open(str(path),'rb') as stream:
                self.assertEqual((stream.getnchannels(),stream.getsampwidth(),stream.getframerate()),(1,2,22050))
                samples=array('h',stream.readframes(stream.getnframes()))
            self.assertEqual((samples[0],samples[-1]),(0,0))
            self.assertLessEqual(entry['peak'],.501)
            self.assertGreater(entry['rms'],.01)
        self.assertEqual(len(hashes),6)
        self.assertNotEqual(CHANNELS['hurt'],CHANNELS['enemy_hit'])

    def test_purr_variants_are_distinct_soft_wavs_with_silent_edges(self):
        folder=ROOT/'assets/audio'/PET_AUDIO_VERSION
        manifest=json.loads((folder/'manifest.json').read_text())
        if PET_AUDIO_VERSION=='v7':
            self.assertEqual(manifest['source']['author'],'Adam Cuerden')
            self.assertEqual(manifest['source']['license'],'Public domain (PD-self)')
            self.assertEqual(hashlib.sha256((folder/manifest['source']['file']).read_bytes()).hexdigest(),manifest['source']['sha256'])
        files=manifest['files']
        self.assertEqual(len(files),3)
        hashes=set()
        for entry in files:
            path=folder/entry['file']
            digest=hashlib.sha256(path.read_bytes()).hexdigest();hashes.add(digest)
            self.assertEqual(digest,entry['sha256'])
            with wave.open(str(path),'rb') as stream:
                self.assertEqual((stream.getnchannels(),stream.getsampwidth(),stream.getframerate()),(1,2,22050))
                samples=array('h',stream.readframes(stream.getnframes()))
            self.assertEqual((samples[0],samples[-1]),(0,0))
            self.assertLess(max(abs(x) for x in samples),32767*.4)
            self.assertGreater(entry['rms'],.02)
        self.assertEqual(len(hashes),3)
        self.assertEqual(list(CHANNELS.values()).count(CHANNELS['pet']),1)

    def test_purr_does_not_restart_while_playing_and_next_variant_rotates(self):
        audio=Audio.__new__(Audio);audio.available=True
        audio.pet_volume=70
        audio.sounds={'pet':object()};audio.variants={'pet':[SimpleNamespace(wav=i) for i in (1,2,3)]}
        audio.cursors={};audio.last_played={}
        with patch('game.audio.p.Mix_Volume'),patch('game.audio.p.Mix_Playing',side_effect=(0,1,0)),patch('game.audio.p.Mix_FadingChannel',return_value=p.MIX_NO_FADING),patch('game.audio.p.Mix_PlayChannel') as play:
            for _ in range(3):audio.play('pet')
        self.assertEqual([call.args for call in play.call_args_list],[(CHANNELS['pet'],1,0),(CHANNELS['pet'],2,0)])
        with patch('game.audio.p.Mix_Volume',return_value=70),patch('game.audio.p.Mix_Playing',return_value=1),patch('game.audio.p.Mix_FadingChannel',side_effect=(p.MIX_NO_FADING,p.MIX_FADING_OUT)),patch('game.audio.p.Mix_FadeOutChannel') as fade:
            audio.stop_petting();audio.stop_petting()
        fade.assert_called_once_with(CHANNELS['pet'],160)

    def test_purr_restores_volume_and_resumes_during_fade_out(self):
        audio=Audio.__new__(Audio);audio.available=True;audio.pet_volume=63
        audio.sounds={'pet':object()};audio.variants={'pet':[SimpleNamespace(wav=1)]}
        audio.cursors={};audio.last_played={}
        for playing in (0,1):
            with patch('game.audio.p.Mix_Volume',return_value=0) as volume,patch('game.audio.p.Mix_Playing',return_value=playing),patch('game.audio.p.Mix_FadingChannel',return_value=p.MIX_FADING_OUT),patch('game.audio.p.Mix_HaltChannel') as halt,patch('game.audio.p.Mix_PlayChannel') as play:
                audio.play('pet')
            volume.assert_called_once_with(CHANNELS['pet'],63)
            play.assert_called_once_with(CHANNELS['pet'],1,0)
            self.assertEqual(halt.call_count,playing)
        # A nearly silent fade must finish normally; it is not a user mute.
        with patch('game.audio.p.Mix_Playing',return_value=1),patch('game.audio.p.Mix_FadingChannel',return_value=p.MIX_FADING_OUT),patch('game.audio.p.Mix_HaltChannel') as halt:
            audio.stop_petting()
        halt.assert_not_called()

    def test_purr_respects_sfx_mute_and_unavailable_audio(self):
        audio=Audio.__new__(Audio);audio.available=True
        with patch('game.audio.p.Mix_Volume') as volume,patch('game.audio.p.Mix_VolumeMusic'):
            audio.volumes(dict(bgm_volume=50,sfx_volume=0))
        volume.assert_any_call(CHANNELS['pet'],0)
        audio.sounds={'pet':object()}
        with patch('game.audio.p.Mix_Volume',return_value=0),patch('game.audio.p.Mix_Playing',return_value=0),patch('game.audio.p.Mix_PlayChannel') as muted:
            audio.play('pet')
        muted.assert_not_called()
        audio.available=False
        with patch('game.audio.p.Mix_PlayChannel') as play,patch('game.audio.p.Mix_FadeOutChannel') as fade:
            audio.play('pet');audio.stop_petting()
        play.assert_not_called();fade.assert_not_called()

    def test_gacha_cues_are_distinct_valid_and_do_not_share_click_channel(self):
        folder=ROOT/'assets/audio/v5'
        manifest=json.loads((folder/'manifest.json').read_text(encoding='utf-8'))
        self.assertEqual({entry['file'] for entry in manifest['files']},{f'sfx/{name}.wav' for name in GACHA_SOUNDS})
        hashes=set()
        for entry in manifest['files']:
            path=folder/entry['file'];digest=hashlib.sha256(path.read_bytes()).hexdigest();hashes.add(digest)
            self.assertEqual(digest,entry['sha256'])
            self.assertLessEqual(entry['peak'],.551)
            self.assertGreater(entry['rms'],.01)
            with wave.open(str(path),'rb') as stream:
                self.assertEqual((stream.getnchannels(),stream.getsampwidth(),stream.getframerate()),(1,2,22050))
                samples=array('h',stream.readframes(stream.getnframes()))
            self.assertEqual((samples[0],samples[-1]),(0,0))
        self.assertEqual(len(hashes),len(GACHA_SOUNDS))
        self.assertNotEqual(CHANNELS['gacha_open'],CHANNELS['gacha_common'])
        self.assertNotEqual(CHANNELS['gacha_reveal'],CHANNELS['gacha_common'])
        self.assertNotIn(CHANNELS['click'],{CHANNELS[name] for name in GACHA_SOUNDS})

    def test_lobby_and_gameplay_have_new_distinct_tracks_and_intro_is_untouched(self):
        folder=ROOT/'assets/audio/v4'
        manifest=json.loads((folder/'manifest.json').read_text(encoding='utf-8'))
        self.assertEqual(TRACKS['TITLE'],'campus_stroll')
        self.assertEqual(hashlib.sha256(TRACK_FILES['campus_stroll'].read_bytes()).hexdigest(),manifest['intro_sha256'])
        self.assertEqual(len(set(TRACKS.values())),4)
        self.assertEqual({entry['scene'] for entry in manifest['files']},{'LOBBY','PLAY'})
        hashes=set()
        for entry in manifest['files']:
            path=folder/entry['file'];digest=hashlib.sha256(path.read_bytes()).hexdigest()
            self.assertEqual(digest,entry['sha256']);hashes.add(digest)
            self.assertGreater(entry['seconds'],40)
            self.assertLessEqual(entry['peak'],.461)
            self.assertGreater(entry['rms'],.02)
            with wave.open(str(path),'rb') as stream:
                self.assertEqual((stream.getnchannels(),stream.getsampwidth(),stream.getframerate()),(1,2,22050))
                samples=array('h',stream.readframes(stream.getnframes()))
            self.assertEqual((samples[0],samples[-1]),(0,0))
        self.assertEqual(len(hashes),2)
        self.assertNotIn(manifest['intro_sha256'],hashes)

    def test_repeated_hits_are_throttled_and_variants_rotate(self):
        audio=Audio.__new__(Audio);audio.available=True
        audio.sounds={'shot':object()}
        audio.variants={'shot':[SimpleNamespace(wav=i) for i in (1,2,3)]}
        audio.cursors={};audio.last_played={}
        with patch('game.audio.time.monotonic',side_effect=(1,1.01,1.15,1.3)),patch('game.audio.p.Mix_PlayChannel') as play:
            for _ in range(4):audio.play('shot')
        self.assertEqual([call.args[1] for call in play.call_args_list],[1,2,3])

    def test_acoustic_v3_covers_all_events_with_variants_and_clean_loops(self):
        folder=ROOT/'assets/audio/v3'
        manifest=json.loads((folder/'manifest.json').read_text(encoding='utf-8'))
        expected={f'sfx/{name}.wav' for name in CHANNELS if name not in GACHA_SOUNDS and name not in ('pet','clock_tick')}
        expected.update(f'sfx/{name}_{index}.wav' for name in VARIANTS for index in (2,3))
        expected.update(f'bgm/{name}.wav' for name in ('campus_stroll','sunset_record'))
        self.assertEqual({entry['file'] for entry in manifest['files']},expected)
        for entry in manifest['files']:
            path=folder/entry['file']
            self.assertEqual(hashlib.sha256(path.read_bytes()).hexdigest(),entry['sha256'])
            with wave.open(str(path),'rb') as stream:
                self.assertEqual((stream.getnchannels(),stream.getsampwidth(),stream.getframerate()),(1,2,22050))
                samples=array('h',stream.readframes(stream.getnframes()))
            self.assertEqual((samples[0],samples[-1]),(0,0))
            self.assertGreater(entry['rms'],.001)
            self.assertLess(entry['peak'],.59)
            if entry['file'].startswith('bgm/'):self.assertGreater(entry['seconds'],40)
        for name in VARIANTS:
            hashes=[hashlib.sha256((folder/f'sfx/{name}{suffix}.wav').read_bytes()).hexdigest() for suffix in ('','_2','_3')]
            self.assertEqual(len(set(hashes)),3)

    def test_current_combat_channels_are_independent(self):
        self.assertEqual(len({CHANNELS[name+'_attack'] for name in ('magpie','squirrel','bee','snake')}),4)
        self.assertNotIn(CHANNELS['enemy_hit'],(CHANNELS['land'],CHANNELS['enemy_death']))
