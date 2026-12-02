from dataclasses import dataclass, field
from typing import Any


@dataclass(frozen=True)
class NormalizedExtraction:
    """Campos extraidos por el modelo, con los nombres de `extraction_fields`."""

    values: dict[str, str]
    confidences: dict[str, float] = field(default_factory=dict)
    raw: dict[str, Any] = field(default_factory=dict)
