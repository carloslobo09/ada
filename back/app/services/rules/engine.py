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
    """`requires`: campos que la version debe extraer para poder evaluar la regla.
    `severity`: criticidad por defecto; cada version puede cambiarla.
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
    def __init__(self, rules: list[Rule]) -> None:
        self._rules = rules

    def evaluate(self, target: NormalizedExtraction) -> list[RuleResult]:
        return [rule.check(target) for rule in self._rules]
