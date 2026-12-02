from app.domain.extraction import NormalizedExtraction
from app.services.extraction.protocol import DniExtractionResult


def normalize_extraction(extraction: DniExtractionResult) -> NormalizedExtraction:
    """Solo hace strip. Las demas normalizaciones las aplica la validacion cruzada."""
    values = {name: f.value.strip() for name, f in extraction.fields.items()}
    confidences = {name: f.confidence for name, f in extraction.fields.items()}
    return NormalizedExtraction(
        values=values, confidences=confidences, raw=extraction.raw_response
    )
