from dataclasses import dataclass, field
from enum import Enum


class NormalizationType(str, Enum):
    TRIM = "trim"
    COLLAPSE_SPACES = "collapse_spaces"
    UPPERCASE = "uppercase"
    LOWERCASE = "lowercase"
    REMOVE_ACCENTS = "remove_accents"
    DIGITS_ONLY = "digits_only"


class ComparisonType(str, Enum):
    EQUALS = "equals"
    FUZZY_60 = "fuzzy_60"
    FUZZY_70 = "fuzzy_70"
    CONTAINS = "contains"


@dataclass(frozen=True)
class CrossField:
    """Como se compara un campo extraido contra el valor que envia el cliente.

    Los normalizadores se aplican en orden a los dos valores. Si `critical` es
    False, un fallo queda como observacion y no cambia la decision. Si
    `required_expected` es True y el cliente no envia el campo, el caso se rechaza
    antes de invocar al modelo.
    """

    field: str
    comparison: ComparisonType
    critical: bool
    required_expected: bool = False
    normalization: list[NormalizationType] = field(default_factory=list)


@dataclass(frozen=True)
class CrossValidationResult:
    field: str
    expected: str
    extracted: str
    comparison: ComparisonType
    critical: bool
    passed: bool
    reason: str
    normalization: list[NormalizationType] = field(default_factory=list)
