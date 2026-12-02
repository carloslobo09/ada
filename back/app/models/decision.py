import uuid
from datetime import datetime, timezone
from typing import Any

from sqlalchemy import JSON, DateTime, Float, String
from sqlalchemy.orm import Mapped, mapped_column

from app.db import Base


class Decision(Base):
    """`refs_evidencias` guarda como JSON la salida del modelo, la extraccion
    normalizada y la evaluacion de reglas. En produccion irian en tablas propias.
    """

    __tablename__ = "decisiones"

    id: Mapped[str] = mapped_column(
        String(36), primary_key=True, default=lambda: str(uuid.uuid4())
    )

    veredicto: Mapped[str] = mapped_column(String(32))
    motivos: Mapped[str] = mapped_column(String(2048))
    confianza_global: Mapped[float | None] = mapped_column(Float, nullable=True)

    refs_evidencias: Mapped[dict[str, Any] | None] = mapped_column(JSON, nullable=True)

    expected_received: Mapped[dict[str, Any] | None] = mapped_column(JSON, nullable=True)
    cross_validation_results: Mapped[list[dict[str, Any]] | None] = mapped_column(
        JSON, nullable=True
    )

    fecha_creacion: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=lambda: datetime.now(timezone.utc)
    )
