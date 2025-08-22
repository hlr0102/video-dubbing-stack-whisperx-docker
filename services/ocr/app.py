import os,uuid,subprocess,json,re
from fastapi import FastAPI
from pydantic import BaseModel
import cv2,pytesseract
from difflib import SequenceMatcher
DATA_ROOT='/data'; app=FastAPI(title='OCR')
class In(BaseModel): video_path:str; lang_hint:str='eng'; fps: float=3.0; bottom_crop: float=0.4; out_dir: str|None=None
def to_srt_time(t): ms=int((t%1)*1000); s=int(t)%60; m=int(t/60)%60; h=int(t/3600); return f"{h:02d}:{m:02d}:{s:02d},{ms:03d}"
@app.post('/ocr_from_video')
def run(i: In):
 job=i.out_dir or os.path.join(DATA_ROOT,'ocr',str(uuid.uuid4())[:8]); os.makedirs(job, exist_ok=True)
 frames=os.path.join(job,'frames'); os.makedirs(frames, exist_ok=True)
 subprocess.run(['ffmpeg','-y','-i',i.video_path,'-vf',f'fps={i.fps}',os.path.join(frames,'f_%06d.jpg')],check=True,stdout=subprocess.PIPE,stderr=subprocess.PIPE)
 fs=sorted([f for f in os.listdir(frames) if f.endswith('.jpg')]); segs=[]; prev=''; start=0.0
 for n,fn in enumerate(fs):
  p=os.path.join(frames,fn); img=cv2.imread(p); h,w=img.shape[:2]; y0=int(h*(1.0-i.bottom_crop))
  roi=img[y0:h,0:w]; gray=cv2.cvtColor(roi, cv2.COLOR_BGR2GRAY)
  thr=cv2.adaptiveThreshold(gray,255,cv2.ADAPTIVE_THRESH_GAUSSIAN_C,cv2.THRESH_BINARY,31,15)
  txt=re.sub(r'\s+',' ',pytesseract.image_to_string(thr, lang=i.lang_hint, config='--psm 6').strip())
  ts=n/i.fps
  if txt:
   if not prev: prev=txt; start=ts
   else:
    from difflib import SequenceMatcher as SM
    if SM(None,prev,txt).ratio()<0.85:
      segs.append({'index':len(segs),'start':start,'end':ts,'text':prev}); prev=txt; start=ts
  else:
   if prev: segs.append({'index':len(segs),'start':start,'end':ts,'text':prev}); prev=''
 if prev: segs.append({'index':len(segs),'start':start,'end':(len(fs)-1)/i.fps,'text':prev})
 srt=os.path.join(job,'ocr.srt'); open(srt,'w',encoding='utf-8').write('\n\n'.join([f"{k+1}\n{to_srt_time(s['start'])} --> {to_srt_time(s['end'])}\n{s['text']}" for k,s in enumerate(segs)]))
 open(os.path.join(job,'ocr_segments.json'),'w',encoding='utf-8').write(json.dumps(segs,ensure_ascii=False,indent=2))
 return {'srt_path': srt, 'segments_count': len(segs), 'job_dir': job}
