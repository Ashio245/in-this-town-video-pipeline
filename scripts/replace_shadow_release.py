"""One-time replacement of the two explicitly rejected shadow episode posts.

Requires a local visual review bound to the rendered video's SHA-256. Uploads
the rebuilt episode before retiring the exact original IDs; records each step.
Never repeats an upload whose outcome is uncertain.
"""
import argparse
import hashlib
import json
from datetime import datetime, timezone
from pathlib import Path

import requests
import api_publish as api
from pipeline import ROOT, Lock, load_env, read_json, write_json

OUT=ROOT/'output/replacements/002-shadows-story-fix'
OLD=ROOT/'output/batch/002-shadows-have-jobs'
TARGETS={'youtube':'aGAB32UrDDM','facebook':'1030391906779314'}
RECEIPT=OUT/'replacement_receipt.json'


def stamp(): return datetime.now(timezone.utc).isoformat()


def digest(path): return hashlib.sha256(path.read_bytes()).hexdigest()


def verify_new(platform, result):
    """Recheck public availability before touching an original post."""
    if platform=='youtube':
        vid=result['url'].rstrip('/').split('/')[-1]
        data=api._check(requests.get('https://www.googleapis.com/youtube/v3/videos',
                        params={'id':vid,'part':'status'},
                        headers={'Authorization':f'Bearer {api.yt_access_token()}'},timeout=30))
        return bool(data.get('items')) and data['items'][0]['status']['privacyStatus']=='public'
    vid=result['url'].rstrip('/').split('/')[-1]
    _,tok=api.fb_creds()
    data=api._check(requests.get(f'{api.GRAPH}/{vid}',params={'fields':'status'},
                    headers={'Authorization':f'Bearer {tok}'},timeout=30))
    status=data.get('status',{})
    return status.get('video_status')=='ready' and status.get('publishing_phase',{}).get('status')=='complete'


def main():
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument('--execute',action='store_true'); args=ap.parse_args()
    load_env()
    video=OUT/'final_video.mp4'
    review=read_json(OUT/'story_review.json',{})
    if not video.exists() or review.get('approved') is not True or review.get('video_sha256')!=digest(video):
        raise SystemExit('Replacement needs visual story review of this exact rendered video.')
    package=read_json(OUT/'publish_package.json',{})
    if not package: raise SystemExit('Missing replacement publish package.')
    old=read_json(OLD/'publish_results.json',{})
    for platform,vid in TARGETS.items():
        original=next(r for r in old['results'] if r['platform']==platform)
        if original['url'].rstrip('/').split('/')[-1]!=vid:
            raise SystemExit('Original post ID differs from the explicitly rejected release.')
    if not args.execute:
        print('Preflight OK: reviewed replacement and exact original IDs confirmed; no API writes.')
        return
    with Lock('publish'):
        state=read_json(RECEIPT,{'started_at':stamp(),'original_ids':TARGETS,'uploads':{},'retirement':{}})
        state['video_sha256']=digest(video)
        for platform in TARGETS:
            entry=state['uploads'].get(platform)
            if entry and entry.get('status')=='pending':
                raise SystemExit(f'{platform}: previous upload outcome uncertain; reconcile before retrying.')
            if not entry:
                state['uploads'][platform]={'status':'pending','at':stamp()};write_json(RECEIPT,state)
                result=api.PUBLISHERS[platform](video,package)
                state['uploads'][platform]={'status':'submitted','result':result,'at':stamp()}
                write_json(RECEIPT,state)
            result=state['uploads'][platform]['result']
            if not verify_new(platform,result):
                raise SystemExit(f'{platform}: replacement is not confirmed public/ready; original retained.')
            result['verified']=True;write_json(RECEIPT,state)
            print(f"Verified replacement {platform}: {result['url']}",flush=True)
        # Only now are both replacement posts confirmed live.
        write_json(OUT/'publish_results.json',{'published_at':stamp(),
                   'results':[v['result'] for v in state['uploads'].values()]})
        yt=state['retirement'].get('youtube',{})
        if yt.get('status')!='private':
            state['retirement']['youtube']={'status':'pending','at':stamp()};write_json(RECEIPT,state)
            headers={'Authorization':f'Bearer {api.yt_access_token()}'}
            api._check(requests.put('https://www.googleapis.com/youtube/v3/videos',params={'part':'status'},
                       headers=headers,json={'id':TARGETS['youtube'],'status':{'privacyStatus':'private'}},timeout=30))
            data=api._check(requests.get('https://www.googleapis.com/youtube/v3/videos',
                           params={'id':TARGETS['youtube'],'part':'status'},headers=headers,timeout=30))
            if not data.get('items') or data['items'][0]['status']['privacyStatus']!='private':
                raise SystemExit('Original YouTube visibility change not confirmed.')
            state['retirement']['youtube']={'status':'private','at':stamp(),'recoverable':True};write_json(RECEIPT,state)
        fb=state['retirement'].get('facebook',{})
        if fb.get('status')=='pending':
            raise SystemExit('Original Facebook removal outcome uncertain; reconcile receipt before retrying.')
        if fb.get('status')!='deleted':
            state['retirement']['facebook']={'status':'pending','at':stamp()};write_json(RECEIPT,state)
            _,token=api.fb_creds()
            data=api._check(requests.delete(f"{api.GRAPH}/{TARGETS['facebook']}",
                            headers={'Authorization':f'Bearer {token}'},timeout=30))
            if not (data is True or isinstance(data,dict) and data.get('success') is True):
                raise SystemExit('Original Facebook deletion not confirmed.')
            state['retirement']['facebook']={'status':'deleted','at':stamp(),'local_backup':str(OLD)}
            write_json(RECEIPT,state)
        old['replaced_at']=stamp()
        old['replacement_results']=str(OUT/'publish_results.json')
        old['original_post_retirement']=state['retirement']
        write_json(OLD/'publish_results.json',old)
        state['complete']=True;state['completed_at']=stamp();write_json(RECEIPT,state)
        print('Both replacements live. Old YouTube video private; old Facebook reel deleted. Local originals retained.')


if __name__=='__main__':main()
