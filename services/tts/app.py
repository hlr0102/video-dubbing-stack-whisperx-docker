import os,base64,json,uuid
from fastapi import FastAPI
from pydantic import BaseModel
from tencentcloud.common import credential
from tencentcloud.tts.v20190823 import tts_client, models as tts_models
app=FastAPI(title='TTS (Tencent)')
def tts(text, session_id, voice_type, sample_rate=16000, codec='mp3'):
  cred=credential.Credential(os.getenv('TENCENT_CLOUD_SECRET_ID',''), os.getenv('TENCENT_CLOUD_SECRET_KEY',''))
  cli=tts_client.TtsClient(cred, os.getenv('TENCENT_TTS_REGION','ap-shanghai'))
  req=tts_models.TextToVoiceRequest(); params={'Text':text,'SessionId':session_id,'ModelType':1,'VoiceType': voice_type,'SampleRate':sample_rate,'Codec':codec,'EnableSubtitle':False}
  req.from_json_string(json.dumps(params, ensure_ascii=False)); resp=cli.TextToVoice(req); return base64.b64decode(resp.Audio)
class Seg(BaseModel): index:int; start:float; end:float; text:str; speaker: str|None=None
class In(BaseModel): segments:list[Seg]; lang:str; voice:str|None=None; speaker_map:dict={}; out_dir:str
@app.post('/synthesize_segments')
def syn(i: In):
 import os
 os.makedirs(i.out_dir, exist_ok=True); r=[]
 default=int(os.getenv('TENCENT_TTS_VOICE_TYPE','101002'))
 for s in i.segments:
  vt = int(i.speaker_map.get(s.speaker, default)) if s.speaker else default
  audio=tts(s.text.strip() or ' ', str(uuid.uuid4()), vt)
  p=os.path.join(i.out_dir, f'seg_{s.index:04d}.mp3')
  open(p,'wb').write(audio); r.append({'index':s.index,'path':p,'start':s.start,'end':s.end})
 return {'segments_audio': r}
