from abc import ABC, abstractmethod
from dataclasses import dataclass
from enum import Enum

from app.domain.extraction import NormalizedExtraction


class Severity(str, Enum):
    CRITICAL = "critical"
    INFORMATIVE = "informative"


@dataclass(frozen=True)
class RuleResult:
    name: str
    severity: Severity
    passed: bool
    reason: str


class Rule(ABC):
    """Regla deterministica sobre los campos extraidos.

    `requires` lista los campos que la version de prompt debe extraer para que
    la regla pueda evaluarse. `severity` es la criticidad por defecto; cada
    version de prompt puede sobreescribirla al construir la regla.
    """

    name: str
    description: str = ""
    requires: tuple[str, ...] = ()
    severity: Severity

    def __init__(self, severity: Severity | None = None) -> None:
        if severity is not None:
            self.severity = severity

    @abstractmethod
    def check(self, target: NormalizedExtraction) -> RuleResult: ...


class RuleEngine:
    """Aplica una secuencia de reglas sobre una extraccion normalizada."""

    def __init__(self, rules: list[Rule]) -> None:
        self._rules = rules

    def evaluate(self, target: NormalizedExtraction) -> list[RuleResult]:
        return [rule.check(target) for rule in self._rules]
