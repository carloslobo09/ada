from dataclasses import dataclass
from enum import Enum


class DecisionStatus(str, Enum):
    APPROVED = "approved"
    REJECTED = "rejected"


@dataclass(frozen=True)
class Decision:
    status: DecisionStatus
    reason: str
