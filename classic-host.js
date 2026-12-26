/* Same-origin frame: native app owns the account, cache and Supabase sync. */
(function(){
  'use strict';
  const channel='levelup-ia-classic-v1', worldKey='level-up-home-world-v1';
  let classic=false, frame=null, nonce='', seq=0, initialized=false, booted=false, started=false, busy=false;
  const by=id=>document.getElementById(id);
  const status=text=>{const el=by('ia-view-status');if(el)el.textContent=text};
  const syncStatus=()=>cloud.status==='synced'?'Saved to Level Up':cloud.status==='syncing'?'Saving progress…':cloud.status==='offline'?'Saved on this device · cloud unavailable': 'Saved on this device';
  const send=(type,data={})=>frame?.contentWindow?.postMessage({channel,nonce,type,...data},location.origin);
  function setButtons(){
    by('ia-immersive').setAttribute('aria-pressed',String(!classic));
    by('ia-classic').setAttribute('aria-pressed',String(classic));
    for(const id of ['ia-immersive','ia-classic','ia-city'])by(id).disabled=!booted||busy;
  }
  function preference(){try{return localStorage.getItem(worldKey)==='alternate'}catch{return false}}
  function selectMode(next,remember=true){
    if(remember)try{localStorage.setItem(worldKey,next?'alternate':'original')}catch{}
    classic=next;setButtons();
    if(classic){
      document.querySelectorAll('#app video,#app audio').forEach(v=>v.pause());
      by('app').hidden=true;by('app').innerHTML='';document.body.classList.add('ia-classic-mode');
      by('ia-frame-host').hidden=false;
      initialized=false;seq=0;nonce=crypto.randomUUID();
      frame=document.createElement('iframe');frame.title='Interview Arena Classic';frame.allow='autoplay; fullscreen';frame.src='./classic-course.html#'+nonce;
      by('ia-frame-host').replaceChildren(frame);status('Loading shared learning progress…');
      const current=frame;setTimeout(()=>{if(frame===current&&!initialized)status('Classic could not load. Switch to Immersive and back to retry.')},12000);
    }else{
      frame?.remove();frame=null;initialized=false;by('ia-frame-host').hidden=true;
      document.body.classList.remove('ia-classic-mode');by('app').hidden=false;
      modal=null;activeFlip=null;render();status(syncStatus());
    }
  }
  async function flush(){
    clearTimeout(syncTimer);
    if(cloud.token&&cloud.user){await syncCloud();return cloud.status==='synced'}
    return false;
  }
  async function leave(mock=false){
    if(busy)return;
    if(mock&&(!state.complete||!cloud.user||!navigator.onLine)){status('Complete Interview Arena and sign in online before starting the mock interview.');send('status',{text:'Complete the module and sign in online before starting live practice.'});return}
    busy=true;setButtons();status('Saving progress…');
    try{
      const synced=await flush();
      if(mock&&!synced){status('Progress has not synced. Try again when online.');send('status',{text:'Progress has not synced. Please try again when online.'});return}
      location.href=mock?'https://pinalworkforce1-del.github.io/Level_Up_Portal/career-tree-next/ready-2-work/live-interview-pilot.html?source=interview-arena':PORTAL;
    }finally{busy=false;setButtons()}
  }
  window.addEventListener('message',e=>{
    if(!frame||e.origin!==location.origin||e.source!==frame.contentWindow)return;
    const m=e.data;if(!m||m.channel!==channel||m.nonce!==nonce)return;
    if(m.type==='ready'&&!initialized){initialized=true;send('init',{snapshot:IAProgress.snapshot(state)});status(syncStatus())}
    else if(initialized&&m.type==='save'&&Number.isSafeInteger(m.seq)&&m.seq>seq){
      seq=m.seq;state=IAProgress.merge(state,m.snapshot);save();status(syncStatus());
    }else if(initialized&&m.type==='mock')leave(true);
    else if(initialized&&m.type==='return')leave(false);
  });
  window.addEventListener('storage',e=>{if(e.key==='sb-dnijrzotfyvmmnmueknk-auth-token')location.reload()});
  window.IAClassic={
    active:()=>classic,
    start:async()=>{
      if(started)return;started=true;
      classic=preference();setButtons();by('app').hidden=classic;
      try{await initCloud()}catch(_){cloud.status='offline'}
      booted=true;selectMode(classic,false);
      by('ia-immersive').onclick=()=>{if(classic&&!busy)selectMode(false)};
      by('ia-classic').onclick=()=>{if(!classic&&!busy)selectMode(true)};
      by('ia-city').onclick=()=>leave(false);
      setInterval(()=>{if(booted&&!busy&&(!classic||initialized))status(syncStatus())},1500);
    },
    leave
  };
})();
