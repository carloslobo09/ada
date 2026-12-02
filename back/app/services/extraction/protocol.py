from abc import ABC, abstractmethod
from dataclasses import dataclass
from pathlib import Path
from typing import Any

from app.schemas.extraction import FieldExtractionSchema


@dataclass(frozen=True)
class DniExtractionResult:
    fields: dict[str, FieldExtractionSchema]
    raw_response: dict[str, Any]


class Extractor(ABC):
    """Puerto del extractor. Gemini y Mock son sus adaptadores."""

    @abstractmethod
    def extract(self, file_path: Path, content_type: str) -> DniExtractionResult: ...
