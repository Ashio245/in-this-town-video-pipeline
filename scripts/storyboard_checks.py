"""Structural evidence checks and hash-bound release review. Not semantic AI QA."""
import hashlib
import json
import re
from pathlib import Path


def sha(path):return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def check_board(plan,script):
    errors=[];words=script.split();cursor=0
    if plan.get('script_sha256')!=hashlib.sha256(script.encode()).hexdigest():
        errors.append('storyboard script hash does not match narration')
    for index,scene in enumerate(plan['scenes']):
        tag=f'scene {index}'
        span=scene.get('narration_words',[])
        if len(span)!=2 or span[0]!=cursor or not cursor<span[1]<=len(words):
            errors.append(tag+': missing or noncontiguous narration word range');continue
        if ' '.join(words[span[0]:span[1]])!=' '.join(scene.get('narration','').split()):
            errors.append(tag+': narration differs from script')
        cursor=span[1]
        ids=set()
        def nodes(items):
            for n in items:
                if not n.get('id') or n['id'] in ids:errors.append(tag+': missing or duplicate node id '+str(n.get('id')))
                ids.add(n.get('id'))
                if n.get('shape','group') not in ('group','box','cylinder','sign','wedge'):errors.append(tag+': unsupported shape')
                for tr in n.get('tracks',[]):
                    if tr['channel'] not in ('position','rotation','scale') or not 0<=tr.get('start',0)<tr.get('end',1)<=1:
                        errors.append(tag+': invalid transform track on '+n['id'])
                    if len(tr['from'])!=3 or len(tr['to'])!=3:errors.append(tag+': invalid transform vectors')
                nodes(n.get('children',[]))
        for p in scene.get('props',[]):
            if p.get('type')=='story_stage':nodes(p['nodes'])
        evidence=scene.get('story_evidence',{})
        if not evidence.get('expected') or not evidence.get('objects'):errors.append(tag+': missing visible story evidence')
        for i in evidence.get('objects',[]):
            if i not in ids:errors.append(tag+': evidence names missing object '+i)
    if cursor!=len(words):errors.append('storyboard does not cover full script')
    return errors


def caption_starts(path,words):
    events=[l.split(',',9) for l in Path(path).read_text().splitlines() if l.startswith('Dialogue: 0,')]
    if len(events)!=len(words):raise RuntimeError('Caption word count differs from storyboard; cannot align cuts')
    def sec(s):
        h,m,s=map(float,s.split(':'));return h*3600+m*60+s
    def normalized(s):return re.sub(r'[^\w]','',s).lower()
    starts=[]
    for event,word in zip(events,words):
        active=re.search(r'\{\\c&H0000FFFF&\}([^{}]+)',event[9])
        if not active:raise RuntimeError('Caption event has no active karaoke word')
        content=active.group(1).strip()
        if normalized(content)!=normalized(word):raise RuntimeError('Caption word differs from script; refusing approximate alignment')
        starts.append(sec(event[1]))
    return starts


def check_release_review(out):
    """A boolean in the storyboard cannot authorize release of a changed video."""
    out=Path(out)
    spec=out/'spec';source=spec/'scene_plan.json'
    if not source.exists():return ['missing source storyboard for review']
    plan=json.loads(source.read_text())
    if not plan.get('requires_story_review'):return ['source storyboard lacks required final-video review contract']
    review_path=out/'story_review.json'
    if not review_path.exists():return ['story_review.json required after visual review of final rendered actions']
    r=json.loads(review_path.read_text());errors=[]
    if r.get('status')!='approved':errors.append('story review not approved')
    for field,path in (('video_sha256',out/'final_video.mp4'),('plan_sha256',source),('script_sha256',spec/'script.txt')):
        if not path.exists() or r.get(field)!=sha(path):errors.append(field+' changed or not reviewed')
    if set(r.get('reviewed_scenes',[]))!=set(range(len(plan['scenes']))):errors.append('every scene must be visually reviewed')
    if not r.get('action_frames_reviewed'):errors.append('before/after action frames must be reviewed')
    return errors
