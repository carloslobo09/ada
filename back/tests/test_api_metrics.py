import io
import json
from datetime import date, datetime, timezone
from zoneinfo import ZoneInfo

from fastapi.testclient import TestClient

from app.config import Settings
from app.services.metrics_service import day_bounds_utc, local_date
from tests.conftest import auth_headers


def _post_case(client: TestClient, tipo_id: str, *, expected: dict | None = None):
    data: dict = {"tipo_documento_id": tipo_id}
    if expected is not None:
        data["expected"] = json.dumps(expected)
    return client.post(
        "/cases",
        files={"file": ("dni.png", io.BytesIO(b"x"), "image/png")},
        data=data,
    )


# Payload completo (los tres criticos son obligatorios) con el numero incorrecto,
# para forzar un rechazo por validacion cruzada y no un rechazo pre-LLM.
EXPECTED_NUMERO_INCORRECTO = {
    "numero_dni": "99999999",
    "nombre_completo": "LOBO CARLOS IGNACIO",
    "fecha_nacimiento": "1997-08-15",
}


def test_dashboard_cliente_devuelve_403(client: TestClient, cliente_token: str) -> None:
    response = client.get("/metrics/dashboard", headers=auth_headers(cliente_token))
    assert response.status_code == 403


def test_dashboard_vacio_devuelve_ceros(client: TestClient) -> None:
    body = client.get("/metrics/dashboard").json()
    assert body["kpis"]["total_casos"] == 0
    assert body["kpis"]["porcentaje_acuerdo_ia_humano"] is None
    assert body["distribucion_decisiones"]["aprobados"] == 0
    assert body["top_motivos_rechazo"] == []
    assert len(body["casos_por_dia"]) == 7


def test_dashboard_cuenta_casos_y_distribucion(
    client: TestClient, seeded_tipo_id: str
) -> None:
    _post_case(client, seeded_tipo_id)
    _post_case(client, seeded_tipo_id, expected=EXPECTED_NUMERO_INCORRECTO)

    body = client.get("/metrics/dashboard").json()
    kpis = body["kpis"]
    assert kpis["total_casos"] == 2
    assert kpis["porcentaje_aprobados"] == 50.0
    assert kpis["porcentaje_rechazados"] == 50.0
    assert kpis["pendientes_recontrol"] == 2

    dist = body["distribucion_decisiones"]
    assert dist["aprobados"] == 1
    assert dist["rechazados"] == 1
    assert dist["rechazados_pre_llm"] == 0


def test_top_motivos_conserva_el_campo_del_cross(
    client: TestClient, seeded_tipo_id: str
) -> None:
    _post_case(client, seeded_tipo_id, expected=EXPECTED_NUMERO_INCORRECTO)

    body = client.get("/metrics/dashboard").json()
    motivos = [m["motivo"] for m in body["top_motivos_rechazo"]]
    assert "cross:numero_dni" in motivos


def test_acuerdo_ia_humano_y_falsos_positivos(
    client: TestClient, seeded_tipo_id: str
) -> None:
    aprobado = _post_case(client, seeded_tipo_id).json()
    rechazado = _post_case(
        client, seeded_tipo_id, expected=EXPECTED_NUMERO_INCORRECTO
    ).json()

    client.patch(
        f"/cases/{aprobado['id']}/review",
        json={"estado_recontrol": "incorrecto", "observacion_recontrol": "fallo"},
    )
    client.patch(
        f"/cases/{rechazado['id']}/review",
        json={"estado_recontrol": "correcto", "observacion_recontrol": None},
    )

    body = client.get("/metrics/dashboard").json()
    acuerdo = body["acuerdo_ia_humano"]
    assert acuerdo["revisados"] == 2
    assert acuerdo["correctos"] == 1
    assert acuerdo["incorrectos"] == 1
    # la IA habia aprobado y el humano marco incorrecto
    assert acuerdo["falsos_positivos"] == 1
    assert acuerdo["falsos_negativos"] == 0
    assert body["kpis"]["porcentaje_acuerdo_ia_humano"] == 50.0


def test_filtro_de_fechas_excluye_casos_fuera_del_rango(
    client: TestClient, seeded_tipo_id: str, settings: Settings
) -> None:
    _post_case(client, seeded_tipo_id)

    hoy = datetime.now(ZoneInfo(settings.app_timezone)).date().isoformat()
    en_rango = client.get(
        f"/metrics/dashboard?desde={hoy}&hasta={hoy}"
    ).json()
    assert en_rango["kpis"]["total_casos"] == 1
    assert len(en_rango["casos_por_dia"]) == 1

    fuera = client.get(
        "/metrics/dashboard?desde=2020-01-01&hasta=2020-01-07"
    ).json()
    assert fuera["kpis"]["total_casos"] == 0


BUENOS_AIRES = ZoneInfo("America/Argentina/Buenos_Aires")


def test_day_bounds_utc_corre_el_dia_a_la_zona_de_operacion() -> None:
    inicio, fin = day_bounds_utc(date(2026, 11, 29), date(2026, 11, 29), BUENOS_AIRES)
    assert inicio == datetime(2026, 11, 29, 3, 0, tzinfo=timezone.utc)
    assert fin.replace(microsecond=0) == datetime(2026, 11, 30, 2, 59, 59, tzinfo=timezone.utc)


def test_local_date_ubica_la_noche_en_el_dia_local() -> None:
    # 23:30 del 29/11 en Buenos Aires es 02:30 UTC del 30/11.
    guardado_en_utc = datetime(2026, 11, 30, 2, 30)
    assert local_date(guardado_en_utc, BUENOS_AIRES) == date(2026, 11, 29)
    assert local_date(datetime(2026, 11, 30, 3, 0), BUENOS_AIRES) == date(2026, 11, 30)
