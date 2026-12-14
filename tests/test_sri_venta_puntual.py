import json

import pytest

from app.services.sri_cliente_sync_service import SriClienteSyncService


@pytest.mark.parametrize(
    "numero",
    [
        "001-001-000000001",
        " 001-201-000022127 ",
    ],
)
def test_validar_numero_factura_emitida_acepta_formato_001_001_000000001(numero):
    assert SriClienteSyncService._validar_numero_factura_emitida(numero) == numero.strip()


@pytest.mark.parametrize(
    "numero",
    [
        "",
        "001-201-22127",
        "001201000022127",
        "001-201-000022127-extra",
        "ABC-201-000022127",
    ],
)
def test_validar_numero_factura_emitida_rechaza_formato_invalido(numero):
    with pytest.raises(ValueError, match="formato"):
        SriClienteSyncService._validar_numero_factura_emitida(numero)


def test_iniciar_recuperacion_venta_encola_solo_un_comprobante(monkeypatch):
    class FakeDB:
        def __init__(self):
            self.statements = []

        def execute(self, statement, params):
            self.statements.append((str(statement), params))
            return self

    class FakeContext:
        def __init__(self, db):
            self.db = db

        def __enter__(self):
            return self.db

        def __exit__(self, *args):
            return False

    class FakeEngine:
        def __init__(self):
            self.db = FakeDB()

        def begin(self):
            return FakeContext(self.db)

    fake_engine = FakeEngine()
    monkeypatch.setattr(
        SriClienteSyncService,
        "_credenciales",
        lambda ruc: {"ruc": ruc, "nombre": "Cliente prueba", "clave": "clave"},
    )
    monkeypatch.setattr(SriClienteSyncService, "_ensure_jobs_table", lambda: None)
    monkeypatch.setattr(
        SriClienteSyncService,
        "bloquear_solicitudes_ruc",
        lambda db, ruc: None,
    )
    monkeypatch.setattr(
        SriClienteSyncService,
        "obtener_solicitud_activa_ruc",
        lambda db, ruc: None,
    )
    monkeypatch.setattr(
        "app.services.sri_cliente_sync_service.engine",
        fake_engine,
    )

    resultado = SriClienteSyncService.iniciar_recuperacion_venta(
        ruc="0195166099001",
        fecha_factura="2026-11-06",
        numero_factura="001-201-000022127",
    )

    assert resultado["estado"] == "pendiente"
    assert resultado["operacion"] == "ventas_recuperar_factura"
    assert resultado["fecha_factura"] == "2026-11-06"
    assert resultado["numero_factura"] == "001-201-000022127"
    assert len(fake_engine.db.statements) == 1

    sql, params = fake_engine.db.statements[0]
    assert "ventas_recuperar_factura" in sql
    assert params["ruc"] == "0195166099001"
    assert params["anio"] == 2026
    assert params["mes"] == 11
    detalle = json.loads(params["detalle"])
    assert detalle == {
        "fecha_factura": "2026-11-06",
        "numero_factura": "001-201-000022127",
        "recuperacion_puntual": True,
    }


def test_iniciar_recuperacion_venta_no_crea_job_si_hay_otro_trabajo_activo(monkeypatch):
    class FakeDB:
        def execute(self, statement, params):
            return self

    class FakeContext:
        def __enter__(self):
            return FakeDB()

        def __exit__(self, *args):
            return False

    class FakeEngine:
        def begin(self):
            return FakeContext()

    monkeypatch.setattr(
        SriClienteSyncService,
        "_credenciales",
        lambda ruc: {"ruc": ruc, "nombre": "Cliente prueba", "clave": "clave"},
    )
    monkeypatch.setattr(SriClienteSyncService, "_ensure_jobs_table", lambda: None)
    monkeypatch.setattr(
        SriClienteSyncService,
        "bloquear_solicitudes_ruc",
        lambda db, ruc: None,
    )
    monkeypatch.setattr(
        SriClienteSyncService,
        "obtener_solicitud_activa_ruc",
        lambda db, ruc: {
            "job_id": "job-activo",
            "estado": "ejecutando",
            "anio": 2026,
            "mes": 11,
            "tipo_comprobante": "01",
            "operacion": "ventas",
            "creado": None,
        },
    )
    monkeypatch.setattr(
        "app.services.sri_cliente_sync_service.engine",
        FakeEngine(),
    )

    resultado = SriClienteSyncService.iniciar_recuperacion_venta(
        ruc="0195166099001",
        fecha_factura="2026-11-06",
        numero_factura="001-201-000022127",
    )

    assert resultado["duplicado"] is True
    assert resultado["job_id"] == "job-activo"
