"""Production must run on held stock; release must still wait and preserve order."""
import json
import tempfile
import unittest
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch
from datetime import datetime
import pipeline as p
import hashlib


def make_spec(spec):
    spec.mkdir(parents=True)
    script='In this town '+ ' '.join(['word']*72)
    words=script.split();scenes=[]
    for i in range(8):
        a=i*len(words)//8;b=(i+1)*len(words)//8
        scenes.append(dict(start=i*2,duration=2,camera='wide_town',environment='story',narration=' '.join(words[a:b]),narration_words=[a,b],actors=[],
                           props=[dict(type='story_stage',nodes=[dict(id='prop',shape='box',size=[1,1,1])])],story_evidence=dict(expected='visible prop',objects=['prop'])))
    (spec/'script.txt').write_text(script)
    (spec/'episode.json').write_text(json.dumps(dict(
        hook='TEST HOOK', voice='en-US-GuyNeural', part=1, total_parts=2,
        arc_id='test', episode_id=spec.name, previous_episode=None,
        next_episode='004-part-two',
        platforms={
            'youtube': {'title': 'Test | Part 1', 'description': 'Test Part 1'},
            'facebook': {'title': 'Test | Part 1', 'description': 'Test Part 1'},
        },
    )))
    (spec/'scene_plan.json').write_text(json.dumps(dict(storyboard_version=2,requires_story_review=True,script_sha256=hashlib.sha256(script.encode()).hexdigest(),duration=16,scenes=scenes)))


class ReleaseSetup(unittest.TestCase):
    def test_real_held_episode_passes_render_validation(self):
        with tempfile.TemporaryDirectory() as td:
            root=Path(td);spec=root/'queue/held';make_spec(spec);(root/'output').mkdir()
            (root/'output/story_quality_holds.json').write_text(json.dumps(dict(reason='review',episodes=['held'])))
            with patch.object(p,'ROOT',root),patch.object(p,'QUEUE',root/'queue'):
                errors,warns=p.validate_spec(spec)
            self.assertEqual(errors,[])
            self.assertTrue(any('PUBLISH HOLD (rendering allowed)' in w for w in warns))

    def test_held_episode_cannot_reach_upload(self):
        with patch.object(p,'release_review_errors',return_value=['hold']),patch.object(p,'load_env') as env:
            with self.assertRaises(SystemExit):p.publish(Path('/tmp/test-held'))
            env.assert_not_called()

    def test_unrendered_part_one_is_not_overtaken_by_rendered_part_two(self):
        with tempfile.TemporaryDirectory() as td:
            q=Path(td)/'queue';b=Path(td)/'batch';q.mkdir();b.mkdir()
            (q/'003-part-one').mkdir();two=b/'004-part-two';two.mkdir()
            (two/'state.json').write_text(json.dumps(dict(produced=True,published=False)))
            with patch.object(p,'QUEUE',q),patch.object(p,'BATCH',b),patch.object(p,'Lock'),patch.object(p,'notify'),patch.object(p,'publish') as pub:
                self.assertEqual(p.next_in_order(),b/'003-part-one')
                self.assertEqual(p._cmd_publish(SimpleNamespace(slug=None)),0)
                pub.assert_not_called()

    def test_scheduler_waits_for_review_instead_of_uploading(self):
        out=Path('/tmp/held-episode')
        with patch.object(p,'Lock'),patch.object(p,'next_in_order',return_value=out),patch.object(p,'read_json',return_value={'produced':True}),patch.object(p,'release_review_errors',return_value=['review required']),patch.object(p,'notify'),patch.object(p,'publish') as pub:
            self.assertEqual(p._cmd_publish(SimpleNamespace(slug=None)),0)
            pub.assert_not_called()

    def test_scheduler_dispatches_approved_oldest_episode(self):
        out=Path('/tmp/approved-episode')
        with patch.object(p,'Lock'),patch.object(p,'next_in_order',return_value=out),patch.object(p,'read_json',return_value={'produced':True}),patch.object(p,'release_review_errors',return_value=[]),patch.object(p,'publish',return_value=True) as pub:
            self.assertEqual(p._cmd_publish(SimpleNamespace(slug=None)),0)
            pub.assert_called_once_with(out)

    def test_missed_part_one_slot_releases_at_next_publisher_run(self):
        with patch.object(p,'read_json',return_value={'slot':'00:30'}):
            self.assertIsNone(p.scheduled_slot_error(Path('/tmp/one'),datetime(2026,12,5,0,30)))
            self.assertIsNone(p.scheduled_slot_error(Path('/tmp/one'),datetime(2026,12,5,6,0)))

    def test_future_part_two_slot_still_waits(self):
        with patch.object(p,'read_json',return_value={'slot':'06:00'}):
            self.assertIsNotNone(p.scheduled_slot_error(Path('/tmp/two'),datetime(2026,12,5,0,30)))

    def test_production_finishes_while_story_hold_stays(self):
        with tempfile.TemporaryDirectory() as td:
            root=Path(td);queue=root/'queue';batch=root/'output/batch';queue.mkdir();batch.mkdir(parents=True)
            slug='003-elevator-debt-p1';spec=queue/slug
            make_spec(spec)
            (root/'output/story_quality_holds.json').write_text(json.dumps({'reason':'review required','episodes':[slug]}))
            out=batch/slug;out.mkdir();(out/'voiceover.mp3').write_bytes(b'fixture');(out/'captions.ass').write_text('fixture')
            with patch.object(p,'ROOT',root),patch.object(p,'QUEUE',queue),patch.object(p,'BATCH',batch),patch.object(p,'run') as run,patch.object(p,'fit_plan'),patch.object(p,'qa_video',return_value={'passed':True,'checks':[]}),patch.object(p,'media_duration',return_value=70):
                p.produce(spec)
                state=json.loads((out/'state.json').read_text())
                self.assertTrue(state['produced']);self.assertTrue(state['review_pending'])
                self.assertTrue(any(c.args[0][0]=='node' for c in run.call_args_list))
                self.assertTrue(p.release_review_errors(out))


if __name__=='__main__':unittest.main()
