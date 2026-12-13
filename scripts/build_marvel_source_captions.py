#!/usr/bin/env python3
"""Measured local-ASR word timing captions for the original source audio."""
import json
import re
from pathlib import Path
from PIL import ImageFont

ROOT=Path(__file__).resolve().parents[1]
WORK=ROOT/'output/marvel_details_roblox'

def ts(t):
    c=round(t*100);return f'{c//360000}:{c//6000%60:02d}:{c//100%60:02d}.{c%100:02d}'

def main():
    words=json.loads((WORK/'source_word_timings.json').read_text())
    fixed=[];i=0
    fixes={'vast':'Bast','dummy':'Dum-E','toby':'Tobey','abijan':'Abidjan','rumlo':'Rumlow','chachala':"T'Challa",'sacar':'Sakaar'}
    while i<len(words):
        w=dict(words[i]);raw=w['text'];plain=re.sub(r'[^a-z]','',raw.lower())
        if i+1<len(words):
            pair=(plain,re.sub(r'[^a-z]','',words[i+1]['text'].lower()))
            joined={('build','snipes'):'Bilgesnipes',('build','snipe'):'Bilgesnipe',('star','lord'):'Star-Lord',('kamar','taj'):'Kamar-Taj'}.get(pair)
            if joined:
                w['text']=joined+re.sub(r'[A-Za-z\-]','',words[i+1]['text']);w['end']=words[i+1]['end'];fixed.append(w);i+=2;continue
        for a,b in fixes.items():
            if plain==a or plain==a+'s':w['text']=re.sub(a,b,raw,flags=re.I);break
        if 702.7<=w['start']<=705:
            replacement={'love':'I','our':'never','unit':'yielded'}.get(plain)
            if replacement:w['text']=replacement+re.sub(r'[A-Za-z]','',raw)
        w['end']=max(w['start']+.02,w['end']);fixed.append(w);i+=1
    (WORK/'source_word_timings.corrected.json').write_text(json.dumps(fixed,indent=2))
    (WORK/'script.txt').write_text(' '.join(w['text'] for w in fixed)+'\n')
    chunks=[];chunk=[]
    for w in fixed:
        if chunk and (len(chunk)>=3 or len(' '.join(x['text'] for x in chunk+[w]))>26 or w['start']-chunk[-1]['end']>.4):chunks.append(chunk);chunk=[]
        chunk.append(w)
        if re.search(r'[.!?]$',w['text']):chunks.append(chunk);chunk=[]
    if chunk:chunks.append(chunk)
    header='''[Script Info]
ScriptType: v4.00+
PlayResX: 1080
PlayResY: 1920
WrapStyle: 2
ScaledBorderAndShadow: yes
[V4+ Styles]
Format: Name, Fontname, Fontsize, PrimaryColour, SecondaryColour, OutlineColour, BackColour, Bold, Italic, Underline, StrikeOut, ScaleX, ScaleY, Spacing, Angle, BorderStyle, Outline, Shadow, Alignment, MarginL, MarginR, MarginV, Encoding
Style: Main,Arial,80,&H0000DFFF,&H00FFFFFF,&H00101820,&H90000000,-1,0,0,0,100,100,0,0,1,6,2,2,80,140,400,1
[Events]
Format: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text
'''
    lines=[header]
    for chunk in chunks:
        start=chunk[0]['start'];end=min(860.65,max(chunk[-1]['end'],start+.12));txt=' '.join(w['text'].upper() for w in chunk)
        size=80
        while size>52 and ImageFont.truetype('/System/Library/Fonts/Supplemental/Arial Bold.ttf',size).getlength(txt)>810:size-=2
        parts=[]
        for k,w in enumerate(chunk):
            nxt=chunk[k+1]['start'] if k+1<len(chunk) else end
            parts.append('{\\k'+str(max(1,round((nxt-w['start'])*100)))+'}'+w['text'].upper())
        lines.append(f'Dialogue: 0,{ts(start)},{ts(end)},Main,,0,0,0,,{{\\fs{size}}}'+ ' '.join(parts))
    backup=WORK/'replication_original_captions.ass'
    if not backup.exists():backup.write_bytes((WORK/'captions.ass').read_bytes())
    (WORK/'captions.ass').write_text('\n'.join(lines)+'\n')
    print(f'Built {len(chunks)} short karaoke chunks from {len(fixed)} measured words; original source audio retained')

if __name__=='__main__':main()
