from typing import Literal
from pydantic import BaseModel,Field,model_validator,ConfigDict

class JobRequest(BaseModel):
    model_config=ConfigDict(extra='forbid',allow_inf_nan=False)
    kind:Literal['simulation','optimization','benchmark','camera','retiming','service_road','emergency','emergency_validation']
    junction:Literal['silk_board','marathahalli']='silk_board'
    algorithm:Literal['ga','qiea']='ga'
    plan:Literal['btp','webster','equal','custom']='btp'
    greens:list[int]|None=None
    seed:int=Field(default=101,ge=0,le=2147483647)
    scale:float=Field(default=1.,ge=.05,le=2.)
    duration:int=Field(default=1800,ge=60,le=1800)
    population:int=Field(default=10,ge=3,le=20)
    generations:int=Field(default=8,ge=1,le=20)
    source_id:str=Field(default='reference',pattern=r'^(reference|[a-f0-9]{32})$')
    detector:Literal['yolo','dfine','dfine_nano','ensemble']='yolo'
    every:int=Field(default=5,ge=1,le=60)
    max_seconds:int=Field(default=120,ge=1,le=120)
    confidence:float=Field(default=.30,ge=.05,le=.95)
    line_y:float=Field(default=.88,ge=.05,le=.95)
    camera_job_id:str|None=Field(default=None,pattern=r'^[a-f0-9]{32}$')
    level:Literal['low','surge']='low'
    svc_split:float=Field(default=.15,ge=0,le=1)
    controller:Literal['baseline','priority_norec','priority_rec']='priority_rec'
    scenario:Literal['balanced','heavy','asymmetric']='balanced'
    @model_validator(mode='after')
    def constraints(self):
        if self.greens is not None:
            n=3 if self.junction=='silk_board' else 2
            if len(self.greens)!=n or any(not 7<=g<=140 for g in self.greens):raise ValueError(f'Expected {n} greens, each between 7 and 140 seconds')
        if self.plan=='custom' and self.greens is None:raise ValueError('Custom plan requires greens')
        if self.kind=='retiming' and not self.camera_job_id:raise ValueError('Retiming requires a completed camera job')
        if self.kind=='service_road' and self.junction!='silk_board':raise ValueError('Service road belongs to Silk Board')
        return self
