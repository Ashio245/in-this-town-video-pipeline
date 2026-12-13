"""Rerender unchanged narration with repaired choreography; never publish or approve."""
import json,shutil,sys,time
from datetime import datetime
from pathlib import Path
import pipeline as p


def render(slug):
    out=p.BATCH/slug;spec=p.QUEUE/'_done'/slug
    if not spec.exists():spec=p.QUEUE/slug
    state=p.read_json(out/'state.json',{})
    if state.get('published') or p.read_json(out/'publish_results.json',{}).get('results'):
        raise RuntimeError('Cannot overwrite published or partially uploaded episode')
    if (out/'spec/script.txt').read_bytes()!=(spec/'script.txt').read_bytes():
        raise RuntimeError('Narration changed: existing audio cannot be reused')
    errors,_=p.validate_spec(spec)
    if errors:raise RuntimeError(errors)
    old=out/'repair_history'/datetime.now().strftime('%Y%m%d-%H%M%S');old.mkdir(parents=True)
    for name in ('final_video.mp4','qa_report.json','scene_plan.fitted.json','story_review.json','publish_package.json'):
        if (out/name).exists():shutil.copy2(out/name,old/name)
    shutil.copy2(spec/'scene_plan.json',out/'spec/scene_plan.json')
    p.fit_plan(out/'spec/scene_plan.json',out/'voiceover.mp3',out/'scene_plan.fitted.json')
    state['produced']=False;state['review_pending']=True;p.write_json(out/'state.json',state)
    start=time.time()
    p.run(['node','scripts/render_video.js','--scene',out/'scene_plan.fitted.json','--audio',out/'voiceover.mp3','--captions',out/'captions.ass','--output',out/'final_video.mp4','--inspect'])
    qa=p.qa_video(out/'final_video.mp4',out)
    if not qa['passed']:raise RuntimeError('Repaired video failed technical QA')
    ep=p.read_json(spec/'episode.json')
    cmd=[p.PY,'scripts/build_publish_package.py','--script',spec/'script.txt','--scene',out/'scene_plan.fitted.json','--video',out/'final_video.mp4','--out-dir',out,'--hook',ep['hook'],'--episode',spec/'episode.json']
    if ep.get('part'):cmd+=['--part',ep['part']]
    if ep.get('question'):cmd+=['--question',ep['question']]
    p.run(cmd)
    state.update(produced=True,review_pending=True);state.pop('failed',None)
    state['repair_render_at']=datetime.now().isoformat();state['repair_render_minutes']=round((time.time()-start)/60,2)
    p.write_json(out/'state.json',state)
    p.run([p.PY,'scripts/prepare_story_review.py',out])
    print('REPAIRED VIDEO READY FOR VISUAL REVIEW: '+slug,flush=True)


if __name__=='__main__':
    with p.Lock():render(sys.argv[1])
