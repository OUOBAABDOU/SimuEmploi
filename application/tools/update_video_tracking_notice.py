"""Add the optional activity notice to the existing video player once."""

from pathlib import Path

path = Path(__file__).resolve().parents[1] / "demo/public/video.html"
source = path.read_text(encoding="utf-8")
if 'id="activity-consent"' not in source:
    source = source.replace(
        '<script src="/video.js" defer></script>',
        '<script src="/activity.js" defer></script><script src="/video.js" defer></script>',
    )
    source = source.replace(
        '<section class="video-chapters"',
        '<details class="notice"><summary>Suivi facultatif de la lecture</summary>'
        "<p>Le responsable compte les demandes de cette page. Avec votre accord ci-dessous, "
        "les lancements et la fin de lecture sont aussi signalés sous un code aléatoire, "
        "sans identité ni adresse IP enregistrées dans ce journal. Conservation locale : "
        "30 jours. Ces signaux ne prouvent pas une lecture attentive. Le tunnel Cloudflare "
        'transporte les requêtes du site.</p><label class="consent">'
        '<input id="activity-consent" type="checkbox">J’accepte le suivi facultatif '
        'de la lecture.</label><p class="small muted">Vous pouvez décocher cette option '
        "à tout moment. Les événements déjà reçus expirent après 30 jours.</p></details>"
        '<section class="video-chapters"',
    )
if 'id="activate-video-profile"' not in source:
    marker = '<details class="notice"><summary>Suivi facultatif de la lecture</summary>'
    start = source.index(marker)
    end = source.index("</details>", start) + len("</details>")
    source = (
        source[:start]
        + (
            '<details class="notice"><summary>Suivi facultatif de la lecture</summary>'
            "<p>Avec votre accord, votre pseudonyme et un code commun relient les ouvertures, "
            "lectures et téléchargements dans ce navigateur. Le profil déclaré est visible "
            "uniquement dans l’admin privé pendant 30 jours. Aucun texte de réponse, adresse IP, "
            "e-mail ou téléphone n’est recueilli par ce suivi. Le tunnel Cloudflare transporte "
            "les requêtes du site.</p><label>Pseudonyme pour le suivi facultatif"
            '<input id="tester-pseudonym" minlength="2" maxlength="40" autocomplete="off" '
            'placeholder="Ex. : Testeur A"></label><label class="consent">'
            '<input id="activity-consent" type="checkbox">J’accepte que mes actions soient '
            "reliées à mon profil déclaré dans l’administration privée.</label>"
            '<button id="activate-video-profile" class="button secondary" type="button">'
            'Activer le suivi de cette lecture</button><p id="identity-status" role="status" '
            'class="small muted">Le suivi détaillé est désactivé.</p>'
            '<p class="small muted">Le code est conservé dans ce navigateur pendant 24 heures '
            "maximum sur ce site. Décochez pour arrêter le suivi ; les informations déjà "
            "reçues restent jusqu’à expiration. Une lecture signalée ne prouve pas la "
            "compréhension de la vidéo.</p></details>"
        )
        + source[end:]
    )
if 'id="visitor-status"' not in source:
    source = source.replace(
        '<details class="notice"><summary>Suivi facultatif de la lecture</summary>',
        '<div class="notice"><strong>Un code visiteur est créé automatiquement.</strong>'
        '<p id="visitor-status" role="status">Chargement du code de ce navigateur…</p>'
        '<p class="small muted">Les pages et fichiers demandés sont regroupés sous ce code dans '
        "l’administration privée, sans formulaire, pendant 24 heures maximum. Ce code ne vérifie "
        "pas votre identité. Aucune IP ni empreinte d’appareil n’est conservée dans ce journal. "
        "Conservation des enregistrements : 30 jours sur le poste hôte.</p></div>"
        '<details class="notice"><summary>Suivi facultatif de la lecture</summary>',
    )
source = source.replace(
    "Avec votre accord, votre pseudonyme et un code commun relient les ouvertures, ",
    "Avec votre accord, votre pseudonyme est rapproché du code visiteur et relie les ouvertures, ",
)
source = source.replace(
    "Décochez pour arrêter le suivi ; les informations déjà ",
    "Décochez pour arrêter le suivi détaillé : les prochains accès utilisent un "
    "nouveau code visiteur "
    "anonyme. Les informations déjà ",
)
path.write_text(source, encoding="utf-8")
print("Notice de suivi facultatif vidéo présente.")
