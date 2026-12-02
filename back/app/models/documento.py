import uuid
from datetime import datetime, timezone

from sqlalchemy import DateTime, ForeignKey, Integer, String
from sqlalchemy.orm import Mapped, mapped_column

from app.db import Base


class Documento(Base):
    """`ubicacion_s3`: bucket S3 en produccion; en el MVP, ruta en el volumen local."""

    __tablename__ = "documentos"

    id: Mapped[str] = mapped_column(
        String(36), primary_key=True, default=lambda: str(uuid.uuid4())
    )
    tipo_documento_id: Mapped[str] = mapped_column(
        String(36), ForeignKey("tipos_documento.id"), index=True
    )

    nombre_original: Mapped[str] = mapped_column(String(255))
    ubicacion_s3: Mapped[str] = mapped_column(String(512))
    hash_integridad: Mapped[str] = mapped_column(String(64), index=True)
    fecha_recepcion: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=lambda: datetime.now(timezone.utc)
    )

    content_type: Mapped[str] = mapped_column(String(128))
    file_size: Mapped[int] = mapped_column(Integer)
