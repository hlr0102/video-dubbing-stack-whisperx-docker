import os
from fastapi import FastAPI
from pydantic import BaseModel
from faster_whisper import WhisperModel
app=FastAPI(title="ASR (Faster-Whisper)")
model=WhisperModel(os.getenv("ASR_MODEL_SIZE","base"), device=os.getenv("ASR_DEVICE","cpu"), compute_type="int8")
class In(BaseModel): audio_path:str; language:str="auto"
@app.post("/asr")
def asr(i: In):
  segs, info = model.transcribe(i.audio_path, language=None if i.language=="auto" else i.language, vad_filter=True, beam_size=int(os.getenv("ASR_BEAM_SIZE","5")))
  out=[{"index":k,"start":float(s.start),"end":float(s.end),"lang": info.language,"text": s.text.strip()} for k,s in enumerate(segs)]
  return {"segments": out, "language": info.language}