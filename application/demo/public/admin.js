'use strict';
const byId = id => document.getElementById(id);
let activity = null, timer = null, selectedCode = null, selectedVisitor = null;
const pageLabels = { guide: 'Guide des essais', video: 'Lecteur vidéo', candidate: 'Maquette candidat', media: 'Maquette médias', application: 'Application', pdf: 'Guide PDF', video_file: 'Vidéo MP4', admin:'Administration' };
const modes = {candidate:'Candidat',application:'Application',media:'Médias'};
const objectives={internship:'Premier stage',first_job:'Premier emploi',unspecified:'Non précisé'};
const roles={candidate:'Candidat',reviewer:'Relecteur / développeur'};
const testerFor=code=>activity.testers.find(t=>t.session_code===code);
const utc=date=>date ? new Date(date).toISOString().replace('T',' ').slice(0,19) : 'Aucune action';
function showLogin(message = '') {
  byId('dashboard').hidden = true; byId('logout').hidden = true; byId('login-panel').hidden = false;
  byId('events').replaceChildren(); byId('stats').replaceChildren(); byId('testers').replaceChildren(); byId('visitors').replaceChildren(); activity = null; selectedCode=null;selectedVisitor=null;
  byId('login-status').textContent = message;
  if (timer) { clearInterval(timer); timer = null; }
}
function drawTesters(){
  const query=byId('tester-filter').value.trim().toLocaleLowerCase('fr');
  const items=activity.testers.filter(t=>!query || [t.session_code,t.pseudonym,t.country,objectives[t.objective],roles[t.role]].join(' ').toLocaleLowerCase('fr').includes(query));
  byId('testers').replaceChildren(...items.map(t=>{
    const row=document.createElement('tr');
    [t.pseudonym,t.session_code,`${t.country} · ${objectives[t.objective]}`,`${roles[t.role]} · ${t.device}`,
      `${t.event_count} action(s) · ${t.report_requests} export(s) demandé(s)`,utc(t.last_action),t.tracking_active?'Actif':'Arrêté / expiré'].forEach(value=>{
      const cell=document.createElement('td');cell.textContent=value;row.append(cell);
    });
    const cell=document.createElement('td'),button=document.createElement('button');
    button.type='button';button.textContent='Voir les actions';button.setAttribute('aria-label',`Voir les actions de ${t.pseudonym} ${t.session_code}`);
    button.onclick=()=>{selectedCode=t.session_code;selectedVisitor=null;byId('code-filter').value='';refresh().then(()=>byId('events-scope').scrollIntoView({behavior:'smooth',block:'start'}));};cell.append(button);row.append(cell);return row;
  }));
  byId('testers-empty').hidden=items.length!==0;
  byId('testers-empty').textContent=activity.testers.length
    ? 'Aucun profil ne correspond à cette recherche.'
    : 'La liste apparaîtra après la première déclaration de profil avec suivi.';
  byId('no-testers').hidden=activity.testers.length!==0;
}
function drawVisitors(){
  const query=byId('visitor-filter').value.trim().toLocaleLowerCase('fr');
  const items=activity.visitors.filter(v=>!query || [v.visitor_code,...v.linked_sessions.map(s=>`${s} ${testerFor(s)?.pseudonym || ''}`)].join(' ').toLocaleLowerCase('fr').includes(query));
  byId('visitors').replaceChildren(...items.map(v=>{
    const row=document.createElement('tr');
    const labels=['Code visiteur','Première ouverture UTC','Dernier accès UTC','Événements','Dernière page','Profil(s) déclaré(s)'];
    const profiles=v.linked_sessions.map(s=>`${testerFor(s)?.pseudonym || 'Profil déclaré'} · ${s}`).join(' / ') || 'Aucun profil déclaré';
    [v.visitor_code,utc(v.created_at),utc(v.last_seen),v.event_count,pageLabels[v.last_page] || '—',profiles].forEach((value,i)=>{
      const cell=document.createElement('td');cell.textContent=value;cell.dataset.label=labels[i];row.append(cell);
    });
    const cell=document.createElement('td'),button=document.createElement('button');
    cell.dataset.label='Consulter';
    button.type='button';button.textContent='Voir les accès';button.setAttribute('aria-label',`Voir les accès de ${v.visitor_code}`);
    button.onclick=()=>{selectedVisitor=v.visitor_code;selectedCode=null;byId('code-filter').value='';refresh().then(()=>byId('events-scope').scrollIntoView({behavior:'smooth',block:'start'}));};
    cell.append(button);row.append(cell);return row;
  }));
  byId('visitors-empty').hidden=items.length!==0;
}
function drawEvents() {
  const code = byId('code-filter').value.trim().toUpperCase();
  const items = activity.events.filter(e => !code || [e.visitor_code || '',e.session_code || '',testerFor(e.session_code)?.pseudonym || ''].join(' ').toUpperCase().includes(code));
  byId('events').replaceChildren(...items.map(e => {
    const row = document.createElement('tr');
    const d = e.detail;
    const detail = [d.task_id, d.task_count !== undefined ? `${d.task_count}/10 tâches renseignées` : '', d.complete !== undefined ? (d.complete ? 'Déclaré complet' : 'Partiel') : ''].filter(Boolean).join(' · ') || '—';
    [utc(e.at), activity.labels[e.event] || e.event,e.visitor_code || 'Accès ancien sans code',testerFor(e.session_code)?.pseudonym || (e.session_code?'Profil non renseigné':'Aucun profil déclaré'),
      pageLabels[e.page] || modes[d.mode] || '—', e.session_code || '—', detail].forEach(value => {
      const td = document.createElement('td'); td.textContent = value; row.append(td);
    });
    return row;
  }));
  byId('empty').hidden = items.length !== 0;
}
async function refresh() {
  try {
    const requestedCode=selectedCode;
    const requestedVisitor=selectedVisitor;
    const suffix=requestedCode?'?session_code='+encodeURIComponent(requestedCode):requestedVisitor?'?visitor_code='+encodeURIComponent(requestedVisitor):'';
    const response = await fetch('/admin/api/activity'+suffix, {cache:'no-store'});
    if (response.status === 401) { showLogin('Connectez-vous pour consulter l’activité.'); return; }
    if (!response.ok) throw new Error('Le suivi est temporairement indisponible.');
    const received=await response.json();
    if(requestedCode!==selectedCode || requestedVisitor!==selectedVisitor)return;
    activity = received;
    byId('login-panel').hidden = true; byId('dashboard').hidden = false; byId('logout').hidden = false;
    byId('period').textContent = `Suivi ouvert le ${new Date(activity.observed_since).toISOString().slice(0,10)} · fenêtre de conservation : ${activity.retention_days} jours`;
    const c = activity.counts;
    const cards = [
      [activity.visitor_count, 'Codes visiteurs automatiques', 'Codes conservés sur 30 jours. Un navigateur peut en avoir plusieurs.'],
      [c.page_open || 0, 'Demandes de pages', 'Ces requêtes ne comptent pas des personnes.'],
      [activity.declared_session_codes, 'Codes d’essai démarrés', 'Uniquement avec suivi facultatif activé.'],
      [c.report_download_requested || 0, 'Exports JSON demandés', 'La réception du fichier reste à confirmer.'],
      [c.pdf_requested || 0, 'Demandes du guide PDF', `${c.video_download_requested || 0} demande(s) de MP4 · ${c.video_play || 0} lancement(s) de lecture signalé(s).`]
    ];
    byId('stats').replaceChildren(...cards.map(([n,label,note]) => {
      const div=document.createElement('div'); div.className='stat';
      const strong=document.createElement('strong'), span=document.createElement('span'), small=document.createElement('small');
      strong.textContent=n;span.textContent=label;small.textContent=note;div.append(strong,span,small);return div;
    }));
    byId('pages').replaceChildren(...Object.entries(pageLabels).filter(([p])=>!['pdf','video_file'].includes(p)).map(([p,label])=>{
      const row=document.createElement('div');row.className='page-row';const name=document.createElement('span'),count=document.createElement('strong');
      name.textContent=label;count.textContent=activity.pages[p] || 0;row.append(name,count);return row;
    }));
    drawVisitors();drawTesters();drawEvents();
    byId('all-actions').hidden=!(selectedCode || selectedVisitor);
    byId('events-scope').textContent=selectedCode
      ? `300 dernières actions pour ${testerFor(selectedCode)?.pseudonym || ''} · ${selectedCode}, en UTC.`
      : selectedVisitor ? `300 derniers événements pour le navigateur ${selectedVisitor}, en UTC. Le rapprochement avec un profil déclaré reste indicatif.`
      : 'Les 300 événements les plus récents, en UTC. Les profils restent déclaratifs.';
    document.querySelector('a[href^="/admin/api/export"]').href='/admin/api/export'+suffix;
    byId('dashboard-status').textContent='Dernière actualisation : '+new Date().toISOString().replace('T',' ').slice(0,19)+' UTC. Actualisation toutes les 15 secondes.';
    if (!timer) timer=setInterval(refresh,15000);
  } catch(error) { byId('dashboard-status').textContent=error.message; }
}
byId('login-form').onsubmit=async e=>{
  e.preventDefault();byId('login-button').disabled=true;byId('login-status').textContent='Connexion en cours…';
  try {
    const response=await fetch('/admin/api/login',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify({username:byId('username').value,password:byId('password').value})});
    byId('password').value='';
    if(!response.ok){const data=await response.json();byId('login-status').textContent=data.detail || 'Connexion refusée.';return;}
    byId('login-status').textContent='';await refresh();
  }catch{byId('login-status').textContent='Connexion impossible. Vérifiez le serveur et réessayez.';}
  finally{byId('login-button').disabled=false;}
};
byId('logout').onclick=async()=>{
  try { const response=await fetch('/admin/api/logout',{method:'POST',headers:{'Content-Type':'application/json'},body:'{}'});
    if(!response.ok && response.status!==401) throw new Error();
    showLogin('Vous êtes déconnecté.');
  }catch{byId('dashboard-status').textContent='Déconnexion non confirmée. Réessayez lorsque le serveur répond.';}
};
byId('refresh').onclick=refresh;byId('code-filter').oninput=()=>{if(activity)drawEvents();};
byId('tester-filter').oninput=()=>{if(activity)drawTesters();};
byId('visitor-filter').oninput=()=>{if(activity)drawVisitors();};
byId('all-actions').onclick=()=>{selectedCode=null;selectedVisitor=null;byId('code-filter').value='';refresh();};
refresh();
