from fastapi import FastAPI
from pydantic import BaseModel
from typing import List, Optional
app=FastAPI(title='Diarizer')
class Seg(BaseModel): index:int; start:float; end:float; lang:Optional[str]=None; text:str; speaker: Optional[str]=None
class In(BaseModel): segments: List[Seg]
@app.post('/assign')
def f(i: In):
 s=sorted(i.segments, key=lambda x:x.start)
 for k,seg in enumerate(s): seg.speaker=f'SPEAKER_{k%2}'
 return {'segments':[x.dict() for x in s]}
