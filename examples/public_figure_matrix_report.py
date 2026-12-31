"""Write a French Markdown report from completed public-figure simulations."""

from pathlib import Path
from typing import Any, Mapping, Sequence


_COVERAGE_LABELS = {
    "bilateral": "Couverture bilatérale",
    "unilateral": "Couverture unilatérale",
    "silent": "Couverture silencieuse",
}
_PERIOD_LABELS = {
    "same_cutoff": "Même date de clôture",
    "cross_period": "Dates de clôture différentes",
}


def _plain(value: Any) -> str:
    text = " ".join(str(value).split())
    for mark in ("\\", "`", "*", "_", "[", "]", "<", ">", "|"):
        text = text.replace(mark, "\\" + mark)
    return text


def _source_links(references: Sequence[Mapping[str, Any]]) -> str:
    links = {}
    for reference in references:
        source = reference["source"]
        label = _plain(f"{source['title']}, {source['published_on']}")
        links[f"[{label}](<{source['url']}>)"] = None
    return " · ".join(links)


def _turn_line(number: int, turn: Mapping[str, Any]) -> str:
    parts = [f"**{_plain(turn['name'])}** · thème `{turn['agenda']}`."]
    if turn["observed_move"]:
        parts.append(f"Signal reçu `{turn['observed_move']}`.")
    if turn["tendency"] is None:
        parts.append("Aucune réponse modélisée.")
    else:
        tendency = f"Tendance `{turn['tendency']}`"
        if turn["score"] is not None:
            score = f"{turn['score']:.3f}".replace(".", ",")
            tendency += f" (score {score})"
        parts.append(tendency + ".")
    if turn["proposition"]:
        proposition = _plain(turn["proposition"])
        ending = "" if proposition.endswith((".", "!", "?", "…")) else "."
        parts.append(f"Proposition simulée — {proposition}{ending}")
    sources = _source_links(turn["references"])
    if sources:
        parts.append(sources)
    return f"{number}. " + " ".join(parts)


def write_report(path: Path, summary: Mapping[str, Any], showcases: Sequence[Mapping[str, Any]]) -> None:
    """Write the supplied aggregate results and selected runs as static UTF-8 Markdown."""
    metrics = [
        ("Personnalités publiques représentées", summary["figures"]),
        ("Paires de profils", summary["pairs"]),
        ("Parcours de thèmes cumulés sur les paires", summary["agenda_routes"]),
        ("Simulations", summary["simulations"]),
        ("Tours simulés", summary["turns"]),
        ("Historiques d’entrée distincts évalués", summary["unique_evaluations"]),
        ("Profils avec une règle de réponse conditionnelle", summary["reply_profiles"]),
        ("Simulations où le focus change au moins un score", summary["focus_score_effects"]),
        ("Simulations où le focus change la suite de tendances", summary["focus_tendency_effects"]),
    ]
    if "curated_cases" in summary:
        metrics.append(("Cas sélectionnés pour le rapport", summary["curated_cases"]))
    metrics.extend((label, summary["coverage"][key]) for key, label in _COVERAGE_LABELS.items())
    metrics.extend((label, summary["eras"][key]) for key, label in _PERIOD_LABELS.items())

    lines = [
        "# Matrice des échanges simulés",
        "",
        "Les échanges sont des mises en situation de profils publics documentés. "
        "Chaque proposition est une sortie du modèle. Les références indiquent les éléments publics mobilisés. "
        "Le score exprime l’activation d’une tendance dans le moteur. "
        "La capacité à prédire une réaction réelle demanderait une validation indépendante.",
        "",
        "La date de clôture borne les sources accessibles à chaque profil. "
        "Une paire à dates différentes croise deux états documentaires dans une scène fictive. "
        "Le focus expérimental renforce les mécanismes associés au niveau sélectionné. "
        "Les écarts sont mesurés pour les mêmes profils, le même parcours et le même ordre, "
        "en prenant comme référence les deux focus non renseignés.",
        "",
        "## Résultats d’ensemble",
        "",
        "| Indicateur | Nombre |",
        "| --- | ---: |",
    ]
    for label, value in metrics:
        count = f"{value:,}".replace(",", "\u202f")
        lines.append(f"| {label} | {count} |")

    lines.extend([
        "",
        "La couverture indique si deux profils, un seul profil ou aucun profil produit une réponse "
        "au cours de la simulation. Les parcours incluent des thèmes isolés et des suites de thèmes.",
    ])
    if "coverage_by_era" in summary:
        lines.extend([
            "",
            "| Clôture des sources | Bilatérale | Unilatérale | Silencieuse |",
            "| --- | ---: | ---: | ---: |",
        ])
        for key, label in _PERIOD_LABELS.items():
            coverage = summary["coverage_by_era"][key]
            values = " | ".join(f"{coverage[kind]:,}".replace(",", "\u202f") for kind in _COVERAGE_LABELS)
            lines.append(f"| {label} | {values} |")

    if showcases:
        lines.extend(["", "## Exemples d’échanges"])
    for showcase in showcases:
        turns = showcase["turns"]
        names = {turn["figure"]: turn["name"] for turn in turns}
        cutoffs = " · ".join(
            f"{_plain(names.get(figure, figure))} ({_plain(date)})"
            for figure, date in showcase["cutoffs"].items()
        )
        period = _PERIOD_LABELS.get(showcase["era"], _plain(showcase["era"]))
        lines.extend([
            "",
            f"### {_plain(showcase['title'])}",
            "",
            _plain(showcase["prompt"]),
            "",
            f"{period} · {cutoffs}.",
            "",
        ])
        lines.extend(_turn_line(number, turn) for number, turn in enumerate(turns, start=1))

    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text("\n".join(lines) + "\n", encoding="utf-8")
