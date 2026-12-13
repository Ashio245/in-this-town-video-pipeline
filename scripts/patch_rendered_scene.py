"""Render only a changed scene; preserve other video frames and the full audio."""
import json,math,shutil,sys,subprocess
from pathlib import Path
from datetime import datetime
import pipeline as p
from render_blender_assets import generate_for_plan


def patch(slug,index):
    indices=[index] if isinstance(index,int) else sorted(set(index))
    if indices!=list(range(min(indices),max(indices)+1)):raise RuntimeError('Patch range must be contiguous')
    out=p.BATCH/slug;source=p.QUEUE/'_done'/slug
    state=p.read_json(out/'state.json')
    if not state.get('produced') or state.get('published') or p.read_json(out/'publish_results.json',{}).get('results'):
        raise RuntimeError('Only finished unpublished episodes with no partial upload can be patched')
    old=p.read_json(out/'spec/scene_plan.json');new=p.read_json(source/'scene_plan.json')
    if len(old['scenes'])!=len(new['scenes']):raise RuntimeError('Scene count changed')
    for j,(a,b) in enumerate(zip(old['scenes'],new['scenes'])):
        if j not in indices and a!=b:raise RuntimeError(f'Scene {j} also changed: cannot reuse its rendered frames')
    if (source/'script.txt').read_bytes()!=(out/'spec/script.txt').read_bytes():raise RuntimeError('Narration changed')
    work=out/'scene_repairs'/datetime.now().strftime('%Y%m%d-%H%M%S');work.mkdir(parents=True)
    shutil.copy2(out/'final_video.mp4',work/'before.mp4');shutil.copy2(out/'spec/scene_plan.json',work/'before-plan.json')
    state.update(produced=False,review_pending=True);p.write_json(out/'state.json',state)
    shutil.copy2(source/'scene_plan.json',out/'spec/scene_plan.json')
    p.fit_plan(out/'spec/scene_plan.json',out/'voiceover.mp3',out/'scene_plan.fitted.json')
    plan=p.read_json(out/'scene_plan.fitted.json');sc=plan['scenes'][min(indices)];last=plan['scenes'][max(indices)]
    begin=math.ceil(sc['start']*30-1e-6);end=math.ceil((last['start']+last['duration'])*30-1e-6)
    start=begin/30;duration=(end-begin)/30
    generate_for_plan(plan,work/'textures')
    p.run(['blender','-b','-P','scripts/render_blender.py','--','--scene',out/'scene_plan.fitted.json','--tex-dir',work/'textures',
           '--output',work/'raw.mp4','--start-time',str(start),'--duration',str(duration),'--fps','30','--samples','6'])
    ass=str(out/'captions.ass').replace("'",r"\'")
    p.run([p.FFMPEG,'-y','-loglevel','error','-i',work/'raw.mp4','-vf',f"setpts=PTS+{start}/TB,ass='{ass}',setpts=PTS-STARTPTS",'-an','-c:v','libx264','-preset','fast','-crf','18','-pix_fmt','yuv420p',work/'captioned.mp4'])
    graph=f'[0:v]trim=end_frame={begin},setpts=PTS-STARTPTS[a];[1:v]setpts=PTS-STARTPTS[b];[0:v]trim=start_frame={end},setpts=PTS-STARTPTS[c];[a][b][c]concat=n=3:v=1:a=0[v]'
    p.run([p.FFMPEG,'-y','-loglevel','error','-i',work/'before.mp4','-i',work/'captioned.mp4','-filter_complex',graph,'-map','[v]','-map','0:a','-c:v','libx264','-preset','fast','-crf','18','-pix_fmt','yuv420p','-r','30','-c:a','copy','-movflags','+faststart',work/'patched.mp4'])
    def video_frames(file):return next(s['nb_frames'] for s in p.probe(file)['streams'] if s['codec_type']=='video')
    if video_frames(work/'before.mp4')!=video_frames(work/'patched.mp4'):raise RuntimeError('Segment replacement changed frame count')
    def audio_hash(file):
        return subprocess.run([p.FFMPEG,'-v','error','-i',str(file),'-map','0:a','-c','copy','-f','hash','-hash','sha256','-'],check=True,capture_output=True,text=True).stdout
    if audio_hash(work/'before.mp4')!=audio_hash(work/'patched.mp4'):raise RuntimeError('Segment replacement changed audio')
    shutil.copy2(work/'patched.mp4',out/'final_video.mp4')
    qa=p.qa_video(out/'final_video.mp4',out)
    if not qa['passed']:raise RuntimeError('Patched final video failed QA')
    ep=p.read_json(source/'episode.json')
    p.run([p.PY,'scripts/build_publish_package.py','--script',source/'script.txt','--scene',out/'scene_plan.fitted.json','--video',out/'final_video.mp4','--out-dir',out,'--hook',ep['hook'],'--episode',source/'episode.json','--part',str(ep['part']),'--question',ep['question']])
    state.update(produced=True,review_pending=True,scene_patch_at=datetime.now().isoformat());p.write_json(out/'state.json',state)
    p.run([p.PY,'scripts/prepare_story_review.py',out])


if __name__=='__main__':patch(sys.argv[1],[int(v) for v in sys.argv[2].split(',')])
