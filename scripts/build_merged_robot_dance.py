#!/usr/bin/env python3
"""Recreate the two uploaded robot-dance clips with original audio and Roblox-style animation."""
import json, shutil, subprocess
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
OUT=ROOT/'output/merged_roblox'

def main():
    OUT.mkdir(parents=True,exist_ok=True)
    sources=json.loads((OUT/'sources.json').read_text())
    durations=[15.2,649/30]
    total=sum(durations)
    actor=dict(id='robot_dancer',role='young_man',robloxHead=True,sleeveless=True,color='#ba875f',skin='#ba875f',pants='#202d36',hair='#191b20',face='roblox_chill',animation='robot_dance')
    scenes=[]
    for i,d in enumerate(durations):
        a=dict(actor,position=[0,0,-3.8 if i else 0],rotation=0,danceMode='approach' if i else 'pose',danceShorts=bool(i))
        scenes.append(dict(start=0 if i==0 else durations[0],duration=d,environment='story',background='#91cce5' if i else '#c6d7d9',bgStrength=0.6,sunEnergy=2.1,fillEnergy=1.0,rimEnergy=280,camera='interior',cameraPosition=[0,4.1,12.8 if i else 11.8],cameraTarget=[0,2.9,0],fov=46,props=[dict(type='robot_dance_set',location='yard' if i else 'room')],actors=[a],sfx='none'))
    plan=dict(title='Robot Dance — Two Clips, Roblox Style',duration=total,background='#91cce5',scenes=scenes)
    (OUT/'scene_plan.json').write_text(json.dumps(plan,indent=2))
    (OUT/'script.txt').write_text('Roblox-style recreation of the two supplied robot-dance videos, in upload order.\nOriginal source audio retained; no replacement narration.\nClip 1 (0–15.2s): indoor robot dance, shoulder isolations and side turns.\nClip 2 (15.2–36.833s): outdoor robot walk towards the camera.\nOn-screen comments: “parang totoong robot”; “ang galing parang robot talaga”.\n')
    header='''[Script Info]
ScriptType: v4.00+
PlayResX: 1080
PlayResY: 1920
WrapStyle: 2
ScaledBorderAndShadow: yes
[V4+ Styles]
Format: Name, Fontname, Fontsize, PrimaryColour, SecondaryColour, OutlineColour, BackColour, Bold, Italic, Underline, StrikeOut, ScaleX, ScaleY, Spacing, Angle, BorderStyle, Outline, Shadow, Alignment, MarginL, MarginR, MarginV, Encoding
Style: Comment,Arial,42,&H00232323,&H00232323,&H00FFFFFF,&H00FFFFFF,-1,0,0,0,100,100,0,0,3,16,0,8,100,100,180,1
Style: Label,Arial,27,&H00FFFFFF,&H00FFFFFF,&H00232B35,&H80232B35,-1,0,0,0,100,100,2,0,1,2,0,2,80,80,110,1
[Events]
Format: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text
'''
    header+='Dialogue: 0,0:00:00.00,0:00:15.20,Comment,,0,0,0,,parang totoong robot\n'
    header+='Dialogue: 0,0:00:15.20,0:00:36.83,Comment,,0,0,0,,ang galing parang\\Nrobot talaga\n'
    header+='Dialogue: 0,0:00:00.00,0:00:36.83,Label,,0,0,0,,ROBLOX STYLE\n'
    (OUT/'captions.ass').write_text(header)
    for name in ['scene_plan.json','script.txt']:
        dest=ROOT/name
        backup=OUT/f'previous_{name}'
        if dest.exists() and not backup.exists():shutil.copy2(dest,backup)
        shutil.copy2(OUT/name,dest)
    inputs=[]
    for f in sources:inputs+=['-i',f]
    filt=f'[0:a]aresample=48000,apad,atrim=0:{durations[0]},asetpts=PTS-STARTPTS[a0];[1:a]aresample=48000,apad,atrim=0:{durations[1]},asetpts=PTS-STARTPTS[a1];[a0][a1]concat=n=2:v=0:a=1[a]'
    subprocess.run(['ffmpeg','-v','error','-y',*inputs,'-filter_complex',filt,'-map','[a]','-c:a','pcm_s16le',str(OUT/'original_audio.wav')],check=True)
    print(f'Prepared {total:.3f}s remake.')
if __name__=='__main__':main()
