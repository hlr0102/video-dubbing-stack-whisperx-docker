import os,json,asyncio
from fastapi import FastAPI
from pydantic import BaseModel
from typing import List, Optional
from tencentcloud.common import credential
from tencentcloud.common.profile.client_profile import ClientProfile
from tencentcloud.common.profile.http_profile import HttpProfile
from tencentcloud.tmt.v20180321 import tmt_client, models as tmt_models
app=FastAPI(title='Translator')
def tc_client():
  cred=credential.Credential(os.getenv('TENCENT_CLOUD_SECRET_ID',''), os.getenv('TENCENT_CLOUD_SECRET_KEY',''))
  http=HttpProfile(endpoint=os.getenv('TENCENT_TMT_ENDPOINT','tmt.tencentcloudapi.com'))
  prof=ClientProfile(httpProfile=http); return tmt_client.TmtClient(cred, os.getenv('TENCENT_TMT_REGION','ap-shanghai'), prof)
def tc_batch(texts, src, tgt):
  c=tc_client(); req=tmt_models.TextTranslateBatchRequest()
  req.from_json_string(json.dumps({'SourceTextList':texts,'Source':src,'Target':tgt,'ProjectId':0}, ensure_ascii=False))
  return list(c.TextTranslateBatch(req).TargetTextList)
class Seg(BaseModel): index:int; start:float; end:float; lang:Optional[str]=None; text:str; speaker: Optional[str]=None
class In(BaseModel): segments: List[Seg]; target_lang:str; source_lang: Optional[str]='auto'
@app.post('/translate')
async def tr(i: In):
 outs = await asyncio.get_event_loop().run_in_executor(None, tc_batch, [s.text for s in i.segments], i.source_lang or 'auto', i.target_lang)
 r=[]
 for s,t in zip(i.segments, outs): d=s.dict(); d['text']=t; r.append(d)
 return {'segments': r}
