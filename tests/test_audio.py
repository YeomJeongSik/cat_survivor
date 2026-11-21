from array import array
import json
import hashlib
import unittest
import wave
from types import SimpleNamespace
from unittest.mock import patch
from game.model import ROOT
from game.audio import Audio, COMBAT_SOUNDS, GACHA_SOUNDS, CHANNELS, VARIANTS, TRACKS, TRACK_FILES


class AudioAssetsTest(unittest.TestCase):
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
        self.assertEqual(len(hashes),5)
        self.assertNotEqual(CHANNELS['gacha_open'],CHANNELS['gacha_common'])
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
        expected={f'sfx/{name}.wav' for name in CHANNELS if name not in GACHA_SOUNDS}
        expected.update(f'sfx/{name}_{index}.wav' for name in VARIANTS for index in (2,3))
        expected.update(f'bgm/{name}.wav' for name in ('campus_stroll','jelly_rush','sunset_record'))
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

    def test_original_audio_files_are_valid_and_not_clipped(self):
        folder=ROOT/'assets/audio'
        manifest=json.loads((folder/'manifest.json').read_text(encoding='utf-8'))
        self.assertEqual(len(manifest['files']),23)
        tracks=0
        for entry in manifest['files']:
            with wave.open(str(folder/entry['file']),'rb') as stream:
                self.assertEqual((stream.getnchannels(),stream.getsampwidth(),stream.getframerate()),(1,2,22050))
                samples=array('h',stream.readframes(stream.getnframes()))
            self.assertTrue(samples)
            self.assertGreater(max(map(abs,samples)),100)
            self.assertLessEqual(max(map(abs,samples)),round(.82*32767)+1)
            if entry['file'].startswith('bgm/'):
                tracks+=1
                self.assertGreater(entry['seconds'],10)
                self.assertLessEqual(abs(samples[0]-samples[-1]),100)
        self.assertEqual(tracks,3)

    def test_combat_v2_has_distinct_valid_sounds_and_separate_attack_channels(self):
        folder=ROOT/'assets/audio/v2'
        manifest=json.loads((folder/'manifest.json').read_text(encoding='utf-8'))
        self.assertEqual({entry['file'] for entry in manifest['files']},{f'sfx/{name}.wav' for name in COMBAT_SOUNDS})
        hashes=set()
        for entry in manifest['files']:
            path=folder/entry['file']
            hashes.add(hashlib.sha256(path.read_bytes()).hexdigest())
            with wave.open(str(path),'rb') as stream:
                self.assertEqual((stream.getnchannels(),stream.getsampwidth(),stream.getframerate()),(1,2,22050))
                samples=array('h',stream.readframes(stream.getnframes()))
            self.assertGreater(max(map(abs,samples)),1000)
            self.assertLessEqual(max(map(abs,samples)),round(.82*32767)+1)
            self.assertEqual((samples[0],samples[-1]),(0,0))
            self.assertAlmostEqual(len(samples)/22050,entry['seconds'],places=3)
        self.assertEqual(len(hashes),8)
        self.assertEqual(len({CHANNELS[name+'_attack'] for name in ('magpie','squirrel','bee','snake')}),4)
        self.assertNotIn(CHANNELS['enemy_hit'],(CHANNELS['land'],CHANNELS['enemy_death']))
