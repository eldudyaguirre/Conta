import pytest

from app.database import client_connection


def test_liberar_engine_cliente_disposes_pool_and_removes_cache(monkeypatch):
    ruc = "0103181939001"

    class FakeEngine:
        disposed = False

        def dispose(self):
            self.disposed = True

    engine = FakeEngine()
    sessionmaker = object()

    monkeypatch.setitem(client_connection._engines, ruc, engine)
    monkeypatch.setitem(client_connection._sessionmakers, ruc, sessionmaker)

    client_connection.liberar_engine_cliente(ruc)

    assert engine.disposed is True
    assert ruc not in client_connection._engines
    assert ruc not in client_connection._sessionmakers


def test_liberar_engine_cliente_is_safe_when_no_pool_exists():
    client_connection.liberar_engine_cliente("0103181939001")


def test_liberar_engine_cliente_rejects_invalid_ruc():
    with pytest.raises(ValueError):
        client_connection.liberar_engine_cliente("123")
