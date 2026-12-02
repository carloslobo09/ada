from __future__ import annotations

from typing import Any

from app.models.prompt_version import PromptVersion
from app.repositories.prompt_version_repo import PromptVersionRepository
from app.services.rules.registry import default_rules_config, validate_rules_config


class PromptVersionNotFoundError(Exception):
    pass


class CannotDeleteActiveVersionError(Exception):
    pass


class VersionNotEditableError(Exception):
    """Solo las versiones en borrador se pueden modificar."""


class InvalidRulesConfigError(Exception):
    """La configuracion de reglas no es consistente con el tipo o con los campos extraidos."""

    def __init__(self, problems: list[str]) -> None:
        super().__init__(" ".join(problems))
        self.problems = problems


class PromptVersionService:
    def __init__(self, repository: PromptVersionRepository) -> None:
        self._repository = repository

    def get(self, version_id: str) -> PromptVersion:
        version = self._repository.get(version_id)
        if version is None:
            raise PromptVersionNotFoundError(version_id)
        return version

    def get_active_or_raise(self, tipo_documento_id: str) -> PromptVersion:
        version = self._repository.get_active(tipo_documento_id)
        if version is None:
            raise PromptVersionNotFoundError(tipo_documento_id)
        return version

    def list(self, tipo_documento_id: str | None = None) -> list[PromptVersion]:
        return self._repository.list(tipo_documento_id=tipo_documento_id)

    def create(
        self,
        *,
        tipo_documento_id: str,
        tipo_slug: str,
        prompt_text: str,
        extraction_fields: list[dict[str, Any]],
        cross_validation_config: list[dict[str, Any]],
        rules_config: list[dict[str, Any]] | None = None,
        ref_usuario_creador: str | None = None,
    ) -> PromptVersion:
        if rules_config is None:
            rules_config = default_rules_config(tipo_slug)
        self._ensure_valid_rules(tipo_slug, rules_config, extraction_fields)
        return self._repository.create(
            tipo_documento_id=tipo_documento_id,
            prompt_text=prompt_text,
            extraction_fields=extraction_fields,
            cross_validation_config=cross_validation_config,
            rules_config=rules_config,
            publish=False,
            ref_usuario_creador=ref_usuario_creador,
        )

    def update(
        self,
        version_id: str,
        *,
        tipo_slug: str,
        prompt_text: str,
        extraction_fields: list[dict[str, Any]],
        cross_validation_config: list[dict[str, Any]],
        rules_config: list[dict[str, Any]],
    ) -> PromptVersion:
        """Modifica una version en borrador.

        Las versiones publicadas y archivadas son inmutables: las decisiones ya
        emitidas guardan la referencia a la version con la que se tomaron.
        """
        version = self.get(version_id)
        if version.estado != "borrador":
            raise VersionNotEditableError(version_id)
        self._ensure_valid_rules(tipo_slug, rules_config, extraction_fields)
        return self._repository.update(
            version,
            prompt_text=prompt_text,
            extraction_fields=extraction_fields,
            cross_validation_config=cross_validation_config,
            rules_config=rules_config,
        )

    def publish(
        self,
        version_id: str,
        *,
        tipo_slug: str,
        ref_usuario_publicador: str | None = None,
    ) -> PromptVersion:
        version = self.get(version_id)
        self._ensure_valid_rules(
            tipo_slug,
            version.rules_config or default_rules_config(tipo_slug),
            version.extraction_fields,
        )
        return self._repository.publish(
            version, ref_usuario_publicador=ref_usuario_publicador
        )

    @staticmethod
    def _ensure_valid_rules(
        tipo_slug: str,
        rules_config: list[dict[str, Any]],
        extraction_fields: list[dict[str, Any]],
    ) -> None:
        problems = validate_rules_config(
            tipo_slug, rules_config, [field["name"] for field in extraction_fields]
        )
        if problems:
            raise InvalidRulesConfigError(problems)

    def delete(self, version_id: str) -> None:
        version = self.get(version_id)
        if version.estado == "publicada":
            raise CannotDeleteActiveVersionError(version_id)
        self._repository.delete(version)


def seed_default_prompt_version_if_missing(
    repository: PromptVersionRepository,
    *,
    tipo_documento_id: str,
    prompt_text: str,
    extraction_fields: list[dict[str, Any]],
    cross_validation_config: list[dict[str, Any]],
    rules_config: list[dict[str, Any]],
) -> None:
    if repository.get_active(tipo_documento_id) is not None:
        return
    repository.create(
        tipo_documento_id=tipo_documento_id,
        prompt_text=prompt_text,
        extraction_fields=extraction_fields,
        cross_validation_config=cross_validation_config,
        rules_config=rules_config,
        publish=True,
    )
