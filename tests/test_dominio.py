import pytest
from dominio import (
    Estado,
    MotivoRequerido,
    TransicionInvalida,
    validar_cambio_estado,
)


def test_permite_transicion_de_abierta_a_en_progreso():
    # Preparar
    actual, destino = Estado.ABIERTA, Estado.EN_PROGRESO

    # Actuar
    resultado = validar_cambio_estado(actual, destino)

    # Verificar
    assert resultado is None


def test_permite_cierre_directo_desde_abierta():
    # Preparar
    actual, destino = Estado.ABIERTA, Estado.CERRADA

    # Actuar
    resultado = validar_cambio_estado(actual, destino)

    # Verificar
    assert resultado is None


def test_permite_cierre_desde_en_progreso():
    # Preparar
    actual, destino = Estado.EN_PROGRESO, Estado.CERRADA

    # Actuar
    resultado = validar_cambio_estado(actual, destino)

    # Verificar
    assert resultado is None


def test_repetir_mismo_estado_no_genera_error_ni_motivo():
    # Preparar
    actual, destino = Estado.CERRADA, Estado.CERRADA

    # Actuar
    resultado = validar_cambio_estado(actual, destino, "Motivo ignorado")

    # Verificar
    assert resultado is None


@pytest.mark.parametrize("motivo_invalido", [None, "", "   ", "\t\n"])
def test_rechaza_reapertura_sin_motivo_valido(motivo_invalido):
    # Preparar
    actual, destino = Estado.CERRADA, Estado.ABIERTA

    # Actuar y Verificar
    with pytest.raises(MotivoRequerido):
        validar_cambio_estado(actual, destino, motivo_invalido)


def test_acepta_y_normaliza_motivo_de_reapertura():
    # Preparar
    actual, destino = Estado.CERRADA, Estado.ABIERTA
    motivo_crudo = "   El cliente reporta recurrencia del fallo.   "

    # Actuar
    motivo_limpio = validar_cambio_estado(actual, destino, motivo_crudo)

    # Verificar
    assert motivo_limpio == "El cliente reporta recurrencia del fallo."


def test_rechaza_pasar_de_cerrada_a_en_progreso():
    # Preparar
    actual, destino = Estado.CERRADA, Estado.EN_PROGRESO

    # Actuar y Verificar
    with pytest.raises(TransicionInvalida):
        validar_cambio_estado(actual, destino, "Revisión técnica")