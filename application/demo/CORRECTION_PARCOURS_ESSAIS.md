# Correction du parcours des essais — 22 novembre 2026

Le porteur rapporte des blocages dans les questions, les dix tâches et la validation du compte rendu. La correction concerne la démonstration S0 et ses maquettes.

Les défauts constatés dans le code étaient : absence de reprise visible après une question suivante indisponible ; absence de sortie du bouton Suivant à T10 ; prérequis de démarrage peu explicites ; pseudonyme trop court bloquant le formulaire même sans suivi facultatif ; appel à crypto.randomUUID sans solution pour des navigateurs plus anciens ; attente du profil sans délai limite ; retour forcé au parcours audio après une réponse texte ; seuil de vingt caractères non annoncé pour les réponses de secours ; nouvel entretien média reprenant au dernier numéro de question.

Les tâches disposent maintenant d’un bouton d’enregistrement explicite. Le dernier ouvre le bilan. La validation donne accès à chaque élément manquant. Un échec ou une tâche non réalisée avec sa raison n’empêche pas la complétude du compte rendu. Le téléchargement reste possible pour les notes partielles. Le lien temporaire du fichier reste disponible trente secondes et son élément est attaché au document avant le clic pour améliorer la compatibilité.

Le bouton Afficher l’écran à essayer règle la situation sans saisir de réponse ou d’observation. Le fichier note cette aide avec guidance_shown ; elle ne constitue pas une réussite observée. Les réponses et notes restent dans la page jusqu’à sa fermeture, sans envoi automatique ni nouvelle conservation persistante.

Les contrôles ont été effectués dans le serveur QA isolé sur 127.0.0.1:5181, avec des saisies explicitement synthétiques :

- Sept questions candidat, dont l’indisponibilité de la suivante, son réessai et la fin de l’entretien.
- Prérequis de participation, démarrage sans suivi détaillé, choix de résultat et note obligatoires.
- Dix tâches renseignées comme non réalisées pour contrôler le formulaire ; progression de 1/10 à 10/10.
- Liste des éléments manquants et retour vers T08 ; téléchargement d’un fichier partiel.
- Validation du formulaire complet et téléchargement : dix tâches, complete=true, missing=[], rôle reviewer, s0_received=false.
- Cinq réponses texte de secours, réponse vide refusée et réponse courte acceptée.
- Nouvel entretien audio repartant à la question 1, autorisation simulée explicite, cinq enregistrements/relectures/validations jusqu’à la fin.
- Dialogue vidéo simulé : cinq questions, confirmation et fin de l’entretien.

Les 43 tests serveur et administration passent. Les vérifications de syntaxe des scripts et le contrôle visuel de la page 4 du PDF complètent ces essais. Le PDF conserve quatre pages. La capture output/admin/simuemploi-validation-qa.png montre un compte rendu synthétique ; elle n’est pas une preuve d’essai candidat. Les fichiers QA restent sous .tooling/admin-qa ou dans les téléchargements de contrôle ; aucune preuve humaine ni réception S0 n’est créée.

Le lien public courant a été ouvert dans un nouvel onglet. Les nouveaux boutons et l’explication des prérequis avant validation ont été vérifiés sur ce site. Les pages et scripts sont lus à chaque requête : le serveur public et le tunnel restent actifs, sans changement de lien. Une page déjà ouverte doit être conservée pour ses notes ; sa fermeture ou son actualisation ne transfère pas ses brouillons à la nouvelle version.
