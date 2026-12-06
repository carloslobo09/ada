import io
import json
from datetime import datetime, timedelta
from zoneinfo import ZoneInfo

from fastapi.testclient import TestClient

from app.config import Settings
from tests.conftest import auth_headers


def _post_case(
    client: TestClient,
    tipo_id: str,
    *,
    expected: dict | None = None,
):
    data: dict = {"tipo_documento_id": tipo_id}
    if expected is not None:
        data["expected"] = json.dumps(expected)
    return client.post(
        "/cases",
        files={"file": ("dni.png", io.BytesIO(b"x"), "image/png")},
        data=data,
    )


def test_health(client: TestClient) -> None:
    response = client.get("/health")
    assert response.status_code == 200
    assert response.json() == {"status": "ok"}


def test_create_case_solo_extraccion(client: TestClient, seeded_tipo_id: str) -> None:
    response = _post_case(client, seeded_tipo_id)
    assert response.status_code == 201

    body = response.json()
    assert body["estado"] == "procesado"
    assert body["decision"]["veredicto"] == "approved"
    assert body["documento"] is not None
    assert body["documento"]["content_type"] == "image/png"
    assert body["documento"]["hash_integridad"]
    assert body["documento"]["tipo_documento_id"] == seeded_tipo_id

    campos = body["decision"]["refs_evidencias"]["resultado_extraccion"]["campos_normalizados"]
    assert campos["numero_dni"] == "40123456"
    assert campos["nombre_completo"] == "LOBO CARLOS IGNACIO"

    reglas = body["decision"]["refs_evidencias"]["evaluacion_reglas"]
    assert all(r["passed"] for r in reglas)


def test_decision_referencia_la_version_activa(
    client: TestClient, seeded_tipo_id: str
) -> None:
    active = next(
        v for v in client.get("/prompt-versions").json() if v["estado"] == "publicada"
    )
    created = _post_case(client, seeded_tipo_id).json()
    salida = created["decision"]["refs_evidencias"]["salida_modelo"]
    assert salida["ref_version_prompt"] == active["id"]


def test_create_case_con_expected_aprueba(client: TestClient, seeded_tipo_id: str) -> None:
    expected = {
        "numero_dni": "40123456",
        "nombre_completo": "Lobo Carlos Ignacio",
        "fecha_nacimiento": "1997-08-15",
    }
    response = _post_case(client, seeded_tipo_id, expected=expected)
    assert response.status_code == 201
    body = response.json()
    assert body["decision"]["veredicto"] == "approved"
    assert body["decision"]["expected_received"] == expected
    cruzados = body["decision"]["cross_validation_results"]
    assert len(cruzados) == 3
    assert all(r["passed"] for r in cruzados)


def test_create_case_expected_no_coincide_rechaza(
    client: TestClient, seeded_tipo_id: str
) -> None:
    expected = {
        "numero_dni": "99999999",
        "nombre_completo": "Lobo Carlos Ignacio",
        "fecha_nacimiento": "1997-08-15",
    }
    response = _post_case(client, seeded_tipo_id, expected=expected)
    assert response.status_code == 201
    body = response.json()
    assert body["decision"]["veredicto"] == "rejected"
    assert "numero_dni" in body["decision"]["motivos"]


def test_create_case_criticos_incompletos_rechaza_pre_llm(
    client: TestClient, seeded_tipo_id: str
) -> None:
    # Los tres campos criticos del cruce son obligatorios: enviar solo uno
    # rechaza el caso antes de invocar al modelo.
    response = _post_case(client, seeded_tipo_id, expected={"numero_dni": "40123456"})
    assert response.status_code == 201
    body = response.json()
    assert body["estado"] == "rechazado_pre_llm"
    assert "nombre_completo" in body["decision"]["motivos"]
    assert "fecha_nacimiento" in body["decision"]["motivos"]


def test_create_case_falta_required_rechaza_pre_llm(
    client: TestClient, seeded_tipo_id: str
) -> None:
    response = _post_case(client, seeded_tipo_id, expected={"nombre_completo": "Carlos"})
    assert response.status_code == 201
    body = response.json()
    assert body["estado"] == "rechazado_pre_llm"
    assert body["decision"]["veredicto"] == "rejected"
    assert "numero_dni" in body["decision"]["motivos"]
    assert body["decision"]["refs_evidencias"] is None
    assert body["decision"]["expected_received"] == {"nombre_completo": "Carlos"}


def test_create_case_campo_desconocido_rechaza_pre_llm(
    client: TestClient, seeded_tipo_id: str
) -> None:
    expected = {"numero_dni": "40123456", "campo_inventado": "x"}
    response = _post_case(client, seeded_tipo_id, expected=expected)
    assert response.status_code == 201
    body = response.json()
    assert body["estado"] == "rechazado_pre_llm"
    assert body["decision"]["veredicto"] == "rejected"
    assert "campo_inventado" in body["decision"]["motivos"]


def test_create_case_tipo_inexistente_devuelve_503(client: TestClient) -> None:
    response = _post_case(client, "00000000-0000-0000-0000-000000000000")
    assert response.status_code == 503


def test_create_case_mime_invalido_devuelve_415(
    client: TestClient, seeded_tipo_id: str
) -> None:
    response = client.post(
        "/cases",
        files={"file": ("x.txt", io.BytesIO(b"contenido"), "text/plain")},
        data={"tipo_documento_id": seeded_tipo_id},
    )
    assert response.status_code == 415


def test_create_case_expected_json_invalido_400(
    client: TestClient, seeded_tipo_id: str
) -> None:
    response = client.post(
        "/cases",
        files={"file": ("dni.png", io.BytesIO(b"x"), "image/png")},
        data={"tipo_documento_id": seeded_tipo_id, "expected": "{no es json"},
    )
    assert response.status_code == 400


def test_get_case_not_found(client: TestClient) -> None:
    response = client.get("/cases/00000000-0000-0000-0000-000000000000")
    assert response.status_code == 404


def test_list_cases_empty(client: TestClient) -> None:
    response = client.get("/cases")
    assert response.status_code == 200
    assert response.json() == {"items": [], "total": 0, "limit": 50, "offset": 0}


def test_round_trip(client: TestClient, seeded_tipo_id: str) -> None:
    created = _post_case(client, seeded_tipo_id).json()
    fetched = client.get(f"/cases/{created['id']}").json()
    assert fetched["id"] == created["id"]
    assert fetched["decision"]["veredicto"] == "approved"
    assert fetched["documento"]["hash_integridad"] == created["documento"]["hash_integridad"]


def test_get_case_document_devuelve_el_archivo(client: TestClient, seeded_tipo_id: str) -> None:
    created = _post_case(client, seeded_tipo_id).json()
    response = client.get(f"/cases/{created['id']}/document")
    assert response.status_code == 200
    assert response.content == b"x"
    assert response.headers["content-type"] == "image/png"
    assert response.headers["content-disposition"].startswith("inline")


def test_get_case_document_caso_inexistente_404(client: TestClient) -> None:
    response = client.get("/cases/00000000-0000-0000-0000-000000000000/document")
    assert response.status_code == 404


def test_get_case_document_archivo_ausente_404(
    client: TestClient, seeded_tipo_id: str, settings: Settings
) -> None:
    created = _post_case(client, seeded_tipo_id).json()
    for stored in settings.upload_dir.iterdir():
        stored.unlink()
    response = client.get(f"/cases/{created['id']}/document")
    assert response.status_code == 404


def test_get_case_document_cliente_no_ve_casos_ajenos(
    client: TestClient, seeded_tipo_id: str, cliente_token: str
) -> None:
    created = _post_case(client, seeded_tipo_id).json()
    response = client.get(
        f"/cases/{created['id']}/document", headers=auth_headers(cliente_token)
    )
    assert response.status_code == 404


def test_get_case_document_cliente_ve_su_caso(
    client: TestClient, seeded_tipo_id: str, cliente_token: str
) -> None:
    created = client.post(
        "/cases",
        files={"file": ("dni.png", io.BytesIO(b"x"), "image/png")},
        data={"tipo_documento_id": seeded_tipo_id},
        headers=auth_headers(cliente_token),
    ).json()
    response = client.get(
        f"/cases/{created['id']}/document", headers=auth_headers(cliente_token)
    )
    assert response.status_code == 200
    assert response.content == b"x"


def test_get_case_document_requiere_autenticacion(
    client: TestClient, seeded_tipo_id: str, anon_client: TestClient
) -> None:
    response = anon_client.get("/cases/00000000-0000-0000-0000-000000000000/document")
    assert response.status_code == 401


def test_list_cases_pagina_y_devuelve_total(client: TestClient, seeded_tipo_id: str) -> None:
    ids = [_post_case(client, seeded_tipo_id).json()["id"] for _ in range(5)]

    primera = client.get("/cases", params={"limit": 2, "offset": 0}).json()
    segunda = client.get("/cases", params={"limit": 2, "offset": 2}).json()
    tercera = client.get("/cases", params={"limit": 2, "offset": 4}).json()

    assert primera["total"] == segunda["total"] == tercera["total"] == 5
    assert [len(p["items"]) for p in (primera, segunda, tercera)] == [2, 2, 1]
    vistos = [item["id"] for p in (primera, segunda, tercera) for item in p["items"]]
    assert sorted(vistos) == sorted(ids)


def test_list_cases_total_respeta_filtro_de_recontrol(
    client: TestClient, seeded_tipo_id: str
) -> None:
    ids = [_post_case(client, seeded_tipo_id).json()["id"] for _ in range(3)]
    client.patch(f"/cases/{ids[0]}/review", json={"estado_recontrol": "incorrecto"})

    pendientes = client.get("/cases", params={"recontrol": "pendiente"}).json()
    incorrectos = client.get("/cases", params={"recontrol": "incorrecto"}).json()

    assert pendientes["total"] == 2
    assert incorrectos["total"] == 1


def test_list_cases_total_del_cliente_cuenta_solo_sus_casos(
    client: TestClient, seeded_tipo_id: str, cliente_token: str
) -> None:
    _post_case(client, seeded_tipo_id)
    client.post(
        "/cases",
        files={"file": ("dni.png", io.BytesIO(b"x"), "image/png")},
        data={"tipo_documento_id": seeded_tipo_id},
        headers=auth_headers(cliente_token),
    )
    body = client.get("/cases", headers=auth_headers(cliente_token)).json()
    assert body["total"] == 1
    assert len(body["items"]) == 1


def test_list_cases_filtra_por_rango_de_fechas(
    client: TestClient, seeded_tipo_id: str, settings: Settings
) -> None:
    _post_case(client, seeded_tipo_id)
    hoy = datetime.now(ZoneInfo(settings.app_timezone)).date()
    ayer = (hoy - timedelta(days=1)).isoformat()

    en_rango = client.get(
        "/cases", params={"desde": hoy.isoformat(), "hasta": hoy.isoformat()}
    ).json()
    fuera = client.get("/cases", params={"desde": "2020-01-01", "hasta": ayer}).json()

    assert en_rango["total"] == 1
    assert len(en_rango["items"]) == 1
    assert fuera["total"] == 0
    assert fuera["items"] == []


def test_list_cases_busca_por_inicio_del_id(client: TestClient, seeded_tipo_id: str) -> None:
    ids = [_post_case(client, seeded_tipo_id).json()["id"] for _ in range(3)]
    buscado = ids[1]

    por_prefijo = client.get("/cases", params={"q": buscado[:8]}).json()
    en_mayusculas = client.get("/cases", params={"q": buscado.upper()}).json()
    sin_resultados = client.get("/cases", params={"q": "00000000-0000"}).json()

    assert buscado in [item["id"] for item in por_prefijo["items"]]
    assert all(item["id"].startswith(buscado[:8]) for item in por_prefijo["items"])
    assert [item["id"] for item in en_mayusculas["items"]] == [buscado]
    assert en_mayusculas["total"] == 1
    assert sin_resultados["total"] == 0


def test_list_cases_busqueda_rechaza_texto_que_no_es_de_un_id(client: TestClient) -> None:
    response = client.get("/cases", params={"q": "caso de juan"})
    assert response.status_code == 422


def test_list_cases_busqueda_del_cliente_no_ve_casos_ajenos(
    client: TestClient, seeded_tipo_id: str, cliente_token: str
) -> None:
    ajeno = _post_case(client, seeded_tipo_id).json()["id"]
    body = client.get("/cases", params={"q": ajeno}, headers=auth_headers(cliente_token)).json()
    assert body["total"] == 0


def test_list_cases_y_dashboard_cuentan_lo_mismo_en_el_rango(
    client: TestClient, seeded_tipo_id: str, settings: Settings
) -> None:
    ids = [_post_case(client, seeded_tipo_id).json()["id"] for _ in range(3)]
    client.patch(f"/cases/{ids[0]}/review", json={"estado_recontrol": "incorrecto"})
    hoy = datetime.now(ZoneInfo(settings.app_timezone)).date().isoformat()
    rango = {"desde": hoy, "hasta": hoy}

    bandeja = client.get("/cases", params={**rango, "recontrol": "incorrecto"}).json()
    dashboard = client.get("/metrics/dashboard", params=rango).json()

    assert bandeja["total"] == dashboard["acuerdo_ia_humano"]["incorrectos"] == 1
