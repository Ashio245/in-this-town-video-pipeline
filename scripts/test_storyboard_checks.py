"""Regression tests for narration timing and the required final-video review gate."""
import json
import tempfile
import unittest
from unittest.mock import patch
from pathlib import Path
from storyboard_checks import caption_starts, check_release_review, sha
from story_stage import animate_stage
from storyboard_objects import box, move, track


class StoryboardChecks(unittest.TestCase):
    def test_grouped_caption_uses_only_highlighted_word(self):
        with tempfile.TemporaryDirectory() as td:
            p=Path(td)/'captions.ass'
            p.write_text('Dialogue: 0,0:00:00.10,0:00:00.30,Karaoke,,0,0,0,,{\\c&H0000FFFF&}In {\\c&H00FFFFFF&}town,\n'
                         'Dialogue: 0,0:00:00.30,0:00:00.50,Karaoke,,0,0,0,,{\\c&H00FFFFFF&}In {\\c&H0000FFFF&}town,\n')
            self.assertEqual(caption_starts(p,['In','town,']),[.1,.3])
            with self.assertRaises(RuntimeError):caption_starts(p,['Wrong','town,'])

    def test_final_video_change_invalidates_review(self):
        with tempfile.TemporaryDirectory() as td:
            out=Path(td);spec=out/'spec';spec.mkdir()
            (spec/'scene_plan.json').write_text(json.dumps(dict(requires_story_review=True,scenes=[{},{}])))
            (spec/'script.txt').write_text('In this town...')
            (out/'final_video.mp4').write_bytes(b'candidate-one')
            self.assertTrue(check_release_review(out))
            review=dict(status='approved',video_sha256=sha(out/'final_video.mp4'),plan_sha256=sha(spec/'scene_plan.json'),
                        script_sha256=sha(spec/'script.txt'),reviewed_scenes=[0,1],action_frames_reviewed=True)
            (out/'story_review.json').write_text(json.dumps(review))
            self.assertEqual(check_release_review(out),[])
            (out/'final_video.mp4').write_bytes(b'candidate-two')
            self.assertIn('video_sha256 changed or not reviewed',check_release_review(out))

    def test_later_motion_track_does_not_replace_initial_state(self):
        d=box('crate',(0,0,0),(2,1,1));move(d,[3,0,0],.1,.4)
        track(d,'position',[3,0,0],[0,0,0],.6,.9)
        class Fake:
            children=[]
        obj=Fake();a=dict(spec=d,obj=obj,seconds=10)
        animate_stage(a,0,lambda *args:None,lambda *args:args)
        self.assertEqual(obj.location,(0,0,0))
        animate_stage(a,5,lambda *args:None,lambda *args:args)
        self.assertEqual(obj.location,(3,0,0))
        animate_stage(a,10,lambda *args:None,lambda *args:args)
        self.assertEqual(obj.location,(0,0,0))

    def test_fit_uses_spoken_word_start_not_uniform_scaling(self):
        from pipeline import fit_plan
        import hashlib
        with tempfile.TemporaryDirectory() as td:
            d=Path(td);script='In this town.'
            (d/'script.txt').write_text(script)
            (d/'captions.ass').write_text('Dialogue: 0,0:00:00.10,0:00:00.30,Karaoke,,0,0,0,,{\\c&H0000FFFF&}In\n'
                'Dialogue: 0,0:00:00.40,0:00:00.60,Karaoke,,0,0,0,,{\\c&H0000FFFF&}this\n'
                'Dialogue: 0,0:00:01.20,0:00:01.50,Karaoke,,0,0,0,,{\\c&H0000FFFF&}town.\n')
            scenes=[]
            for start,end,text in ((0,2,'In this'),(2,3,'town.')):
                scenes.append(dict(start=len(scenes),duration=1,narration=text,narration_words=[start,end],
                    props=[dict(type='story_stage',nodes=[box('object',(0,0,0),(1,1,1))])],
                    story_evidence=dict(expected='object remains',objects=['object'])))
            p=d/'scene_plan.json';p.write_text(json.dumps(dict(storyboard_version=2,duration=2,
                    script_sha256=hashlib.sha256(script.encode()).hexdigest(),scenes=scenes)))
            with patch('pipeline.media_duration',return_value=1.8):fit_plan(p,d/'voiceover.mp3',d/'fitted.json')
            fitted=json.loads((d/'fitted.json').read_text())
            self.assertEqual(fitted['scenes'][1]['start'],1.2)
            self.assertEqual(fitted['scenes'][1]['duration'],.6)
if __name__=='__main__':unittest.main()
