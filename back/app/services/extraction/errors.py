class ExtractorError(Exception):
    pass


class ExtractorUnavailableError(ExtractorError):
    """El proveedor LLM esta caido o sobrecargado (5xx upstream)."""


class ExtractorRateLimitedError(ExtractorError):
    """El proveedor LLM rechazo la solicitud por cuota o rate limit (429)."""


class ExtractorAuthError(ExtractorError):
    """Credenciales invalidas, key revocada, falta de permisos (401/403)."""


class ExtractorInvalidResponseError(ExtractorError):
    """La respuesta del modelo no se pudo parsear como el contrato esperado."""
