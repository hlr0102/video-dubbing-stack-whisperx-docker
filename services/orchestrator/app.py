import os, uuid, json, shutil, subprocess
from fastapi import FastAPI, UploadFile, File, Form
from fastapi.staticfiles import StaticFiles
import httpx
DATA_ROOT="/data"; os.makedirs(DATA_ROOT, exist_ok=True)
ASR_URL=os.getenv("ASR_URL","http://asr:9001"); DIAR_URL=os.getenv("DIAR_URL","http://diarizer:9005")
TRANS_URL=os.getenv("TRANS_URL","http://translator:9002"); TTS_URL=os.getenv("TTS_URL","http://tts:9003")
MUX_URL=os.getenv("MUX_URL","http://mux:9004"); OCR_URL=os.getenv("OCR_URL","http://ocr:9006")
BASE_URL=os.getenv("OUTPUT_BASE_URL","http://localhost:9000/files")
app=FastAPI(title="Orchestrator"); app.mount("/files", StaticFiles(directory=DATA_ROOT), name="files")
def to_srt_time(t): ms=int((t%1)*1000); s=int(t)%60; m=int(t/60)%60; h=int(t/3600); return f"{h:02d}:{m:02d}:{s:02d},{ms:03d}"
def segments_to_srt(segs, key="text"):
  lines=[]; 
  for i,s in enumerate(segs,1): lines += [str(i), f"{to_srt_time(s['start'])} --> {to_srt_time(s['end'])}", s[key].strip(), ""]
  return "\n".join(lines)
def has_soft_subtitles(p):
  try:
    out=subprocess.run(["ffprobe","-v","error","-show_entries","stream=codec_type","-of","default=nw=1",p],stdout=subprocess.PIPE,text=True,check=True).stdout
    return "codec_type=subtitle" in out
  except: return False
@app.post("/process")
async def process(file: UploadFile=File(...), target_lang: str = Form(...), mode: str = Form("replace"), hardsub: bool = Form(True),
                  voice: str|None=Form(None), speaker_map: str|None=Form(None), enable_ocr: bool=Form(False), ocr_lang_hint: str|None=Form(None),
                  ocr_fps: float|None=Form(None), ocr_bottom_crop: float|None=Form(None)):
  job_id=str(uuid.uuid4())[:8]; job_dir=os.path.join(DATA_ROOT,"jobs",job_id); os.makedirs(job_dir, exist_ok=True)
  in_path=os.path.join(job_dir, file.filename or "input.mp4"); open(in_path,"wb").write(await file.read())
  import json as _j; spk_map=_j.loads(speaker_map) if speaker_map else {}
  async with httpx.AsyncClient(timeout=1800) as c:
    r=await c.post(f"{MUX_URL}/extract-audio", json={"video_path": in_path}); r.raise_for_status(); audio_path=r.json()["audio_path"]
    r=await c.post(f"{ASR_URL}/asr", json={"audio_path": audio_path, "language":"auto"}); r.raise_for_status(); segments=r.json()["segments"]
    r=await c.post(f"{DIAR_URL}/assign", json={"segments": segments}); r.raise_for_status(); segments=r.json()["segments"]
    orig_srt=segments_to_srt(segments); open(os.path.join(job_dir,"orig.srt"),"w",encoding="utf-8").write(orig_srt)
    ocr_srt_path=None
    if enable_ocr and not has_soft_subtitles(in_path):
      r=await c.post(f"{OCR_URL}/ocr_from_video", json={"video_path": in_path,"lang_hint": ocr_lang_hint or "eng","fps": float(ocr_fps or 3),"bottom_crop": float(ocr_bottom_crop or 0.4),"out_dir": job_dir}); r.raise_for_status(); ocr_srt_path=r.json().get("srt_path")
    r=await c.post(f"{TRANS_URL}/translate", json={"segments": segments,"target_lang": target_lang,"source_lang":"auto"}); r.raise_for_status(); seg_target=r.json()["segments"]
    target_srt=segments_to_srt(seg_target); target_srt_path=os.path.join(job_dir,"target.srt"); open(target_srt_path,"w",encoding="utf-8").write(target_srt)
    tts_dir=os.path.join(job_dir,"tts_segments")
    r=await c.post(f"{TTS_URL}/synthesize_segments", json={"segments":[{"index":s["index"],"start":s["start"],"end":s["end"],"text":s["text"],"speaker":s.get("speaker")} for s in seg_target],"lang": target_lang,"voice": voice,"speaker_map": spk_map,"out_dir": tts_dir}); r.raise_for_status(); seg_audio=r.json()["segments_audio"]
    stitched_path=os.path.join(job_dir,"tts_aligned.mp3")
    r=await c.post(f"{MUX_URL}/stitch", json={"segments_audio": seg_audio,"out_path": stitched_path}); r.raise_for_status()
    out_path=os.path.join(job_dir,"output.mp4")
    r=await c.post(f"{MUX_URL}/mux", json={"video_path": in_path,"audio_path": stitched_path,"subtitle":{"type":"srt","path": target_srt_path,"lang": target_lang},"burn_subtitle": bool(hardsub),"replace_original_audio": (mode=="replace"),"out_path": out_path}); r.raise_for_status()
  return {"finalVideoUrl": f"{os.getenv('OUTPUT_BASE_URL','http://localhost:9000/files')}/jobs/{job_id}/output.mp4","jobId": job_id}