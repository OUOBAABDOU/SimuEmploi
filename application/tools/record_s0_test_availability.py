"""Record the sponsor's declared availability, without creating trial results."""

import json
from pathlib import Path

from refresh_s0_studio import refresh

target = Path(__file__).resolve().parents[1] / "docs/sprints/S0-cloture/preuves-humaines.json"
evidence = json.loads(target.read_text(encoding="utf-8"))
event_id = "2026-11-22-four-autonomous-testers-available"
history = evidence.setdefault("history", [])

if not any(entry.get("id") == event_id for entry in history):
    plan = evidence["candidate_test_plan"]
    previous_status = plan["status"]
    event = {
        "id": event_id,
        "date": "2026-11-22",
        "source": "Déclaration directe du porteur et deux réponses dans ce chat",
        "availability_reply": "ceux qui doivent faire les essai sont disiponible",
        "mode_reply": "En autonomie, chacun depuis son appareil",
        "profile_and_count_reply": "je ne sais pas , 4 d'abord",
        "available_people_reported": 4,
        "mode": "autonomous",
        "target_profile_confirmed": False,
        "scope": (
            "Quatre personnes disponibles selon le porteur. Leur pays, leur qualité "
            "de candidat au premier emploi/stage, leur accord et les résultats restent "
            "à établir. Aucune séance créée ; aucun avis de réception reçu."
        ),
        "previous_status": previous_status,
    }
    history.append(event)
    plan.setdefault("status_history", []).append(event.copy())
    plan.update(
        status="available_awaiting_autonomous_reports",
        status_confirmed_at="2026-11-22",
        status_source="Déclaration et réponses directes du porteur dans ce chat",
        available_people_reported=4,
        test_mode="autonomous",
        target_profile_confirmed=False,
        notes=(
            "Lancement de quatre essais autonomes. Pays, rôle et objectif à renseigner "
            "par chaque testeur ; accord à recueillir. Les exports restent des "
            "déclarations non validées jusqu’à relecture du contexte réel. "
            "Aucun participant ni résultat prérempli. Minimum de référence : trois "
            "séances candidates exploitables, cible cinq."
        ),
    )
    evidence["candidate_sessions_possible"] = True
    target.write_text(json.dumps(evidence, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print("Disponibilité et mode autonome enregistrés ; aucune séance ajoutée.")
else:
    print("Déclaration déjà enregistrée ; registre préservé.")

refresh()
