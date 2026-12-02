"""Catalogo de reglas por tipo documental. Cada version de prompt elige cuales
aplica y con que criticidad.

La clave es el slug del tipo, que no cambia si un admin lo renombra.
"""

from typing import Any

from app.services.rules.dni_rules import DNI_RULES
from app.services.rules.engine import Rule, Severity

_CATALOG: dict[str, tuple[type[Rule], ...]] = {
    "dni-argentino": DNI_RULES,
}


def catalog_for_tipo(slug: str) -> tuple[type[Rule], ...]:
    return _CATALOG.get(slug, ())


def default_rules_config(slug: str) -> list[dict[str, Any]]:
    return [
        {
            "name": rule.name,
            "enabled": True,
            "critical": rule.severity == Severity.CRITICAL,
        }
        for rule in catalog_for_tipo(slug)
    ]


def build_rules(slug: str, rules_config: list[dict[str, Any]] | None) -> list[Rule]:
    """Sin configuracion se usan todas las reglas del tipo con su criticidad por defecto."""
    by_name = {rule.name: rule for rule in catalog_for_tipo(slug)}
    if rules_config is None:
        return [rule() for rule in by_name.values()]

    rules: list[Rule] = []
    for item in rules_config:
        rule_cls = by_name.get(item["name"])
        if rule_cls is None or not item.get("enabled", True):
            continue
        severity = Severity.CRITICAL if item["critical"] else Severity.INFORMATIVE
        rules.append(rule_cls(severity))
    return rules


def validate_rules_config(
    slug: str,
    rules_config: list[dict[str, Any]],
    extraction_field_names: list[str],
) -> list[str]:
    by_name = {rule.name: rule for rule in catalog_for_tipo(slug)}
    extracted = set(extraction_field_names)
    problems: list[str] = []
    seen: set[str] = set()
    for item in rules_config:
        name = item["name"]
        if name in seen:
            problems.append(f"La regla '{name}' esta repetida.")
            continue
        seen.add(name)
        rule_cls = by_name.get(name)
        if rule_cls is None:
            problems.append(f"La regla '{name}' no existe para este tipo de documento.")
            continue
        if not item.get("enabled", True):
            continue
        missing = [field for field in rule_cls.requires if field not in extracted]
        if missing:
            problems.append(
                f"La regla '{name}' necesita campos que esta version no extrae: "
                f"{', '.join(missing)}."
            )
    return problems
