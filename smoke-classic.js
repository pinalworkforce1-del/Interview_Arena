/* Test harness injected only into branch QA's locally served build. No actual accounts or network. */
(function(){
 const assert=(ok,msg)=>{if(!ok)throw Error(msg)};
 const authKey='sb-dnijrzotfyvmmnmueknk-auth-token';
 localStorage.setItem(authKey,JSON.stringify({access_token:'qa-fake-token',user:{id:'qa-user',user_metadata:{}}}));
 localStorage.setItem('level-up-home-world-v1','alternate');
 let remote={scene:1,xp:25,earned:['entry','phone'],done:['entry','phone'],answers:{phone:[1]},flips:[],videos:[],reflection:{},narrationDone:['entry'],complete:false,savedAt:'2026-12-24T00:00:00Z',startedAt:'2026-12-24T00:00:00Z'};
 window.fetch=async(url,opts={})=>{
  if(String(url).includes('/rest/v1/profiles'))return new Response('[]',{status:200});
  if(String(url).includes('/rest/v1/module_progress')){
   if(opts.method==='POST'){remote=JSON.parse(opts.body).journey_state;return new Response('',{status:201})}
   return new Response(JSON.stringify([{journey_state:remote,xp:remote.xp,is_complete:remote.complete,updated_at:remote.savedAt}]),{status:200});
  }
  return new Response('{}',{status:401});
 };
 const wait=ms=>new Promise(r=>setTimeout(r,ms));
 async function until(fn,label){for(let i=0;i<150;i++){let v;try{v=fn()}catch(_){}if(v)return v;await wait(50)}throw Error('Timed out: '+label)}
 const child=()=>document.querySelector('#ia-frame-host iframe')?.contentDocument;
 const btn=(doc,txt)=>Array.from(doc.querySelectorAll('button')).find(b=>b.textContent.trim().includes(txt));
 const click=(doc,txt)=>{const b=btn(doc,txt);assert(b&&!b.disabled,'Expected enabled button: '+txt);b.click()};
 const title=(text)=>until(()=>child()?.querySelector('h1')?.textContent===text,text);
 const points=()=>child()?.getElementById('pointTotal')?.textContent;
 const run=async()=>{
  await title('Recognize opportunities');assert(points()==='25','Prior saved points restored');
  click(child(),'Check email and voicemail regularly');click(child(),'Return employer messages promptly');click(child(),'Check my answer');click(child(),'Continue →');
  await title('Respond to the invitation');assert(points()==='50','Awareness adds 25 points');
  assert(btn(child(),'Hello, this is Alex. Thank you for calling.').disabled,'Previously completed phone preserved');
  click(child(),'Thank you for the invitation.');click(child(),'Check my answer');click(child(),'Continue →');
  await title('Prepare for your interview');assert(points()==='75','Invitation adds only email credit');
  click(child(),'Directions & route');assert(!btn(child(),'Keep Exploring'),'Keep Exploring initially hidden');click(child(),'Explore More');click(child(),'Keep Exploring');
  await until(()=>document.getElementById('ia-view-status').textContent!=='Loading shared learning progress…','host ready');await wait(150);
  document.getElementById('ia-immersive').click();await until(()=>document.querySelector('.progress-meta')?.textContent?.includes('85 XP'),'Immersive 85 XP');
  document.getElementById('ia-classic').click();await title('Prepare for your interview');assert(points()==='85','Classic 85 XP after switch');
  assert(btn(child(),'Directions & route').textContent.includes('Explored'),'Explored card preserved');
  await until(()=>remote.xp===85,'cloud save');assert(remote.done.includes('flip:route'),'Cloud recorded shared card');
 };
 window.addEventListener('DOMContentLoaded',()=>{run().then(()=>result('IA_CLASSIC_SMOKE_PASS')).catch(e=>result('IA_CLASSIC_SMOKE_FAIL '+e.stack))});
 function result(s){const p=document.createElement('pre');p.id='ia-classic-smoke';p.textContent=s;document.body.appendChild(p)}
})();
