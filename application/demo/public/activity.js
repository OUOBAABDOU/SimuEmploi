/* Voluntary tester profile. No interview answers or report text are transmitted. */
window.demoIdentity = {active:false,profile:null};
async function identityFetch(url,options={}){
  const controller=new AbortController();
  const timeout=setTimeout(()=>controller.abort(),8000);
  try{return await fetch(url,{...options,signal:controller.signal});}
  finally{clearTimeout(timeout);}
}
async function refreshVisitor(){
  const r=await fetch('/api/demo/visitor',{cache:'no-store'});
  if(!r.ok)return;
  const data=await r.json();
  const status=document.getElementById('visitor-status');
  if(status)status.textContent=data.visitor_code
    ? `Votre code visiteur automatique : ${data.visitor_code}. Il regroupe les accès de ce navigateur pendant 24 heures maximum.`
    : 'Le code visiteur est indisponible. Des cookies bloqués peuvent empêcher de conserver le même code entre les pages.';
}
refreshVisitor().catch(()=>{});
function publishIdentity(data) {
  window.demoIdentity = data;
  const consent=document.getElementById('activity-consent');
  if(consent) consent.checked=data.active;
  const input=document.getElementById('tester-pseudonym');
  if(input && data.profile) input.value=data.profile.pseudonym;
  const status=document.getElementById('identity-status');
  if(status) status.textContent=data.active
    ? `Suivi actif pour ${data.profile.pseudonym} · ${data.profile.session_code}. Ce code est commun aux pages de ce site dans ce navigateur pendant 24 heures maximum.`
    : 'Le suivi détaillé est désactivé. Le test reste accessible.';
  window.dispatchEvent(new CustomEvent('demo-identity-change',{detail:data}));
}
async function refreshIdentity(){
  const r=await identityFetch('/api/demo/profile',{cache:'no-store'});
  if(!r.ok) throw new Error();const data=await r.json();publishIdentity(data);return data;
}
window.demoIdentityReady=refreshIdentity().catch(()=>window.demoIdentity);
window.addEventListener('focus',()=>{if(window.demoIdentity.active)refreshIdentity().catch(()=>{});});
window.demoEnableIdentity=async function(profile) {
  await window.demoIdentityReady;
  const r=await identityFetch('/api/demo/profile',{method:'POST',headers:{'Content-Type':'application/json'},
    body:JSON.stringify({...profile,tracking_agreed:true})});
  if(!r.ok) throw new Error('Le suivi n’a pas pu être activé. Vérifiez le pseudonyme puis réessayez.');
  const data=await r.json();publishIdentity(data);return data;
};
window.demoRevokeIdentity=async function() {
  await window.demoIdentityReady;
  window.demoIdentity={active:false,profile:null};
  const r=await identityFetch('/api/demo/profile/revoke',{method:'POST',headers:{'Content-Type':'application/json'},body:'{}'});
  if(!r.ok) throw new Error('L’arrêt du suivi n’est pas confirmé. Réessayez lorsque le site répond.');
  publishIdentity({active:false,profile:null});
  await refreshVisitor();
};
window.demoTrack=async function(event,detail={}) {
  const consent=document.getElementById('activity-consent');
  if(!consent?.checked) return false;
  await window.demoIdentityReady;
  if(!consent.checked || !window.demoIdentity.active) return false;
  return fetch('/api/demo/activity',{method:'POST',headers:{'Content-Type':'application/json'},
    body:JSON.stringify({event,session_code:window.demoIdentity.profile.session_code,...detail}),keepalive:true})
    .then(async r=>{if(r.status===403)await refreshIdentity();return r.ok;}).catch(()=>false);
};
