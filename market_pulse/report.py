"""
Couche de narration métier.
Transforme les sorties techniques du moteur en rapport actionnable.
Probabilités et scores restent exploratoires / non calibrés.
"""
from __future__ import annotations
from typing import Any


STATE_LABELS = {
    "equilibre": "Équilibre",
    "tension": "Tension",
    "detente": "Détente",
}

STATE_EMOJI = {
    "equilibre": "⚖️",
    "tension": "🌡️",
    "detente": "📉",
}

# Traduction des drivers techniques → langage métier
DRIVER_MAP = {
    "momentum haussier": "Hausse récente des prix internationaux",
    "momentum baissier": "Baisse récente des prix internationaux",
    "anomalie haussiere": "Mouvement de prix inhabituellement fort à la hausse",
    "anomalie baissiere": "Mouvement de prix inhabituellement fort à la baisse",
    "momentum x volatilite": "Volatilité élevée combinée à une tendance directionnelle",
    "commerce (valeur unitaire)": "Évolution des prix unitaires à l'importation",
    "change USD/XOF defavorable": "Renforcement du dollar face au FCFA (importations plus chères)",
    "change USD/XOF favorable": "Affaiblissement du dollar face au FCFA (importations moins chères)",
}


def _level_from_score(score: float) -> str:
    if score >= 70:
        return "élevée"
    if score >= 55:
        return "modérée"
    if score >= 40:
        return "faible"
    return "très faible"


def _tension_label(state: str, score: float) -> str:
    if state == "tension":
        return f"Tension {_level_from_score(score)}"
    if state == "detente":
        return f"Détente {_level_from_score(100 - score)}"
    return "Équilibre relatif"


EXPORT_DRIVER_MAP = {
    "change USD/XOF defavorable": "Renforcement du dollar face au FCFA (recettes d'export plus élevées en FCFA)",
    "change USD/XOF favorable": "Affaiblissement du dollar face au FCFA (recettes d'export plus faibles en FCFA)",
}


def _build_drivers_text(drivers: list[dict], mode: str = "import") -> list[str]:
    lines = []
    for d in drivers[:5]:
        names = {**DRIVER_MAP, **(EXPORT_DRIVER_MAP if mode == "export" else {})}
        name = names.get(d["driver"], d["driver"])
        state = STATE_LABELS.get(d["state"], d["state"])
        lines.append(f"• {name} (pousse vers {state.lower()})")
    return lines


def _export_actions(decision: dict | None, buyers: dict | None) -> list[str]:
    if not decision:
        return []
    out = [decision["message"]]
    if decision.get("action") == "search_buyers" and buyers:
        top = [b["country"] for b in buyers["buyers"] if b["tier"] == 1]
        if top:
            out.append("Marchés prioritaires à sonder : " + ", ".join(top) + ".")
    return out


def _suggested_actions(state: str, score: float, p_up: float, horizon: int) -> dict[str, list[str]]:
    """Actions différenciées par type d'acteur. Exploratoires."""
    actions = {
        "importateurs": [],
        "negociants": [],
        "observateurs": [],
    }

    if state == "tension" and score >= 60:
        actions["importateurs"] = [
            f"Envisager de sécuriser une partie des volumes sur les {horizon} prochains mois.",
            "Surveiller de près l'évolution du dollar et des prix FOB/CFR.",
            "Éviter de rester trop exposé à un achat de dernière minute.",
        ]
        actions["negociants"] = [
            "Opportunité potentielle de couverture ou de positionnement anticipé.",
            "Surveiller les délais de livraison et la disponibilité de fret.",
        ]
        actions["observateurs"] = [
            "Le marché montre des signaux de tension. Suivre les prochains indicateurs de production et de change.",
        ]
    elif state == "detente" and score <= 40:
        actions["importateurs"] = [
            "Fenêtre potentiellement favorable pour des achats opportunistes.",
            "Comparer les offres et négocier des conditions de paiement.",
        ]
        actions["negociants"] = [
            "Risque de compression des marges si la détente se prolonge.",
        ]
        actions["observateurs"] = [
            "Signaux de détente. Surveiller un éventuel rebond ou une stabilisation.",
        ]
    else:
        actions["importateurs"] = [
            "Pas de signal fort. Maintenir une couverture progressive habituelle.",
            "Rester attentif aux prochains mouvements de change et de prix.",
        ]
        actions["negociants"] = [
            "Marché sans direction claire. Privilégier la flexibilité.",
        ]
        actions["observateurs"] = [
            "Situation globalement équilibrée. Continuer la veille hebdomadaire.",
        ]

    return actions


def build_report(result: dict[str, Any], market_name: str = "Riz – Bénin (importations)",
                 horizon: int = 3, current_price: float | None = None) -> dict[str, Any]:
    """
    Construit un rapport structuré et narratif à partir de la sortie du moteur.

    Retourne un dict prêt pour affichage (Streamlit, HTML, email, API).
    """
    state = result.get("market_state", "equilibre")
    score = float(result.get("pulse_score", 50))
    probs = result.get("probabilities", {})
    drivers = result.get("drivers", [])
    forecast = result.get("forecast", {})
    p_up = float(result.get("p_up", 0.5))
    p_up_5 = float(result.get("p_up_5pct", 0.0))
    p_down_5 = float(result.get("p_down_5pct", 0.0))
    coverage = float(result.get("history_coverage", 0.0))
    missing = result.get("missing_components", [])
    components = result.get("components", {})
    local_forecast = result.get("local_forecast_xof_at_current_fx")
    usd_xof = result.get("usd_xof")

    tension_label = _tension_label(state, score)
    emoji = STATE_EMOJI.get(state, "📊")

    # Texte de situation
    situation = (
        f"{emoji} **{tension_label}** (score {score:.0f}/100). "
        f"État dominant : {STATE_LABELS.get(state, state)}. "
        f"Probabilités exploratoires — Équilibre {probs.get('equilibre', 0)*100:.0f} %, "
        f"Tension {probs.get('tension', 0)*100:.0f} %, "
        f"Détente {probs.get('detente', 0)*100:.0f} %."
    )

    # Drivers en langage métier
    drivers_text = _build_drivers_text(drivers, result.get("mode", "import"))

    # Conséquences probables
    consequences = []
    if p_up > 0.55:
        consequences.append(
            f"Probabilité exploratoire de hausse du prix international à {horizon} mois : {p_up*100:.0f} %."
        )
    elif p_up < 0.45:
        consequences.append(
            f"Probabilité exploratoire de baisse du prix international à {horizon} mois : {(1-p_up)*100:.0f} %."
        )
    else:
        consequences.append(
            f"Pas de direction dominante claire à {horizon} mois (probabilité de hausse ≈ {p_up*100:.0f} %)."
        )

    if p_up_5 > 0.30:
        consequences.append(
            f"Chance non négligeable d'une hausse ≥ 5 % : {p_up_5*100:.0f} %."
        )
    if p_down_5 > 0.30:
        consequences.append(
            f"Chance non négligeable d'une baisse ≥ 5 % : {p_down_5*100:.0f} %."
        )

    if forecast:
        p10, p50, p90 = forecast.get("p10"), forecast.get("p50"), forecast.get("p90")
        if p10 and p50 and p90:
            consequences.append(
                f"Fourchette simulée (P10–P90) : {p10:.2f} → {p90:.2f} "
                f"(médiane {p50:.2f}) en devise du contrat."
            )

    data_source = result.get("data_source", "unknown")
    unit_label = result.get("unit_local") or ("FCFA / tonne" if data_source == "pink_sheet" else "FCFA / quintal")

    if local_forecast and usd_xof:
        consequences.append(
            f"Au change actuel (1 USD ≈ {usd_xof:.0f} FCFA), fourchette indicative en {unit_label} "
            f"(hors fret, droits et marges) : "
            f"{local_forecast.get('p10', 0):.0f} – {local_forecast.get('p90', 0):.0f} "
            f"(médiane {local_forecast.get('p50', 0):.0f})."
        )

    actions = _suggested_actions(state, score, p_up, horizon)
    decision = result.get("decision")
    if result.get("mode") == "export":
        actions["exportateurs"] = _export_actions(decision, result.get("buyers"))

    # Avertissements dynamiques selon la source
    warnings = [
        "Les probabilités et le score sont exploratoires et non calibrés.",
    ]
    if data_source == "pink_sheet":
        warnings.append(
            "Prix de référence internationaux (World Bank Pink Sheet ou série manuelle). "
            "Ce n'est pas un prix CFR/FOB local (fret et primes non inclus)."
        )
        if result.get("product") == "sucre_ic45":
            warnings.append("Sucre IC45 : le prix utilisé est un proxy (sucre brut mondial) sauf série manuelle IC45 fournie.")
    else:
        warnings.append(
            "Les prix utilisés sont des contrats à terme (CBOT) et non la cotation d'exportation de référence."
        )
    if missing:
        warnings.append(f"Composantes manquantes dans le score : {', '.join(missing)}.")
    if coverage < 0.8:
        warnings.append(f"Couverture historique limitée ({coverage*100:.0f} %). Interpréter avec prudence.")

    if decision and decision.get("reliability") in ("faible", "non évaluée"):
        warnings.append(f"Fiabilité du signal {decision['reliability']} : {decision['reliability_note']}")
    report = {
        "decision": decision,
        "buyers": result.get("buyers"),
        "title": f"Market Pulse — {market_name}",
        "horizon_months": horizon,
        "score": score,
        "state": state,
        "state_label": STATE_LABELS.get(state, state),
        "tension_label": tension_label,
        "emoji": emoji,
        "situation": situation,
        "drivers": drivers_text,
        "raw_drivers": drivers,
        "consequences": consequences,
        "actions": actions,
        "probabilities": probs,
        "forecast": forecast,
        "local_forecast_xof": local_forecast,
        "usd_xof": usd_xof,
        "current_price": current_price,
        "p_up": p_up,
        "p_up_5pct": p_up_5,
        "p_down_5pct": p_down_5,
        "history_coverage": coverage,
        "components": components,
        "missing_components": missing,
        "warnings": warnings,
        "calibrated": False,
    }
    return report


def report_to_markdown(report: dict[str, Any]) -> str:
    """Version texte / markdown prête pour email ou affichage simple."""
    lines = [
        f"# {report['title']}",
        "",
        f"**{report['emoji']} {report['tension_label']}** — Score {report['score']:.0f}/100",
        "",
        "## Situation",
        report["situation"].replace("**", ""),
        "",
        "## Princip signaux",
    ]
    if report["drivers"]:
        lines.extend(report["drivers"])
    else:
        lines.append("• Aucun signal marqué.")
    lines += ["", "## Conséquences probables (exploratoires)"]
    lines.extend(f"• {c}" for c in report["consequences"])
    lines += ["", "## Actions suggérées"]
    for actor, acts in report["actions"].items():
        lines.append(f"**{actor.capitalize()}**")
        lines.extend(f"  – {a}" for a in acts)
    lines += ["", "## Avertissements"]
    lines.extend(f"• {w}" for w in report["warnings"])
    lines.append("")
    lines.append("_Outil de veille. Ne constitue pas une recommandation d'achat ou de vente._")
    return "\n".join(lines)
