"""Create the public, four-page candidate test guide, without admin credentials."""

from pathlib import Path
from xml.sax.saxutils import escape

from reportlab.graphics.barcode.qr import QrCodeWidget
from reportlab.graphics.shapes import Drawing
from reportlab.lib import colors
from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
from reportlab.lib.units import mm
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.platypus import (
    KeepTogether,
    PageBreak,
    Paragraph,
    SimpleDocTemplate,
    Spacer,
    Table,
    TableStyle,
)

ROOT = Path(__file__).resolve().parents[2]
OUTPUT = ROOT / "output/pdf/SimuEmploi_Guide_Essais_Autonomes_S0.pdf"
OUTPUT.parent.mkdir(parents=True, exist_ok=True)
BASE = (ROOT / ".tooling/demo/lien-public.txt").read_text(encoding="utf-8-sig").strip()
GREEN = colors.HexColor("#245E4A")
INK = colors.HexColor("#183D32")
MUTED = colors.HexColor("#5C6D62")
PALE = colors.HexColor("#ECF2E8")
pdfmetrics.registerFont(TTFont("Arial", "C:/Windows/Fonts/arial.ttf"))
pdfmetrics.registerFont(TTFont("ArialBold", "C:/Windows/Fonts/arialbd.ttf"))
pdfmetrics.registerFontFamily("Arial", normal="Arial", bold="ArialBold")
styles = getSampleStyleSheet()
styles.add(
    ParagraphStyle(
        "BodyFR",
        fontName="Arial",
        fontSize=10.3,
        leading=15,
        textColor=INK,
        spaceAfter=9,
    )
)
styles.add(
    ParagraphStyle("SmallFR", parent=styles["BodyFR"], fontSize=9, leading=13, textColor=MUTED)
)
styles.add(
    ParagraphStyle(
        "TitleFR",
        fontName="ArialBold",
        fontSize=29,
        leading=34,
        textColor=GREEN,
        spaceAfter=16,
    )
)
styles.add(
    ParagraphStyle(
        "HeadingFR",
        fontName="ArialBold",
        fontSize=16,
        leading=21,
        textColor=GREEN,
        spaceBefore=10,
        spaceAfter=12,
    )
)
styles.add(
    ParagraphStyle(
        "TaskFR",
        fontName="ArialBold",
        fontSize=12,
        leading=16,
        textColor=GREEN,
        spaceAfter=8,
    )
)


def p(text, style="BodyFR"):
    return Paragraph(text, styles[style])


def box(text):
    table = Table([[p(text)]], colWidths=[170 * mm])
    table.setStyle(
        TableStyle(
            [
                ("BACKGROUND", (0, 0), (-1, -1), PALE),
                ("BOX", (0, 0), (-1, -1), 0.7, colors.HexColor("#CADBC5")),
                ("LEFTPADDING", (0, 0), (-1, -1), 14),
                ("RIGHTPADDING", (0, 0), (-1, -1), 14),
                ("TOPPADDING", (0, 0), (-1, -1), 12),
                ("BOTTOMPADDING", (0, 0), (-1, -1), 5),
            ]
        )
    )
    return table


def footer(canvas, doc):
    canvas.saveState()
    canvas.setStrokeColor(colors.HexColor("#D9E3D4"))
    canvas.line(20 * mm, 17 * mm, 190 * mm, 17 * mm)
    canvas.setFont("Arial", 8)
    canvas.setFillColor(MUTED)
    canvas.drawString(
        20 * mm, 12 * mm, "SimuEmploi | Essais autonomes S0 | 22 novembre 2026 | v1.2"
    )
    canvas.drawRightString(190 * mm, 12 * mm, f"{doc.page} / 4")
    canvas.restoreState()


story = []
story += [
    p("GUIDE DES TESTEURS", "SmallFR"),
    p("Essayez SimuEmploi.<br/>Racontez votre expérience.", "TitleFR"),
    p("Premier stage ou premier emploi - Burkina Faso, puis AES", "SmallFR"),
    Spacer(1, 10),
    box(
        "<b>Nous testons les écrans, pas vos capacités.</b><br/>La démo utilise des "
        "réponses et retours "
        "fictifs. Aucun compte réel, aucune analyse IA et aucun enregistrement audio ou "
        "vidéo. Elle ne "
        "garantit pas une embauche."
    ),
    Spacer(1, 12),
]
qr = QrCodeWidget(BASE + "/#essai")
bounds = qr.getBounds()
qr_draw = Drawing(
    92,
    92,
    transform=[92 / (bounds[2] - bounds[0]), 0, 0, 92 / (bounds[3] - bounds[1]), 0, 0],
)
qr_draw.add(qr)
links = p(
    '<b>Accès au test</b><br/><link href="'
    + escape(BASE + "/#essai")
    + '" color="#245E4A">Ouvrir le guide en ligne</link><br/>'
    + escape(BASE)
    + '<br/><link href="'
    + escape(BASE + "/video")
    + '" color="#245E4A">Regarder la vidéo explicative</link>',
    "SmallFR",
)
story.append(
    Table(
        [[qr_draw, links]],
        colWidths=[38 * mm, 132 * mm],
        style=TableStyle([("VALIGN", (0, 0), (-1, -1), "MIDDLE")]),
    )
)
story += [
    p("Avant de commencer", "HeadingFR"),
    p(
        "Prévoyez environ <b>35 à 45 minutes</b>, sur votre téléphone ou ordinateur. "
        "Aucune installation "
        "n’est nécessaire. Commencez par votre propre découverte ; regardez ensuite la "
        "vidéo si vous avez "
        "besoin d’aide. Si vous l’avez déjà vue, précisez-le dans le bilan."
    ),
    p(
        "<b>1.</b> Choisissez votre pays réel, votre rôle et l’objectif essayé. Si vous "
        "ne préparez pas "
        "actuellement un premier stage ou emploi, choisissez « Relecteur / développeur "
        "» et expliquez votre "
        "contexte dans le bilan, sans donner votre nom."
    ),
    p(
        "<b>2.</b> Acceptez volontairement la participation, puis cliquez sur "
        "<b>Démarrer ma séance</b>. Pour "
        "le suivi facultatif, choisissez un pseudonyme reconnaissable par le "
        "coordinateur. Le code identifie "
        "le compte rendu et, avec votre accord, vos actions. Une personne effectue une "
        "seule séance pour "
        "cette première boucle."
    ),
    p(
        "<b>3.</b> Renseignez un résultat et une note factuelle pour chaque tâche. "
        "Utilisez une réponse "
        "inventée, sans CV, coordonnées ou informations personnelles. Vous pouvez "
        "arrêter à tout moment."
    ),
    box(
        "<b>Conservez vos notes.</b> Elles restent en mémoire du navigateur : "
        "téléchargez le compte rendu "
        "avant de fermer ou recharger la page. Le téléchargement ne l’envoie pas au coordinateur."
    ),
    PageBreak(),
]

tasks = [
    (
        "T01",
        "Comprendre le service",
        "Expliquez avec vos mots à quoi sert SimuEmploi et ce qu’il ne garantit pas.",
        "Dites ce que vous pensez pouvoir préparer et ce qui reste fictif.",
    ),
    (
        "T02",
        "Choisir un exercice",
        "Trouvez un exercice adapté à un premier stage ou emploi, puis lisez son objectif.",
        "Notez votre choix et les mots qui vous ont aidé ou gêné.",
    ),
    (
        "T03",
        "Répondre et trouver une aide",
        "Commencez l’exercice. Écrivez une réponse inventée et cherchez une aide si nécessaire.",
        "Une expérience scolaire, personnelle ou informelle peut servir d’exemple. "
        "Notez où vous avez "
        "cherché.",
    ),
    (
        "T04",
        "Comprendre une coupure",
        "Explorez la situation « Connexion interrompue ». Essayez de valider et "
        "expliquez où se trouve la "
        "réponse.",
        "Distinguez le brouillon de maquette d’un envoi au serveur. Si vous ne trouvez "
        "pas la simulation, "
        "notez-le avant d’utiliser l’exemple.",
    ),
    (
        "T05",
        "Faire une pause et revenir",
        "Faites une pause, revenez à l’accueil et retrouvez votre réponse dans la même page.",
        "Notez si vous trouvez la reprise. Ne rechargez pas la page : elle perd son brouillon en "
        "mémoire.",
    ),
    (
        "T06",
        "Comprendre un retour indisponible",
        "Après une validation simulée, explorez « Analyse indisponible » et expliquez "
        "ce que vous pouvez "
        "faire.",
        "Distinguez la conservation affichée de la réponse et la disponibilité du "
        "retour. Le serveur ne "
        "conserve aucune réponse de cet essai.",
    ),
    (
        "T07",
        "Lire un rapport partiel",
        "Explorez le rapport partiel et choisissez un point à retravailler.",
        "Expliquez le conseil utile et ce qui manque. Les retours sont fictifs ; aucune "
        "note globale ne "
        "décide de votre employabilité.",
    ),
    (
        "T08",
        "Annuler une suppression",
        "Trouvez la demande de suppression dans le compte de maquette, puis annulez-la.",
        "Notez si vous comprenez la confirmation et l’annulation. Il n’existe aucun "
        "compte réel dans cette "
        "démo.",
    ),
    (
        "T09",
        "Comprendre la relance",
        "Validez une réponse fictive et demandez la question suivante. Expliquez son "
        "lien avec le tour "
        "précédent.",
        "Comparez avec une autre réponse si possible. La maquette utilise une règle locale ; aucun "
        "fournisseur IA n’est appelé.",
    ),
    (
        "T10",
        "Réessayer une question",
        "Explorez « Question suivante indisponible ». Retrouvez votre réponse et une "
        "possibilité de "
        "réessayer.",
        "Notez ce qui reste visible et la suite possible. Si une tâche ne peut pas être "
        "reproduite seul, "
        "indiquez « Non réalisé » avec la raison.",
    ),
]
for part in range(2):
    story += [
        p(f"Les dix tâches - partie {part + 1}", "TitleFR"),
        p(
            "Dans l’espace Candidat, cherchez d’abord vous-même. Sur téléphone, utilisez « "
            "Ouvrir en grand », "
            "puis revenez dans le guide pour vos notes.",
            "SmallFR",
        ),
        Spacer(1, 10),
    ]
    for code, title, instruction, observation in tasks[part * 5 : part * 5 + 5]:
        story.append(
            KeepTogether(
                [
                    p(f"{code}  {title}", "TaskFR"),
                    p(instruction),
                    p("<b>À raconter :</b> " + observation, "SmallFR"),
                    Spacer(1, 11),
                ]
            )
        )
    story += [
        box(
            "<b>Un résultat réel pour chaque tâche :</b> réussi sans aide, réussi avec "
            "aide, échec ou non "
            "réalisé. Décrivez votre action et ce qui vous a bloqué. Un exemple automatique "
            "ne constitue "
            "pas un succès observé."
        ),
        PageBreak(),
    ]

story += [
    p("Terminer et transmettre", "TitleFR"),
    p(
        "Dans le <b>Bilan de la séance</b>, racontez ce qui était clair, le mot "
        "difficile, l’étape qui vous "
        "ferait abandonner et le conseil utile. Expliquez ce que vous pensez être "
        "conservé ou envoyé. "
        "Précisez l’aide reçue et si vous avez regardé la vidéo avant l’essai."
    ),
    p(
        "Pour chaque tâche, choisissez un résultat, rédigez une note puis cliquez sur "
        "<b>Enregistrer cette "
        "tâche et continuer</b>. Après T10, renseignez le bilan et cliquez sur "
        "<b>Valider mon compte rendu</b>, "
        "puis <b>Télécharger le compte rendu</b>. Les éléments manquants disposent de "
        "boutons pour les "
        "compléter. Un fichier partiel reste utile si vous avez dû arrêter."
    ),
    box(
        "<b>Remettez le fichier JSON au coordinateur par votre canal "
        "habituel.</b><br/>Le site ne transmet "
        "pas les réponses, notes ou comptes rendus automatiquement. Ne remplacez pas "
        "une tâche non réalisée "
        "par un succès supposé."
    ),
    p("Audio et vidéo : exploration complémentaire", "HeadingFR"),
    p(
        "Après les dix tâches, l’espace <b>Médias</b> permet de voir les réglages, la "
        "relecture et le direct "
        "simulé. Aucun accès au micro ou à la caméra n’est nécessaire. Ces explorations "
        "ne remplacent pas "
        "les tâches du parcours candidat."
    ),
    p("Utilisation des liens et suivi facultatif", "HeadingFR"),
    p(
        "Dès l’ouverture, un <b>code visiteur automatique VIS</b> regroupe les pages et "
        "fichiers demandés par "
        "ce navigateur pendant 24 heures maximum, sans formulaire. Il est visible dans "
        "l’admin privé. Il ne "
        "vérifie pas votre identité : un autre navigateur ou des cookies supprimés "
        "créent un nouveau code. "
        "Les rechargements et contrôles techniques ne comptent pas des personnes."
    ),
    p(
        "Avec votre <b>accord facultatif</b>, votre pseudonyme, pays, objectif, rôle et "
        "écran déclarés sont "
        "rapprochés du code VIS. Les débuts d’essai, consignes, exemples et demandes "
        "d’export sont alors "
        "signalés avec l’heure et le nombre de tâches renseignées. Aucune réponse, "
        "note, IP, empreinte "
        "d’appareil, e-mail ou téléphone n’est recueilli dans ce journal."
    ),
    p(
        "Conservation : <b>30 jours sur l’ordinateur hôte</b>, avec purge à la "
        "prochaine utilisation. Décochez "
        "pour arrêter le suivi détaillé ; les prochains accès utilisent un nouveau code "
        "visiteur anonyme. Les "
        "données déjà reçues restent jusqu’à expiration. L’essai fonctionne sans profil "
        "déclaré. Le tunnel "
        "Cloudflare transporte les requêtes du site."
    ),
    p("Si le lien ne fonctionne plus", "HeadingFR"),
    p(
        "Contactez le coordinateur : son ordinateur doit rester allumé, connecté et "
        "hors veille. Le lien est "
        "temporaire et peut changer après un redémarrage du tunnel. Ce PDF conserve le "
        "lien disponible au "
        "22 novembre 2026."
    ),
    p(
        "Les quatre personnes annoncées disponibles ne sont pas des essais déjà "
        "réalisés. Les comptes "
        "rendus restent à relire et les difficultés à traiter avant la réception de S0.",
        "SmallFR",
    ),
]

doc = SimpleDocTemplate(
    str(OUTPUT),
    pagesize=(210 * mm, 297 * mm),
    rightMargin=20 * mm,
    leftMargin=20 * mm,
    topMargin=20 * mm,
    bottomMargin=24 * mm,
    title="SimuEmploi - Guide des essais autonomes S0",
    author="SimuEmploi",
)
doc.build(story, onFirstPage=footer, onLaterPages=footer)
print(OUTPUT)
