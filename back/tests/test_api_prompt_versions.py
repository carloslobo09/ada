from fastapi.testclient import TestClient

EXTRACTION_FIELDS = [
    {"name": "numero_dni", "label": "Numero de DNI"},
    {"name": "nombre_completo", "label": "Nombre completo"},
]

NEW_CONFIG = [
    {
        "field": "numero_dni",
        "normalization": ["digits_only"],
        "comparison": "equals",
        "critical": True,
        "required_expected": True,
    },
    {
        "field": "nombre_completo",
        "normalization": ["trim", "uppercase", "remove_accents", "collapse_spaces"],
        "comparison": "fuzzy_70",
        "critical": True,
        "required_expected": False,
    },
]


# La version de prueba extrae dos campos, asi que solo aplica la regla que usa uno de ellos.
RULES_CONFIG = [{"name": "numero_dni_format", "enabled": True, "critical": True}]


def _payload(tipo_id: str, prompt_text: str = "Prompt v2") -> dict:
    return {
        "tipo_documento_id": tipo_id,
        "prompt_text": prompt_text,
        "extraction_fields": EXTRACTION_FIELDS,
        "cross_validation_config": NEW_CONFIG,
        "rules_config": RULES_CONFIG,
    }


def test_seed_inserta_version_publicada(client: TestClient, seeded_tipo_id: str) -> None:
    response = client.get("/prompt-versions")
    assert response.status_code == 200
    versions = response.json()
    assert len(versions) == 1
    assert versions[0]["estado"] == "publicada"
    assert versions[0]["numero"] == 1
    assert versions[0]["tipo_documento_id"] == seeded_tipo_id


def test_seed_trae_extraction_fields(client: TestClient) -> None:
    versions = client.get("/prompt-versions").json()
    detail = client.get(f"/prompt-versions/{versions[0]['id']}").json()
    nombres = {f["name"] for f in detail["extraction_fields"]}
    assert "numero_dni" in nombres
    assert "nombre_completo" in nombres


def test_create_version_arranca_en_borrador(
    client: TestClient, seeded_tipo_id: str
) -> None:
    response = client.post("/prompt-versions", json=_payload(seeded_tipo_id))
    assert response.status_code == 201
    created = response.json()
    assert created["estado"] == "borrador"
    assert created["numero"] == 2
    assert len(created["extraction_fields"]) == 2


def test_create_sin_extraction_fields_devuelve_422(
    client: TestClient, seeded_tipo_id: str
) -> None:
    payload = _payload(seeded_tipo_id)
    payload["extraction_fields"] = []
    response = client.post("/prompt-versions", json=payload)
    assert response.status_code == 422


def test_publish_archiva_la_publicada_anterior(
    client: TestClient, seeded_tipo_id: str
) -> None:
    created = client.post("/prompt-versions", json=_payload(seeded_tipo_id)).json()

    published = client.patch(f"/prompt-versions/{created['id']}/publish").json()
    assert published["estado"] == "publicada"

    versions = client.get("/prompt-versions").json()
    publicadas = [v for v in versions if v["estado"] == "publicada"]
    assert len(publicadas) == 1
    assert publicadas[0]["id"] == created["id"]

    archivadas = [v for v in versions if v["estado"] == "archivada"]
    assert len(archivadas) == 1


def test_delete_version_publicada_devuelve_409(client: TestClient) -> None:
    versions = client.get("/prompt-versions").json()
    publicada_id = next(v["id"] for v in versions if v["estado"] == "publicada")

    response = client.delete(f"/prompt-versions/{publicada_id}")
    assert response.status_code == 409


def test_delete_version_borrador_funciona(
    client: TestClient, seeded_tipo_id: str
) -> None:
    created = client.post("/prompt-versions", json=_payload(seeded_tipo_id)).json()
    response = client.delete(f"/prompt-versions/{created['id']}")
    assert response.status_code == 204
    listed = client.get("/prompt-versions").json()
    assert created["id"] not in [v["id"] for v in listed]


def test_get_version_inexistente_devuelve_404(client: TestClient) -> None:
    response = client.get("/prompt-versions/00000000-0000-0000-0000-000000000000")
    assert response.status_code == 404


def test_filtrar_versiones_por_tipo(client: TestClient, seeded_tipo_id: str) -> None:
    response = client.get(f"/prompt-versions?tipo_documento_id={seeded_tipo_id}")
    assert response.status_code == 200
    versions = response.json()
    assert all(v["tipo_documento_id"] == seeded_tipo_id for v in versions)


def test_seed_trae_las_reglas_del_tipo(client: TestClient) -> None:
    listed = client.get("/prompt-versions").json()
    detail = client.get(f"/prompt-versions/{listed[0]['id']}").json()
    reglas = {r["name"]: r for r in detail["rules_config"]}
    assert set(reglas) == {
        "numero_dni_format",
        "tipo_documento_es_dni",
        "fecha_vencimiento_no_vencido",
        "confianza_minima",
        "dorso_presente",
    }
    assert reglas["fecha_vencimiento_no_vencido"]["critical"] is True
    assert reglas["dorso_presente"]["critical"] is False


def test_catalogo_de_reglas_del_tipo(client: TestClient, seeded_tipo_id: str) -> None:
    response = client.get(f"/document-types/{seeded_tipo_id}/rules")
    assert response.status_code == 200
    catalogo = {r["name"]: r for r in response.json()}
    assert catalogo["fecha_vencimiento_no_vencido"]["requires"] == ["fecha_vencimiento"]
    assert catalogo["dorso_presente"]["default_critical"] is False
    assert catalogo["numero_dni_format"]["description"]


def test_create_version_guarda_sus_propias_reglas(
    client: TestClient, seeded_tipo_id: str
) -> None:
    response = client.post("/prompt-versions", json=_payload(seeded_tipo_id))
    assert response.status_code == 201
    assert response.json()["rules_config"] == RULES_CONFIG


def test_create_version_rechaza_regla_sin_su_campo(
    client: TestClient, seeded_tipo_id: str
) -> None:
    payload = _payload(seeded_tipo_id)
    payload["rules_config"] = [
        {"name": "fecha_vencimiento_no_vencido", "enabled": True, "critical": True}
    ]
    response = client.post("/prompt-versions", json=payload)
    assert response.status_code == 422
    assert "fecha_vencimiento" in response.json()["detail"]


def test_create_version_acepta_regla_deshabilitada_sin_su_campo(
    client: TestClient, seeded_tipo_id: str
) -> None:
    payload = _payload(seeded_tipo_id)
    payload["rules_config"] = RULES_CONFIG + [
        {"name": "fecha_vencimiento_no_vencido", "enabled": False, "critical": True}
    ]
    response = client.post("/prompt-versions", json=payload)
    assert response.status_code == 201


def test_create_version_rechaza_regla_inexistente(
    client: TestClient, seeded_tipo_id: str
) -> None:
    payload = _payload(seeded_tipo_id)
    payload["rules_config"] = [{"name": "regla_inventada", "enabled": True, "critical": True}]
    response = client.post("/prompt-versions", json=payload)
    assert response.status_code == 422
    assert "regla_inventada" in response.json()["detail"]


def test_create_version_sin_rules_config_usa_las_del_tipo(
    client: TestClient, seeded_tipo_id: str
) -> None:
    # Con dos campos, las reglas por defecto del DNI no pueden evaluarse.
    payload = _payload(seeded_tipo_id)
    del payload["rules_config"]
    response = client.post("/prompt-versions", json=payload)
    assert response.status_code == 422
    assert "tipo_documento" in response.json()["detail"]


def _update_payload(prompt_text: str = "Prompt editado") -> dict:
    return {
        "prompt_text": prompt_text,
        "extraction_fields": EXTRACTION_FIELDS,
        "cross_validation_config": NEW_CONFIG,
        "rules_config": RULES_CONFIG,
    }


def test_update_borrador_modifica_sin_cambiar_de_numero(
    client: TestClient, seeded_tipo_id: str
) -> None:
    created = client.post("/prompt-versions", json=_payload(seeded_tipo_id)).json()
    payload = _update_payload()
    payload["extraction_fields"] = EXTRACTION_FIELDS + [
        {"name": "sexo", "label": "Sexo"}
    ]

    response = client.put(f"/prompt-versions/{created['id']}", json=payload)

    assert response.status_code == 200
    body = response.json()
    assert body["id"] == created["id"]
    assert body["numero"] == created["numero"]
    assert body["estado"] == "borrador"
    assert body["prompt_text"] == "Prompt editado"
    assert [f["name"] for f in body["extraction_fields"]][-1] == "sexo"
    assert len(client.get("/prompt-versions").json()) == 2


def test_update_version_publicada_devuelve_409(client: TestClient) -> None:
    publicada = client.get("/prompt-versions").json()[0]
    response = client.put(f"/prompt-versions/{publicada['id']}", json=_update_payload())
    assert response.status_code == 409
    sin_cambios = client.get(f"/prompt-versions/{publicada['id']}").json()
    assert sin_cambios["prompt_text"] != "Prompt editado"


def test_update_version_archivada_devuelve_409(
    client: TestClient, seeded_tipo_id: str
) -> None:
    anterior = client.get("/prompt-versions").json()[0]
    nueva = client.post("/prompt-versions", json=_payload(seeded_tipo_id)).json()
    client.patch(f"/prompt-versions/{nueva['id']}/publish")

    response = client.put(f"/prompt-versions/{anterior['id']}", json=_update_payload())
    assert response.status_code == 409


def test_update_borrador_valida_reglas_y_campos(
    client: TestClient, seeded_tipo_id: str
) -> None:
    created = client.post("/prompt-versions", json=_payload(seeded_tipo_id)).json()
    payload = _update_payload()
    payload["rules_config"] = [
        {"name": "fecha_vencimiento_no_vencido", "enabled": True, "critical": True}
    ]
    response = client.put(f"/prompt-versions/{created['id']}", json=payload)
    assert response.status_code == 422
    assert "fecha_vencimiento" in response.json()["detail"]


def test_update_version_inexistente_404(client: TestClient) -> None:
    response = client.put(
        "/prompt-versions/00000000-0000-0000-0000-000000000000", json=_update_payload()
    )
    assert response.status_code == 404


def test_update_requiere_rol_entrenador(
    client: TestClient, seeded_tipo_id: str, cliente_token: str
) -> None:
    created = client.post("/prompt-versions", json=_payload(seeded_tipo_id)).json()
    response = client.put(
        f"/prompt-versions/{created['id']}",
        json=_update_payload(),
        headers={"Authorization": f"Bearer {cliente_token}"},
    )
    assert response.status_code == 403
