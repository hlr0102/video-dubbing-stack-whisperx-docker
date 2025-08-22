import os
from fastapi import FastAPI
from pydantic import BaseModel
import whisperx
DEVICE=os.getenv('ASR_DEVICE','cpu'); MODEL=os.getenv('ASR_MODEL_NAME','large-v3'); CT=os.getenv('ASR_COMPUTE_TYPE','int8')
app=FastAPI(title='ASR (WhisperX)'); M=None
def load():
 global M
 if M is None:
  print('[whisperx] load', MODEL, DEVICE, CT, flush=True)
  M=whisperx.load_model(MODEL, DEVICE, compute_type=CT)
class In(BaseModel): audio_path:str; language:str='auto'
@app.on_event('startup')
def s(): load()
@app.post('/asr')
def asr(i: In):
 load(); audio=whisperx.load_audio(i.audio_path); res=M.transcribe(audio, batch_size=8)
 try:
  lang=res.get('language',None) or None
  am, md = whisperx.load_align_model(language_code=lang, device=DEVICE)
  aligned = whisperx.align(res['segments'], am, md, audio, DEVICE)
  us=aligned['segments']; l=lang or res.get('language','auto')
 except Exception as e:
  print('[whisperx] align skip', e, flush=True); us=res['segments']; l=res.get('language','auto') or 'auto'
 segs=[{'index':k,'start':float(s['start']),'end':float(s['end']),'lang': l,'text': s['text'].strip()} for k,s in enumerate(us)]
 return {'segments': segs, 'language': l}
