from typing import Any, Literal

from pydantic import BaseModel, Field

FieldStatus = Literal["approved", "rejected"]


class FieldExtractionSchema(BaseModel):
    value: str
    confidence: float = Field(ge=0.0, le=1.0)
    status: FieldStatus


def build_response_schema(extraction_fields: list[dict[str, Any]]) -> dict[str, Any]:
    """Arma el JSON Schema de la respuesta del modelo a partir de los campos de la version."""
    field_names = [item["name"] for item in extraction_fields]
    return {
        "type": "object",
        "properties": {
            name: {
                "type": "object",
                "properties": {
                    "value": {"type": "string"},
                    "confidence": {"type": "number"},
                    "status": {
                        "type": "string",
                        "enum": ["approved", "rejected"],
                    },
                },
                "required": ["value", "confidence", "status"],
            }
            for name in field_names
        },
        "required": field_names,
    }
