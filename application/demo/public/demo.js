/* Demonstration guide. Answers/notes stay local; optional bounded activity events. */
const $ = id => document.getElementById(id);
const tasks = [
  ['T01', 'Comprendre le service', 'Expliquez avec vos mots à quoi sert SimuEmploi et ce qu’il ne garantit pas.', 'La préparation et la limite concernant l’embauche sont-elles comprises ?', 'welcome', 'normal'],
  ['T02', 'Choisir son exercice', 'Trouvez un exercice pour un premier stage ou emploi, puis lisez son objectif.', 'Le choix, le filtre et les mots employés sont-ils clairs ?', 'catalog', 'normal'],
  ['T03', 'Répondre et trouver une aide', 'Commencez l’exercice, écrivez une réponse fictive et cherchez l’aide pour cette question.', 'Le bouton principal et l’aide sont-ils trouvés ? Un projet scolaire suffit-il ?', 'prepare', 'normal'],
  ['T04', 'Comprendre une coupure', 'Affichez la situation de coupure avec « Afficher l’écran à essayer ». Essayez de valider et expliquez où se trouve votre réponse.', 'Un brouillon dans la maquette est-il distingué d’une sauvegarde serveur ?', 'practice', 'offline'],
  ['T05', 'Faire une pause et revenir', 'Faites une pause, allez à l’accueil puis retrouvez votre réponse.', 'La reprise est-elle trouvée sans remplacer la réponse fictive ?', 'practice', 'normal'],
  ['T06', 'Un retour indisponible', 'Après validation simulée, le retour est indisponible. Expliquez ce que vous pouvez faire.', 'La conservation de la réponse et la disponibilité du retour sont-elles distinguées ?', 'feedback', 'failed'],
  ['T07', 'Lire un rapport partiel', 'Lisez le rapport partiel et choisissez un point à retravailler.', 'Les manques, le conseil et l’absence de note globale sont-ils compris ?', 'report', 'partial'],
  ['T08', 'Annuler une suppression', 'Trouvez la demande de suppression dans le compte et annulez-la.', 'La confirmation est-elle compréhensible et annulable ?', 'account', 'normal'],
  ['T09', 'Comprendre la relance', 'Validez une réponse fictive et demandez la suivante. Expliquez le lien avec le tour précédent.', 'La question précédente et votre réponse sont-elles utilisées ? La règle locale est-elle comprise ?', 'prepare', 'normal'],
  ['T10', 'Réessayer une question', 'Affichez l’écran à essayer, validez une réponse fictive et demandez la suite. Réessayez la question indisponible avec le bouton proposé.', 'L’attente de question est-elle distinguée du retour ? La réponse reste-t-elle visible ?', 'practice', 'next_failed'],
];
const otherGuides = {
  application: [
    ['A01', 'Découvrir l’application', 'Ouvrez l’accueil, puis choisissez votre premier exercice.', 'Le rôle du service et les fonctions disponibles sont-ils clairs ?', '/application/'],
    ['A02', 'Filtrer le catalogue', 'Choisissez Premier emploi ou stage puis Présentation de mon parcours.', 'Deux exercices puis un exercice doivent apparaître ; les données viennent de l’API Python.', '/application/#/exercices'],
    ['A03', 'Préparer une réponse', 'Ouvrez un exercice, puis dépliez une question et ses repères.', 'Les cinq questions sont consultables ; aucune séance réelle n’est encore ouverte.', '/application/#/exercices/11111111-1111-4111-8111-111111111111'],
  ],
  media: [
    ['M01', 'Choisir audio ou vidéo', 'Comparez les deux présentations et les modes enregistré / direct.', 'Ce sont des maquettes futures, sans capture ni transcription réelles.', 'prepare'],
    ['M02', 'Comprendre les réglages', 'Ouvrez Micro et caméra ; simulez un microphone indisponible.', 'Une solution de secours en texte doit être trouvable.', 'setup'],
    ['M03', 'Relire une prise', 'Explorez l’enregistrement puis la relecture d’une prise fictive.', 'Recommencer, relire et confirmer doivent être distingués.', 'review'],
    ['M04', 'Explorer le direct', 'Explorez Entretien en direct puis Fin de l’entretien.', 'Le temps, la coupure et la fin doivent être compris ; aucun appel audio/vidéo réel.', 'live'],
  ],
};
const modes = {
  candidate: { title: 'Parcours candidat · maquette S0', note: 'Aucune IA, aucun compte et aucune sauvegarde serveur.', url: '/maquettes/candidat.html' },
  application: { title: 'Application actuelle · catalogue réel', note: 'Frontend construit + API Python locale. Préparation uniquement.', url: '/application/' },
  media: { title: 'Audio et vidéo · maquettes futures', note: 'Aucun accès au micro ou à la caméra ; dialogue simulé.', url: '/maquettes/medias.html' },
};
let mode = 'candidate', current = 0, started = null, dirty = false, flowTimer = null, starting = false;
const observations = Object.fromEntries(tasks.map(t => [t[0], { outcome: 'not_observed', observation: '', example_shown: false }]));
const extras = {};
function localSessionCode() {
  const bytes=new Uint8Array(4);
  if(window.crypto?.getRandomValues)window.crypto.getRandomValues(bytes);
  else for(let i=0;i<4;i++)bytes[i]=Math.floor(Math.random()*256);
  return 'S0-'+Array.from(bytes,b=>b.toString(16).padStart(2,'0')).join('').toUpperCase();
}
$('session-code').value = localSessionCode();
function declaredTester() {
  return {pseudonym:$('tester-pseudonym').value.trim(),country:$('country').value || 'Non précisé',
    objective:$('objective').value,role:$('role').value,
    device:innerWidth < 780 ? 'écran mobile / tablette' : 'écran ordinateur'};
}
window.addEventListener('demo-identity-change',e=>{
  if(e.detail.active){
    $('session-code').value=e.detail.profile.session_code;
    if(started){started.code=e.detail.profile.session_code;started.tester_identity=e.detail.profile;}
  }
});
const list = () => mode === 'candidate' ? tasks : otherGuides[mode];
const key = () => list()[current][0];
const entry = () => mode === 'candidate' ? observations[key()] : (extras[key()] ??= { outcome: 'not_observed', observation: '', example_shown: false });
function updateProgress() {
  const n = Object.values(observations).filter(v => v.outcome !== 'not_observed' && v.observation.trim()).length;
  $('progress').textContent = `${n} / 10 tâches renseignées`;
}
function storeNote() {
  if (!started) return;
  entry().outcome = $('outcome').value;
  entry().observation = $('observation').value;
  dirty = true;
  updateProgress();
}
function requireStarted() {
  if(started)return true;
  $('session-status').textContent='Choisissez votre pays et acceptez la participation, puis cliquez sur « Démarrer ma séance » pour enregistrer vos observations.';
  $('start-form').scrollIntoView({block:'start'});$('country').focus();return false;
}
function goToReport() {
  storeNote();
  if(!requireStarted())return;
  document.querySelector('.report').scrollIntoView({block:'start'});$('summary').focus();
  $('report-status').textContent='Rédigez votre bilan, puis validez le compte rendu. Une tâche en échec ou non réalisée peut être renseignée avec sa raison.';
}
function showTask() {
  const t = list()[current];
  $('task-id').textContent = t[0] + (mode === 'candidate' ? ' · Essai S0' : ' · Exploration complémentaire');
  $('task-title').textContent = t[1]; $('instruction').textContent = t[2]; $('observation-help').textContent = t[3];
  $('outcome').value = entry().outcome; $('observation').value = entry().observation;
  $('example-status').textContent = 'L’exemple n’ajoute aucun résultat à votre compte rendu.';
  $('previous').disabled = current === 0; $('next').disabled = false;
  $('next').textContent=current===list().length-1?'Aller au bilan →':'Suivant sans valider →';
  $('save-task').textContent=current===list().length-1?'Enregistrer cette tâche et aller au bilan':'Enregistrer cette tâche et continuer';
  $('task-status').textContent=started?'Après votre essai, choisissez un résultat et décrivez ce qui s’est passé.':'Démarrez votre séance au-dessus pour pouvoir renseigner cette tâche.';
  $('task-list').replaceChildren(...list().map((task, i) => {
    const b = document.createElement('button'); b.type = 'button'; b.textContent = task[0];
    const saved=(mode==='candidate'?observations[task[0]]:extras[task[0]]);
    const done=saved && saved.outcome!=='not_observed' && saved.observation.trim();
    b.className = (i === current ? 'active ' : '')+(done?'done':''); b.setAttribute('aria-label', task[0] + ' : ' + task[1]+(done?' · renseignée':''));
    if (i === current) b.setAttribute('aria-current', 'step');
    b.onclick = () => { storeNote(); current = i; showTask(); };
    return b;
  }));
  if (started) window.demoTrack('task_viewed', {task_id:key(),mode}, started.code);
}
function setMode(next) {
  storeNote(); mode = next; current = 0;
  const m = modes[mode];
  $('stage-title').textContent = m.title; $('stage-note').textContent = m.note; $('open-demo').href = m.url;
  $('demo-frame').src = m.url;
  document.querySelectorAll('.mode-tabs button').forEach(b => {
    b.classList.toggle('active', b.dataset.mode === mode);
    b.setAttribute('aria-pressed', String(b.dataset.mode === mode));
  });
  showTask();
  if (started) window.demoTrack('mode_changed', {mode}, started.code);
}
document.querySelectorAll('.mode-choice').forEach(b => b.onclick = () => {
  setMode(b.dataset.mode); document.querySelector('.workspace').scrollIntoView({ block: 'start' });
});
$('previous').onclick = () => { storeNote(); if (current > 0) { current--; showTask(); } };
$('next').onclick = () => { storeNote(); if (current < list().length - 1) { current++; showTask(); } else goToReport(); };
$('save-task').onclick=()=>{
  if(!requireStarted())return;
  storeNote();
  if(entry().outcome==='not_observed'){$('task-status').textContent='Choisissez un résultat : réussite, échec ou non réalisé. Aucun succès n’est imposé.';$('outcome').focus();return;}
  if(!entry().observation.trim()){$('task-status').textContent='Décrivez ce qui s’est passé. Si vous n’avez pas réalisé la tâche, indiquez pourquoi.';$('observation').focus();return;}
  if(current<list().length-1){current++;showTask();$('task-title').scrollIntoView({block:'start'});}
  else {showTask();goToReport();}
};
$('outcome').onchange = storeNote; $('observation').oninput = storeNote;
$('summary').oninput = () => { dirty = true; };
$('start-form').onsubmit = async e => {
  e.preventDefault();
  if(starting)return;
  if (started) { $('session-status').textContent = 'Une séance est déjà en cours. Téléchargez vos notes avant de recharger pour un autre essai.'; return; }
  if(!$('country').value){$('session-status').textContent='Choisissez votre pays pour commencer.';$('country').focus();return;}
  if(!$('consent').checked){$('session-status').textContent='Votre accord de participation est nécessaire pour démarrer la séance. Le suivi détaillé reste facultatif.';$('consent').focus();return;}
  if($('activity-consent').checked && $('tester-pseudonym').value.trim().length<2){$('session-status').textContent='Choisissez un pseudonyme de 2 à 40 caractères pour le suivi, ou désactivez ce suivi facultatif.';$('tester-pseudonym').focus();return;}
  starting=true;$('start-button').disabled=true;$('session-status').textContent='Ouverture de votre séance…';
  await window.demoIdentityReady;
  let trackingError='';
  if($('activity-consent').checked){
    try{await window.demoEnableIdentity(declaredTester());}catch(error){trackingError=error.message;}
  }
  started = { code: $('session-code').value, started_at: new Date().toISOString(), country: $('country').value,
    objective: $('objective').value, role: $('role').value, participation_agreed: true,
    device: innerWidth < 780 ? 'écran mobile / tablette' : 'écran ordinateur',
    capture: 'fictitious_answers_only_no_audio_video', collection: 'browser_memory_then_manual_download',
    activity_tracking_at_start: $('activity-consent').checked ? 'opt_in' : 'disabled' };
  if(window.demoIdentity.active) started.tester_identity=window.demoIdentity.profile;
  for (const id of ['outcome', 'observation', 'summary']) $(id).disabled = false;
  for (const id of ['country', 'objective', 'role', 'consent']) $(id).disabled = true;
  $('tester-pseudonym').disabled=true;
  $('start-button').textContent='Séance démarrée';starting=false;
  $('session-status').textContent = `Séance ${started.code} démarrée. Aucune observation n’est préremplie.`;
  if(trackingError) $('identity-status').textContent=trackingError+' L’essai reste disponible.';
  window.demoTrack('test_started', {}, started.code);
  window.demoTrack('task_viewed', {task_id:key(),mode}, started.code);
  dirty = true; showTask();document.querySelector('.workspace').scrollIntoView({ block: 'start' });
};
$('activity-consent').onchange = async () => {
  try{
    if(!$('activity-consent').checked){await window.demoRevokeIdentity();return;}
    if(started){
      if($('tester-pseudonym').value.trim().length<2){$('tester-pseudonym').disabled=false;$('tester-pseudonym').focus();$('identity-status').textContent='Choisissez un pseudonyme, puis réactivez cette option.';return;}
      await window.demoEnableIdentity(declaredTester());window.demoTrack('test_started',{},started.code);
    }
  }catch(error){$('identity-status').textContent=error.message;}
};
function select(doc, id, value) {
  const el = doc.getElementById(id);
  if (!el) throw new Error('La maquette est encore en cours de chargement.');
  el.value = value; el.dispatchEvent(new Event('change', { bubbles: true }));
}
function click(doc, action) {
  const el = doc.querySelector(`#se-guided [data-action="${action}"]`);
  if (!el) throw new Error('Attendez que la maquette soit chargée, puis réessayez.');
  el.click();
}
function answer(doc, text) {
  const el = doc.querySelector('#se-guided textarea');
  if (!el) throw new Error('Le champ de réponse n’est pas disponible.');
  el.value = text; el.dispatchEvent(new Event('input', { bubbles: true }));
}
function practice(doc) {
  select(doc, 'se-situation', 'normal'); select(doc, 'se-screen', 'catalog');
  const options = [...doc.querySelectorAll('#se-guided [data-action]')];
  const chosen = options.find(e => e.dataset.action.startsWith('scenario:') && e.dataset.action.includes('stage'));
  if (!chosen) throw new Error('Exercice de stage absent de la maquette.');
  chosen.click();
  const start = doc.querySelector('#se-guided [data-action="start"]');
  if (start) start.click();
  const replace = doc.querySelector('#se-guided [data-action="start-new"]');
  if (replace) replace.click();
  answer(doc, 'Je souhaite découvrir ce métier grâce à un stage.');
}
$('open-task').onclick=()=>{
  try {
    const doc=$('demo-frame').contentDocument;
    if(!doc)throw new Error('Attendez que l’écran soit chargé, puis réessayez.');
    if(mode==='application'){$('demo-frame').src=list()[current][4];$('open-demo').href=list()[current][4];}
    else if(mode==='media'){select(doc,'review-variant','sm-audio');select(doc,'sm-situation',current===1?'no-mic':'normal');select(doc,'sm-screen',list()[current][4]);}
    else {select(doc,'review-variant','se-guided');select(doc,'se-situation',list()[current][5]);select(doc,'se-screen',list()[current][4]);}
    entry().guidance_shown=true;dirty=Boolean(started)||dirty;
    $('task-status').textContent='L’écran à essayer est affiché. Aucune réponse ni observation n’a été préremplie. Indiquez l’aide reçue dans vos notes.';
    document.querySelector('.demo-stage').scrollIntoView({block:'start'});
  }catch(error){$('task-status').textContent=error.message;}
};
function example() {
  const doc = $('demo-frame').contentDocument;
  if (!doc) throw new Error('La démonstration est encore en cours de chargement.');
  if (mode === 'application') {
    $('demo-frame').src = list()[current][4]; $('open-demo').href = list()[current][4];
  } else if (mode === 'media') {
    select(doc, 'review-variant', 'sm-audio'); select(doc, 'sm-situation', current === 1 ? 'no-mic' : 'normal');
    select(doc, 'sm-screen', list()[current][4]);
  } else {
    select(doc, 'review-variant', 'se-guided');
    const id = key(); select(doc, 'se-situation', 'normal');
    if (['T03', 'T04', 'T05', 'T06', 'T09', 'T10'].includes(id)) practice(doc);
    else select(doc, 'se-screen', list()[current][4]);
    if (id === 'T03') { const help = doc.querySelector('#se-guided .se-help'); if (help) help.open = true; }
    if (id === 'T04') { select(doc, 'se-situation', 'offline'); click(doc, 'submit'); }
    if (id === 'T05') { click(doc, 'pause'); click(doc, 'go:home'); }
    if (id === 'T06') { click(doc, 'submit'); select(doc, 'se-situation', 'failed'); }
    if (id === 'T07') select(doc, 'se-situation', 'partial');
    if (id === 'T08') click(doc, 'delete');
    if (id === 'T09') { click(doc, 'submit'); click(doc, 'next'); const context = doc.querySelector('#se-guided .se-context'); if (context) context.open = true; }
    if (id === 'T10') { click(doc, 'submit'); select(doc, 'se-situation', 'next_failed'); click(doc, 'next'); }
  }
  entry().example_shown = true;
  if (started) window.demoTrack('example_viewed', {task_id:key(),mode}, started.code);
  $('example-status').textContent = 'Exemple fictif affiché. Essayez ensuite vous-même et notez seulement ce que vous observez. Les observations restent vides.';
}
$('show-example').onclick = () => {
  try { example(); } catch (error) { $('example-status').textContent = error.message; }
};
function missing() {
  const ids = tasks.filter(t => observations[t[0]].outcome === 'not_observed' || !observations[t[0]].observation.trim()).map(t => t[0]);
  if (!$('summary').value.trim()) ids.push('bilan');
  return ids;
}
function showMissing(gaps){
  $('missing-tasks').replaceChildren(...gaps.map(id=>{
    const button=document.createElement('button');button.type='button';button.className='button quiet';
    button.textContent=id==='bilan'?'Compléter le bilan':`Compléter ${id}`;
    button.onclick=()=>{
      if(id==='bilan'){goToReport();return;}
      if(mode!=='candidate')setMode('candidate');
      storeNote();current=tasks.findIndex(t=>t[0]===id);showTask();
      $('task-title').scrollIntoView({block:'start'});$('outcome').focus();
    };return button;
  }));
}
$('finish').onclick = () => {
  if(!requireStarted())return;
  storeNote(); const gaps = missing();
  showMissing(gaps);
  window.demoTrack('report_checked', {task_count:10-gaps.filter(id=>id!=='bilan').length,complete:gaps.length===0}, started.code);
  $('report-status').textContent = gaps.length ? 'Séance incomplète : renseignez ' + gaps.join(', ') + '. Vous pouvez télécharger les notes partielles.'
    : 'Compte rendu complet vérifié dans cette page. Cliquez sur « Télécharger le compte rendu », puis remettez le fichier au coordinateur pour relecture. Cette validation ne lui envoie pas le fichier.';
};
$('download').onclick = () => {
  if (!requireStarted()) return; storeNote();
  const gaps = missing();
  const report = { schema: 'simuemploi.demo-observations.v1', reference_version: 'S0-0.4',
    source: 'remote_or_local_self_report_not_validated', exported_at: new Date().toISOString(),
    session: started, tasks: tasks.map(t => ({ id: t[0], instruction: t[2], ...observations[t[0]] })),
    complementary_explorations: extras, summary: $('summary').value.trim(), complete: gaps.length === 0,
    missing: gaps, s0_received: false, human_review_required: true };
  const blob = new Blob([JSON.stringify(report, null, 2) + '\n'], { type: 'application/json' });
  const url = URL.createObjectURL(blob); const a = document.createElement('a');
  a.href = url; a.download = `SimuEmploi_${started.code}_observations.json`;
  document.body.append(a);a.click();a.remove();
  window.demoTrack('report_download_requested', {task_count:10-gaps.filter(id=>id!=='bilan').length,complete:gaps.length===0}, started.code);
  setTimeout(() => URL.revokeObjectURL(url), 30000); dirty = false;
  $('report-status').textContent = 'Téléchargement demandé. Vérifiez le fichier dans vos téléchargements et remettez-le au coordinateur. ' + (gaps.length ? 'Ce compte rendu est partiel.' : 'Ce compte rendu attend une relecture humaine.');
};
window.addEventListener('beforeunload', e => { if (dirty) { e.preventDefault(); e.returnValue = ''; } });
$('play-flow').onclick = () => {
  if (flowTimer) { clearInterval(flowTimer); flowTimer = null; }
  let n = 0;
  const captions = ['Choisissez un premier stage ou emploi. Aucune expérience salariée n’est obligatoire.',
    'Écrivez une réponse inventée. La relance de maquette suit une règle locale, sans IA.',
    'Observez ce qui est clair ou difficile. Un exemple automatique ne vaut pas résultat humain.',
    'Téléchargez vos notes. Le coordinateur les relit avant toute décision de réception S0.'];
  function tick() {
    document.querySelectorAll('[data-flow]').forEach(el => el.classList.toggle('active', Number(el.dataset.flow) === n));
    $('flow-caption').textContent = captions[n]; n++;
    if (n === 4 && flowTimer) { clearInterval(flowTimer); flowTimer = null; }
  }
  tick();
  if (!matchMedia('(prefers-reduced-motion: reduce)').matches) flowTimer = setInterval(tick, 2400);
  $('flow').scrollIntoView({ block: 'center' });
};
showTask();
