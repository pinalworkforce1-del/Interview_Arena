from pathlib import Path
import re, sys, shutil
root=Path(sys.argv[1] if len(sys.argv)>1 else 'restored/dist')
app=root/'app.js'; index=root/'index.html'
s=app.read_text()
def one(old,new):
    global s
    if s.count(old)!=1: raise SystemExit('Native integration signature changed: '+old[:100])
    s=s.replace(old,new,1)
one('function render(){const s=scenes[state.scene]', 'function render(){if(window.IAClassic?.active())return;const s=scenes[state.scene]')
one("function loadLocal(){try{return {...cloneInitial(),...JSON.parse(localStorage.getItem(STORAGE_KEY)||'{}')}}catch{return cloneInitial()}}", """function accountKey(){return STORAGE_KEY+':'+(getStoredSession()?.user?.id||'guest')}
function loadLocal(){try{const id=getStoredSession()?.user?.id;const scoped=JSON.parse(localStorage.getItem(accountKey())||'null');const legacy=JSON.parse(localStorage.getItem(STORAGE_KEY)||'null');const owned=scoped||(id&&legacy?.accountId===id?legacy:null);return {...cloneInitial(),...owned}}catch{return cloneInitial()}}
function cacheNative(){try{const id=getStoredSession()?.user?.id;state.accountId=id||null;localStorage.setItem(accountKey(),JSON.stringify(state));if(id)localStorage.setItem(STORAGE_KEY,JSON.stringify(state))}catch(_){}}""")
# Preserve the existing native offline hooks, including markSynced.
one("localStorage.setItem(STORAGE_KEY,JSON.stringify(state));window.LevelUpOfflineProgress?.save", "cacheNative();window.LevelUpOfflineProgress?.save")
start=s.index('async function initCloud()')
end=s.index('render();initCloud();',start)
s=s[:start]+"""let cloudHydrated=false, cloudChain=Promise.resolve();
async function initCloud(){
 const session=getStoredSession();
 if(!session?.access_token||!session?.user?.id){cloud.status='local';render();return}
 cloud={status:'syncing',user:session.user,token:session.access_token};
 participantName=session.user?.user_metadata?.display_name||session.user?.user_metadata?.full_name||participantName;
 try{
  const headers={apikey:SUPABASE_KEY,Authorization:`Bearer ${cloud.token}`};
  const [profileRes,progressRes]=await Promise.all([
    fetch(`${SUPABASE_URL}/rest/v1/profiles?select=display_name&user_id=eq.${session.user.id}`,{headers}),
    fetch(`${SUPABASE_URL}/rest/v1/module_progress?select=journey_state,xp,is_complete,completed_at,started_at,updated_at&user_id=eq.${session.user.id}&module_id=eq.${MODULE_ID}`,{headers})
  ]);
  if(profileRes.ok){const p=await profileRes.json();participantName=p[0]?.display_name||participantName}
  if(!progressRes.ok)throw Error('Could not load saved progress');
  const rows=await progressRes.json(),row=rows[0];
  if(row){
    const remote={...cloneInitial(),...row.journey_state,xp:Math.max(Number(row.xp)||0,Number(row.journey_state?.xp)||0),complete:row.is_complete===true||row.journey_state?.complete===true,completedAt:row.completed_at||row.journey_state?.completedAt,startedAt:row.journey_state?.startedAt||row.started_at,savedAt:row.journey_state?.savedAt||row.updated_at};
    // Only merge cache belonging to this account or the same previously synced journey.
    let owned=null;
    try{owned=JSON.parse(localStorage.getItem(accountKey())||'null');const legacy=JSON.parse(localStorage.getItem(STORAGE_KEY)||'null');if(legacy&&(legacy.accountId===session.user.id||(legacy.startedAt&&legacy.startedAt===remote.startedAt)))owned=owned?IAProgress.mergeCloud(owned,legacy):legacy}catch(_){}
    state=owned?IAProgress.mergeCloud(owned,remote):remote;
  }
  state.scene=Math.max(0,Math.min(11,Number(state.scene)||0));cloudHydrated=true;cacheNative();cloud.status='synced';render();
 }catch(_){cloud.status='offline';render()}
}
function scheduleCloudSync(){if(!cloud.token||!cloud.user||!cloudHydrated)return;clearTimeout(syncTimer);syncTimer=setTimeout(syncCloud,700)}
function syncCloud(){
 if(!cloudHydrated||!cloud.token||!cloud.user)return Promise.resolve();
 cloudChain=cloudChain.catch(()=>{}).then(async()=>{
  cloud.status='syncing';
  if(state.complete&&!state.completedAt)state.completedAt=state.savedAt||new Date().toISOString();
  const body={user_id:cloud.user.id,module_id:MODULE_ID,journey_state:state,xp:state.xp,is_complete:state.complete,started_at:state.startedAt,completed_at:state.complete?state.completedAt:null,updated_at:new Date().toISOString()};
  try{const res=await fetch(`${SUPABASE_URL}/rest/v1/module_progress?on_conflict=user_id,module_id`,{method:'POST',headers:{apikey:SUPABASE_KEY,Authorization:`Bearer ${cloud.token}`,'Content-Type':'application/json',Prefer:'resolution=merge-duplicates,return=minimal'},body:JSON.stringify(body)});cloud.status=res.ok?'synced':'offline';if(res.ok)window.LevelUpOfflineProgress?.markSynced(MODULE_ID)}catch(_){cloud.status='offline'}
 });return cloudChain;
}
window.IAClassic.start();
"""
# Guard the existing native return action: save before leaving.
one("if(state.scene===scenes.length-1){location.href=PORTAL;return}", "if(state.scene===scenes.length-1){window.IAClassic.leave(false);return}")
app.write_text(s)
h=index.read_text()
if '<div id="app"></div>' not in h:raise SystemExit('Native app container changed')
h=h.replace('<div id="app"></div>', '''<div id="ia-view-bar" role="group" aria-label="Interview Arena learning environment"><button id="ia-city" disabled>← Opportunity City</button><div class="ia-view-options"><button id="ia-immersive" aria-pressed="false" disabled>Immersive</button><button id="ia-classic" aria-pressed="false" disabled>Classic</button></div><span id="ia-view-status" role="status">Loading shared learning progress…</span></div><div id="app"></div><div id="ia-frame-host" hidden></div>''',1)
h=h.replace('</head>', '''<style>#ia-view-bar{display:flex;align-items:center;justify-content:space-between;flex-wrap:wrap;gap:8px;padding:8px 18px;background:#132d40;color:#fff;font:14px system-ui,sans-serif;position:relative;z-index:50}#ia-view-bar button{border:1px solid #7494a4;color:#fff;background:#183b50;border-radius:8px;padding:7px 11px;cursor:pointer;font:600 13px system-ui,sans-serif}#ia-view-bar button[aria-pressed=true]{background:#d8f1e9;color:#154d47;border-color:#d8f1e9}#ia-view-bar button:disabled{opacity:.5}#ia-view-bar button:focus-visible{outline:3px solid #ffcf72}#ia-view-status{font-size:12px;color:#dbe9ef}.ia-view-options{display:flex;gap:5px}#ia-frame-host[hidden],#app[hidden]{display:none!important}#ia-frame-host iframe{display:block;border:0;width:100%;height:calc(100dvh - 56px);background:#edf2f5}.ia-classic-mode{margin:0;background:#edf2f5!important;overflow:hidden}@media(max-width:560px){#ia-view-bar{padding:7px 10px}#ia-view-status{flex-basis:100%}#ia-frame-host iframe{height:calc(100dvh - 91px)}}
.ia-classic-mode{display:flex;flex-direction:column;height:100dvh;background:#070c20!important}
.ia-classic-mode #ia-view-bar{background:#080d1c;color:#eef8ff;border-bottom:1px solid #263c51;flex-shrink:0}
.ia-classic-mode #ia-view-bar button{background:#10243a;color:#d9e5ef;border-color:#3b5870}
.ia-classic-mode #ia-view-bar button[aria-pressed=true]{background:#81e8d4;color:#062b2e;border-color:#81e8d4}
.ia-classic-mode #ia-view-bar button:focus-visible{outline-color:#f0c477}
.ia-classic-mode #ia-frame-host{flex:1 1 0;min-height:0;width:100%}
.ia-classic-mode #ia-frame-host iframe{height:100%;background:#070c20}
</style></head>''',1)
h=h.replace('<script src="app.js"></script>','<script src="classic-progress.js"></script><script src="classic-host.js"></script><script src="app.js"></script>',1)
index.write_text(h)
# Preserve current native Jacqueline route and make it flush the shared journey.
for p in root.glob('level-up-standard.*.js'):
    t=p.read_text()
    old="location.href='https://pinalworkforce1-del.github.io/Level_Up_Portal/career-tree-next/ready-2-work/live-interview-pilot.html?source=interview-arena';"
    if old not in t:raise SystemExit('Native mock link changed')
    p.write_text(t.replace(old,'window.IAClassic.leave(true);',1))
# Build the production child from the approved preview instead of maintaining a fork.
c=Path('classic-media-test.html').read_text()
def edit(old,new):
    global c
    if c.count(old)!=1:raise SystemExit('Classic integration signature changed: '+old[:100])
    c=c.replace(old,new,1)
c=re.sub(r'<section class="media-qa no-print".*?</section>','',c,count=1)
c=re.sub(r'<dialog id="confirmReset">.*?</dialog>','',c,count=1)
edit("const STORAGE_KEY='level-up-interview-arena-classic-media-test-v1:'+((readMediaSession()?.user?.id)||'guest');","const LIVE_CHANNEL='levelup-ia-classic-v1',LIVE_NONCE=location.hash.slice(1);let liveReady=false,liveSeq=0;function liveSend(type,data={}){if(parent!==window)parent.postMessage({channel:LIVE_CHANNEL,nonce:LIVE_NONCE,type,...data},location.origin)}")
c=re.sub(r"try\{let saved=JSON\.parse\(localStorage\.getItem\(STORAGE_KEY\).*?catch\(e\)\{storageWarning=true\}",'',c,count=1)
edit("const save=()=>{state.savedAt=new Date().toISOString();try{localStorage.setItem(STORAGE_KEY,JSON.stringify(state))}catch(e){storageWarning=true}};", "const save=()=>{state.savedAt=new Date().toISOString();if(liveReady)liveSend('save',{seq:++liveSeq,snapshot:state})};")
c=re.sub(r'<div class="sidefooter"><button onclick="document\.getElementById\(.*?</button><p class="small" style="margin:8px 0 0">Standalone playtest · no live account data</p></div>','',c,count=1)
if 'Reset playtest progress' in c:raise SystemExit('Preview reset still rendered')
edit('Private media test · progress saved only in this preview on your device. Live Level Up progress is not affected.','Your progress is shared with Immersive Interview Arena.')
edit('<p class="small">The live experience will be enabled during integration.</p>', '<p class="small">A verified completed interview can earn the practice credit once. You may practice again at any time.</p>')
edit('<button class="secondary" onclick="showCapstoneDetails()">See how the mock interview works</button>', """<button class="primary" onclick="launchMock()">'+(state.earned.includes('mock-interview')?'Practice again':'Start mock interview')+'</button> <button class="secondary" onclick="showCapstoneDetails()">See how the mock interview works</button><p id="mockStatus" role="status" class="small"></p>""")
edit('<span class="tag gold">200 Learning Points</span></div><div class="feedback">',"""<span class="tag gold">'+(state.earned.includes('mock-interview')?'✓ 200 Learning Points earned':'200 Learning Points')+'</span></div><div class="feedback">""")
edit("function showCapstoneDetails(){","function launchMock(){if(!state.complete)return;save();liveSend('mock')}\nfunction showCapstoneDetails(){")
# Remove preview-only reset implementation.
c=re.sub(r'function resetPreview\(\)\{.*?\}\n','',c,count=1)
edit("render();\n</script>", """window.addEventListener('message',e=>{
 if(e.origin!==location.origin||e.source!==parent)return;
 const m=e.data;if(!m||m.channel!==LIVE_CHANNEL||m.nonce!==LIVE_NONCE)return;
 if(m.type==='init'&&!liveReady){state={...blank(),...m.snapshot,settings:{...blank().settings,...m.snapshot.settings}};liveReady=true;render(true)}
 else if(m.type==='status'){const el=document.getElementById('mockStatus');if(el)el.textContent=m.text}
});
if(parent!==window&&LIVE_NONCE)liveSend('ready');else document.getElementById('main').innerHTML='<section class="panel"><h2>Open Interview Arena through Level Up</h2><a href="./">Return to Interview Arena</a></section>';
</script>""")
if "localStorage.setItem(STORAGE_KEY" in c:raise SystemExit('Classic writes a separate cache')
(root/'classic-course.html').write_text(c)
for name in ['classic-progress.js','classic-host.js']:shutil.copyfile(name,root/name)
# The offline worker uses cached script paths even when the HTML is fresh.
# New versioned paths avoid mixing an older cached native app with the new host.
import os
version=os.environ.get('GITHUB_SHA','local')[:12]
h=index.read_text()
for name in ['app.js','classic-progress.js','classic-host.js']:
    stem=Path(name).stem
    versioned=f'{stem}.{version}.js'
    shutil.copyfile(root/name,root/versioned)
    tag=f'<script src="{name}">'
    if h.count(tag)!=1:raise SystemExit('Missing script tag: '+name)
    h=h.replace(tag,f'<script src="{versioned}">',1)
index.write_text(h)
print('Built shared Interview Arena Classic and Immersive routes')
