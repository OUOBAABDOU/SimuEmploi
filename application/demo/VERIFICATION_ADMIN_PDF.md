# Vérification du PDF et de l’administration - 22 novembre 2026

Le guide public comporte quatre pages A4. Les quatre pages ont été rendues avec Poppler et relues visuellement : texte lisible, accents corrects, marges et pagination cohérentes. Les liens du test et de la vidéo et un QR code sont présents. Le document ne contient aucun identifiant admin ni mot de passe.

Les 31 tests des suites `test_demo_server.py` et `test_demo_admin.py` passent. Ils couvrent la frontière des fichiers publics, le catalogue existant, le lecteur vidéo, l’authentification, la session unique, l’expiration et la rotation, la déconnexion, la limitation des tentatives, l’origine des POST, le rejet des grands corps et champs libres, l’export privé et la purge des anciens événements. Les contrôles Ruff et la syntaxe des trois scripts JavaScript modifiés passent.

Dans un serveur de QA séparé, un essai synthétique a été démarré sans suivi détaillé : aucun code d’essai n’est remonté. Après activation facultative, le début, la consigne T02, l’exemple, la vérification de complétude et la demande d’export partiel sont remontés. Après désactivation, la consultation de T03 n’est pas remontée. Les notes de cette QA restent synthétiques et n’entrent pas dans les preuves humaines S0.

Le seul serveur public a ensuite été redémarré, en conservant le tunnel et le lien courant. La connexion du propriétaire a été vérifiée en HTTPS, puis la déconnexion a été confirmée. Le tableau authentifié est lisible à 390 pixels de largeur, sans débordement de la page. La capture du tableau à sa mise en service se trouve dans `output/admin/simuemploi-administration.png`.

Les données QA se trouvent dans un stockage séparé sous `.tooling/admin-qa/`. Le journal public se trouve sous `.tooling/demo/`. Aucun résultat d’essai humain ni avis final de réception S0 n’est déduit de ces vérifications.

## Extension : fiches testeurs et code commun

La version 1.1 du PDF et le guide public expliquent le profil déclaré facultatif : pseudonyme, pays, objectif, rôle et type d’écran. Les pages 1 et 4 modifiées ont été rendues pour vérification ; le document conserve quatre pages. Les réponses et notes restent hors du suivi.

Les 37 tests passent, dont la confidentialité des profils, la liaison des requêtes de pages et téléchargements au code, le refus d’attribution sous le code d’un autre navigateur, la révocation, l’expiration et la purge des fiches. Deux tests ciblés ont ensuite confirmé le signal de téléchargement MP4 avec un premier segment Range et l’enregistrement du profil, après les derniers ajustements.

Dans la QA séparée, le pseudonyme « QA Testeur A » a obtenu un code commun au guide et à la vidéo. Le journal a associé les actions T01/T02, le lancement de lecture et la vérification de complétude au même code. Le bouton « Voir les actions » et la recherche de fiche ont été vérifiés. La capture `output/admin/simuemploi-testers-qa.png` est un exemple technique synthétique ; elle ne représente pas un participant réel.

Le serveur public a été rétabli après un arrêt pendant sa mise à jour. Le script de relance vérifie désormais le tunnel, l’identité d’un éventuel serveur encore présent et la disponibilité du port avant de relancer. Le lien public a été conservé. L’accès privé HTTPS, la liste des testeurs et la déconnexion ont été vérifiés avec le compte existant ; les données de QA ne sont pas transférées au journal public.

## Extension : identifiant automatique dès l’ouverture

Les 43 tests des deux suites passent. Les nouveaux cas couvrent la création sans formulaire ni profil, la première ouverture enregistrée sous VIS, le maintien du code entre pages, les codes distincts de deux navigateurs et après suppression du cookie, les assets/API/HEAD/erreurs exclus, le refus d’utiliser un code affiché comme jeton, la confidentialité et le filtrage/export admin, la liaison volontaire au profil, la révocation avec rotation du VIS, l’expiration, la rétention et les limites de création. Une ancienne base est migrée sans inventer d’identifiants pour les événements historiques.

Ruff et les contrôles de syntaxe JavaScript passent. Le PDF v1.2 conserve quatre pages ; la page 4 modifiée a été rendue avec Poppler et relue visuellement. Le texte explique le VIS automatique et distingue le profil facultatif, les durées et l’arrêt des actions détaillées. Aucun mot de passe admin n’est ajouté aux contenus publics.

Dans le serveur QA isolé, guide et vidéo ont conservé le même VIS. Le bouton « Voir les accès » a filtré les événements et le lien d’export par ce code. Le serveur public a ensuite été redémarré sans arrêter le tunnel. Le guide public a montré le même VIS que l’accès de contrôle à l’admin, sans profil déclaré. Le filtre et l’export correspondant ont été vérifiés sur le site réel. Les accès antérieurs à la migration restent affichés comme « Accès ancien sans code ».

La capture `output/admin/simuemploi-visiteurs-automatiques.png` montre la liste réelle et sa présentation en fiches sur petit écran. Les codes visibles, dont les contrôles techniques, ne prouvent pas l’identité ou la présence de candidats. Aucune séance humaine ni réception S0 n’est déduite du journal. L’authentification du propriétaire reste obligatoire pour lire les listes et les exports.
