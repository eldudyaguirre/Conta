from app.ai.assistant import ADMIN_TOOL_DEFINITIONS, TRIBUTARY_TOOL_DEFINITIONS


def _names(definitions):
    return {definition["name"] for definition in definitions}


def test_tax_chat_only_exposes_tax_tools():
    names = _names(TRIBUTARY_TOOL_DEFINITIONS)
    assert names == {
        "resumen_compras",
        "resumen_ventas",
        "listar_ventas",
        "resumen_notas_credito",
        "listar_notas_credito",
        "listar_compras",
    }


def test_admin_agent_does_not_expose_mutating_tools():
    names = _names(ADMIN_TOOL_DEFINITIONS)
    assert names == {
        "buscar_cliente",
        "consultar_clave_sri",
        "consultar_estado_cliente",
    }
    assert not names.intersection({
        "activar_cliente",
        "desactivar_cliente",
        "cambiar_clave_sri",
    })


def test_tax_and_admin_tool_catalogs_are_disjoint():
    assert _names(TRIBUTARY_TOOL_DEFINITIONS).isdisjoint(
        _names(ADMIN_TOOL_DEFINITIONS)
    )
