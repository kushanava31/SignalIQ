import asyncio
import os
import time
import httpx
from .storage import now

POINTS=[('Silk Board',12.9177099,77.6237863),('Marathahalli Bridge',12.9565787,77.7058686),('Hebbal Flyover',13.0428177,77.5904027),('KR Puram',13.0004,77.677299),('Electronic City',12.8452145,77.6601695),('Trinity Circle (MG Road)',12.97303,77.6168395)]
cache=None;expires=0.;lock=asyncio.Lock()

async def live():
    global cache,expires
    key=os.getenv('TOMTOM_API_KEY','')
    if not key:return {'configured':False,'points':[],'message':'Set TOMTOM_API_KEY in backend/.env to enable independent live readings'}
    async with lock:
        if cache and time.monotonic()<expires:return dict(cache,cached=True)
        async with httpx.AsyncClient(timeout=15) as client:
            async def query(point):
                name,lat,lon=point
                try:
                    r=await client.get('https://api.tomtom.com/traffic/services/4/flowSegmentData/absolute/10/json',params={'key':key,'point':f'{lat},{lon}','unit':'kmph'})
                    if r.status_code!=200:return {'name':name,'error':f'Provider HTTP {r.status_code}'}
                    f=r.json()['flowSegmentData'];speed=f['currentSpeed'];free=f['freeFlowSpeed']
                    return {'name':name,'lat':lat,'lon':lon,'currentSpeed':speed,'freeFlowSpeed':free,'congestion':round(100*(1-speed/free)) if free else None,'confidence':f.get('confidence'),'roadClosure':f.get('roadClosure'),'coordinates':f.get('coordinates'),'currentTravelTime':f.get('currentTravelTime'),'freeFlowTravelTime':f.get('freeFlowTravelTime')}
                except (httpx.HTTPError,KeyError,ValueError,TypeError):return {'name':name,'error':'Provider response unavailable or invalid'}
            points=await asyncio.gather(*(query(p) for p in POINTS))
        cache={'configured':True,'fetchedAt':now(),'points':points,'cached':False,'scope':'Estimated speeds on nearest road segments; not junction-wide or optimizer input'}
        expires=time.monotonic()+60
        return cache
