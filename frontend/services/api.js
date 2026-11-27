const base=(import.meta.env.VITE_API_BASE_URL||'/api').replace(/\/$/,'');
let token=sessionStorage.getItem('signaliq-token')||'';
export function setToken(value){token=value;sessionStorage.setItem('signaliq-token',value);}
export async function api(path,options={}){
 const headers={...options.headers};
 if(token)headers.Authorization=`Bearer ${token}`;
 if(options.body && !(options.body instanceof FormData))headers['Content-Type']='application/json';
 const controller=new AbortController();const timeout=setTimeout(()=>controller.abort(),options.body instanceof FormData?300000:30000);
 try{
  const response=await fetch(base+path,{...options,headers,signal:controller.signal});
  if(!response.ok){let detail;try{detail=(await response.json()).detail;}catch{detail=response.statusText;}
   throw new Error(Array.isArray(detail)?detail.map(e=>e.msg).join('; '):(detail||`HTTP ${response.status}`));}
  return await response.json();
 }catch(e){if(e.name==='AbortError')throw new Error('Request timed out. Check the backend connection.');throw e;}
 finally{clearTimeout(timeout);}
}
export async function download(path,filename){
 const response=await fetch(base+path,{headers:token?{Authorization:`Bearer ${token}`}:{}});
 if(!response.ok)throw new Error(`Download failed: HTTP ${response.status}`);
 const url=URL.createObjectURL(await response.blob());const a=document.createElement('a');a.href=url;a.download=filename;a.click();setTimeout(()=>URL.revokeObjectURL(url),1000);
}
export async function media(path){
 const response=await fetch(base+path,{headers:token?{Authorization:`Bearer ${token}`}:{}});
 if(!response.ok)throw new Error('Video is unavailable');return URL.createObjectURL(await response.blob());
}
