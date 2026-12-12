"""Reglas de negocio de MesaÁgil, independientes de HTTP y SQLite."""

from enum import Enum


class Estado(str, Enum):
    ABIERTA = "abierta"
    EN_PROGRESO = "en_progreso"
    CERRADA = "cerrada"


class Prioridad(str, Enum):
    BAJA = "baja"
    MEDIA = "media"
    ALTA = "alta"


class TransicionInvalida(ValueError):
    """El estado solicitado no es alcanzable desde el estado actual."""


class MotivoRequerido(ValueError):
    """Una reapertura requiere un motivo con contenido."""


TRANSICIONES = {
    Estado.ABIERTA: {Estado.EN_PROGRESO, Estado.CERRADA},
    Estado.EN_PROGRESO: {Estado.CERRADA},
    Estado.CERRADA: {Estado.ABIERTA},
}


def validar_cambio_estado(
    actual: Estado, destino: Estado, motivo: str | None = None
) -> str | None:
    """Devuelve el motivo normalizado si el cambio es una reapertura."""
    if destino == actual:
        return None
    if destino not in TRANSICIONES[actual]:
        raise TransicionInvalida(
            f"No se puede pasar de {actual.value} a {destino.value}."
        )
    if actual == Estado.CERRADA:
        motivo = (motivo or "").strip()
        if not motivo:
            raise MotivoRequerido("Registre un motivo para reabrir la solicitud.")
        return motivo
    return None
