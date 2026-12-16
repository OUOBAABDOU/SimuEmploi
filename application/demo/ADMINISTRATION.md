# Administration privée de la démonstration S0

L’espace `/admin` donne accès au journal d’usage des liens après authentification. Le formulaire de connexion est public ; le tableau de bord et son export nécessitent le compte du propriétaire. Aucun compte supplémentaire ni inscription n’est proposé.

## Accès du propriétaire

- Depuis ce poste : `http://127.0.0.1:5180/admin`.
- À distance : lien HTTPS courant suivi de `/admin`.
- Compte unique : `ouoba.admin`.
- Le mot de passe généré se trouve uniquement dans `.tooling/demo/admin-acces.txt`. Ne pas transmettre ce fichier aux testeurs. Il ne figure pas dans le PDF public ou dans Git.

Une seule session admin peut être active à la fois. Elle expire après quatre heures et le bouton Déconnexion révoque le jeton côté serveur. Une nouvelle connexion invalide la précédente. Le cookie est HttpOnly, SameSite Strict et Secure pour l’accès HTTPS public. Le HTTP est réservé à l’accès de développement local sur ce poste.

La configuration `.tooling/demo/admin-auth.json` conserve un dérivé scrypt du mot de passe avec un sel aléatoire ; elle ne conserve pas le mot de passe en clair. Le fichier de remise des identifiants reste lisible par les personnes qui ont accès à votre session ou à vos fichiers Windows : conserver la session du poste privée.

Sur une nouvelle installation :

```powershell
.\application\backend\.venv\Scripts\python.exe application/tools/provision_demo_admin.py
```

Pour remplacer un mot de passe compromis, depuis la racine du projet :

```powershell
.\application\backend\.venv\Scripts\python.exe application/tools/provision_demo_admin.py --rotate
.\application\restart-demo-server.ps1
```

La rotation invalide les anciennes sessions après rechargement de la configuration. Le redémarrage de ce serveur conserve le tunnel et son lien courant. Le provisionnement sans `--rotate` préserve les identifiants existants.

## Ce que les compteurs signifient

| Mesure | Ce qui est réellement enregistré | Limite |
|---|---|---|
| Demandes de pages | GET réussi du guide, lecteur, application ou maquette | Rechargements, iframes et contrôles techniques compris ; aucun nombre de personnes déduit |
| Demandes du PDF | GET réussi du document public | Ne prouve ni sa lecture ni son téléchargement final |
| Demande de MP4 | GET avec `download=true`, hors continuation Range | Certains navigateurs peuvent télécharger autrement ; signal incomplet |
| Début d’essai | Déclaration du navigateur, avec accord facultatif et code aléatoire | Le profil réel du participant n’est pas établi |
| Consigne / exemple / espace | Action du guide avec accord facultatif | Ne prouve pas que la tâche a été réalisée |
| Export JSON | Déclaration de demande d’export, nombre de tâches renseignées et complétude déclarée | Le fichier reste à remettre puis à relire |
| Lecture vidéo | Lecture lancée ou fin signalée avec accord distinct | Ne mesure pas une lecture attentive ni une compréhension |

Un code visiteur `VIS-` suivi de douze caractères hexadécimaux est attribué automatiquement au premier GET réussi d’une page, du PDF ou du MP4, y compris la page admin. Il regroupe les accès de ce navigateur pendant 24 heures maximum. Les assets, API, contrôles de santé, erreurs et requêtes HEAD ne créent pas de visiteur. Le code identifie un navigateur, pas une personne vérifiée. Aucun pseudonyme n’est requis.

Le profil et les actions détaillées restent désactivés par défaut. Avec son accord, le testeur déclare un pseudonyme, un pays, un objectif stage/emploi, un rôle et un type d’écran. Ces champs apparaissent uniquement dans l’administration privée et dans son propre export manuel. Aucun nom complet, téléphone ou e-mail n’est demandé. Les réponses, commentaires et bilans ne sont pas lus par le suivi. Aucune IP, user agent, empreinte d’appareil ou adresse de provenance n’est conservée dans ce journal applicatif. Les requêtes passent toutefois par Cloudflare.

## Retrouver qui a demandé une action

La liste « Visiteurs automatiques » affiche le code VIS, la première ouverture, le dernier accès, les événements, la dernière page et les éventuels profils déclarés rapprochés de ce code. « Voir les accès » filtre les événements et l’export par code VIS. Les compteurs restent globaux ; les tableaux présentent au plus 300 lignes récentes. Les consultations du propriétaire et les vérifications techniques sont incluses. Un code VIS ne constitue jamais une preuve de séance candidat.

La liste « Les testeurs » associe le pseudonyme au code attribué par le serveur. Elle affiche le contexte déclaré, le nombre d’actions, les demandes d’export, la dernière action et l’état du suivi. Chercher un pseudonyme, un code ou un pays, puis cliquer sur « Voir les actions » pour obtenir les 300 derniers événements de ce code. Le bouton « Toutes les actions » revient au journal général. L’export admin respecte le code sélectionné pour les événements ; les totaux restent ceux de la fenêtre globale conservée.

Deux accès aléatoires distincts des codes affichés sont conservés dans des cookies HttpOnly, SameSite Strict et Secure en HTTPS : `simuemploi_visitor` pour VIS et `simuemploi_tester` pour le profil facultatif S0. Les jetons ne sont conservés que sous forme de hash côté serveur. Connaître le code visible d’un visiteur ne suffit pas à lui attribuer des actions. La route publique `/api/demo/visitor` retourne seulement le code du navigateur appelant, jamais une liste de visiteurs. Un autre navigateur, un appareil partagé, des cookies supprimés, bloqués ou expirés limitent le rapprochement avec une personne. Le lien temporaire du tunnel doit rester le même pour conserver les cookies.

Le testeur peut arrêter le suivi détaillé en décochant son accord. L’accès S0 et l’ancien accès VIS sont révoqués côté serveur ; un nouveau code VIS sans lien au profil est utilisé pour les prochains accès. Les fiches et événements déjà reçus restent jusqu’à expiration. Une déclaration ultérieure rapproche le profil du VIS courant ; les anciens événements sans code restent sans attribution et les événements antérieurs au profil ne changent pas de code S0.

Ces profils ne constituent pas une identité vérifiée : le pseudonyme, le rôle et le contexte sont déclaratifs. Demander aux testeurs un pseudonyme reconnaissable par le coordinateur permet le rapprochement avec les comptes rendus remis, sans imposer leur nom complet.

## Stockage et contrôle

Le journal SQLite, les visiteurs, les fiches et les sessions sont dans `.tooling/demo/activity.sqlite3`, hors des répertoires publics et hors Git. Les événements, visiteurs et fiches antérieurs à 30 jours sont purgés à la prochaine utilisation du journal ; une période d’inactivité ne déclenche pas de tâche planifiée. La migration conserve les anciens événements avec un code VIS nul. La création est limitée à 120 nouveaux visiteurs par minute et 10 000 fiches conservées ; au-delà, le site reste accessible sans nouvel identifiant. Les événements sont limités à 20 000 lignes conservées et 600 par minute.

Les événements sont bornés et les champs libres refusés. Les POST exigent l’origine exacte du site. Après cinq tentatives de connexion en cinq minutes, le compte est temporairement limité. Cette limitation est globale pour le compte unique. Le tableau s’actualise toutes les quinze secondes.

Les mesures sont des signaux d’usage déclaratifs, susceptibles de provenir d’outils ou d’automatisations. Le début du suivi marque son activation ; aucune activité antérieure n’est reconstituée. Ce journal ne remplace ni les comptes rendus JSON des candidats ni les preuves de réception S0.
