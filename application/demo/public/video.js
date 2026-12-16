const player = document.getElementById('explainer-video');
player.addEventListener('play', () => window.demoTrack('video_play'));
player.addEventListener('ended', () => window.demoTrack('video_ended'));
document.getElementById('activate-video-profile').onclick=async()=>{
  const consent=document.getElementById('activity-consent'),nickname=document.getElementById('tester-pseudonym');
  if(!consent.checked){document.getElementById('identity-status').textContent='Acceptez le suivi facultatif pour l’activer.';return;}
  if(nickname.value.trim().length<2){document.getElementById('identity-status').textContent='Choisissez un pseudonyme de 2 à 40 caractères.';nickname.focus();return;}
  try{const own=window.demoIdentity.profile || {};
    await window.demoEnableIdentity({pseudonym:nickname.value.trim(),country:own.country || 'Non précisé',objective:own.objective || 'unspecified',role:own.role || 'reviewer',device:innerWidth<780?'écran mobile / tablette':'écran ordinateur'});
  }catch(error){document.getElementById('identity-status').textContent=error.message;}
};
document.getElementById('activity-consent').onchange=async()=>{
  if(document.getElementById('activity-consent').checked) return;
  try{await window.demoRevokeIdentity();}catch(error){document.getElementById('identity-status').textContent=error.message;}
};
fetch('/video-chapters.json').then(response => {
  if (!response.ok) throw new Error('chapters');
  return response.json();
}).then(chapters => {
  const group = document.getElementById('chapter-navigation');
  chapters.forEach(chapter => {
    const button = document.createElement('button');
    const m = Math.floor(chapter.start / 60), s = Math.floor(chapter.start % 60);
    button.type = 'button'; button.className = 'button secondary';
    button.textContent = `${m}:${String(s).padStart(2, '0')} · ${chapter.title}`;
    button.onclick = () => {
      const video = document.getElementById('explainer-video');
      video.currentTime = chapter.start;
      video.play().catch(() => { document.getElementById('video-status').textContent = 'Appuyez sur Lecture pour continuer.'; });
    };
    group.append(button);
  });
}).catch(() => { document.getElementById('video-status').textContent = 'Vous pouvez parcourir la vidéo avec la barre du lecteur.'; });
