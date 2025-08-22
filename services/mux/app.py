import os,subprocess
from fastapi import FastAPI
from pydantic import BaseModel
from typing import List, Optional
from pydub import AudioSegment
app=FastAPI(title='Mux')
class ExtractIn(BaseModel): video_path:str; audio_path: Optional[str]=None
class SegAudio(BaseModel): index:int; path:str; start:float; end:float
class StitchIn(BaseModel): segments_audio: List[SegAudio]; out_path:str; sample_rate:int=48000; channels:int=1
class Subtitle(BaseModel): type:str; path: Optional[str]=None; content: Optional[str]=None; lang: Optional[str]=None
class MuxIn(BaseModel): video_path:str; audio_path:str; subtitle: Optional[Subtitle]=None; burn_subtitle: bool=True; replace_original_audio: bool=True; out_path:str
@app.post('/extract-audio')
def ea(i: ExtractIn):
 out=i.audio_path or os.path.join(os.path.dirname(i.video_path),'audio.wav')
 subprocess.run(['ffmpeg','-y','-i',i.video_path,'-vn','-ac','1','-ar','16000','-c:a','pcm_s16le',out],check=True,stdout=subprocess.PIPE,stderr=subprocess.PIPE)
 return {'audio_path': out}
@app.post('/stitch')
def st(i: StitchIn):
 segs=sorted(i.segments_audio, key=lambda x:x.start); total=int(max([s.end for s in segs])*1000)+200
 base=AudioSegment.silent(duration=total, frame_rate=i.sample_rate).set_channels(i.channels)
 for s in segs:
  a=AudioSegment.from_file(s.path)
  if a.frame_rate!=i.sample_rate: a=a.set_frame_rate(i.sample_rate)
  if a.channels!=i.channels: a=a.set_channels(i.channels)
  base=base.overlay(a, position=int(s.start*1000))
 out=i.out_path; os.makedirs(os.path.dirname(out), exist_ok=True)
 base.export(out, format='mp3' if out.endswith('.mp3') else 'wav')
 return {'audio_path': out, 'duration_ms': len(base)}
@app.post('/mux')
def mx(i: MuxIn):
 cmd=['ffmpeg','-y','-i',i.video_path,'-i',i.audio_path]
 if i.replace_original_audio: cmd+=['-map','0:v:0','-map','1:a:0','-c:v','copy','-c:a','aac','-b:a','192k']
 else: cmd+=['-map','0:v:0','-map','0:a:0','-map','1:a:0','-c:v','copy','-c:a','aac']
 if i.subtitle and i.subtitle.path and os.path.exists(i.subtitle.path) and i.burn_subtitle:
  cmd+=['-vf', f'subtitles={i.subtitle.path}']
 cmd+=['-shortest', i.out_path]
 subprocess.run(cmd, check=True, stdout=subprocess.PIPE, stderr=subprocess.PIPE)
 return {'video_path': i.out_path}
