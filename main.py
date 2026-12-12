"""API REST de MesaÁgil para la primera fase del reto."""

import os
import sqlite3
from contextlib import asynccontextmanager, closing, contextmanager
from pathlib import Path
from typing import Annotated

from fastapi import FastAPI, HTTPException, Path as PathParam, Query, status
from pydantic import BaseModel, ConfigDict, StringConstraints

from dominio import (
    Estado,
    MotivoRequerido,
    Prioridad,
    TransicionInvalida,
    validar_cambio_estado,
)

RUTA_DB = Path(os.environ.get("MESAAGIL_DB", "mesaagil.sqlite3"))
IdSolicitud = Annotated[int, PathParam(gt=0)]
Titulo = Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=120)]
Descripcion = Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=2000)]
Motivo = Annotated[str, StringConstraints(strip_whitespace=True, max_length=500)]


class Entrada(BaseModel):
    model_config = ConfigDict(extra="forbid")


class SolicitudNueva(Entrada):
    titulo: Titulo
    descripcion: Descripcion
    prioridad: Prioridad = Prioridad.MEDIA


class CambioPrioridad(Entrada):
    prioridad: Prioridad


class CambioEstado(Entrada):
    estado: Estado
    motivo: Motivo | None = None


class Solicitud(BaseModel):
    id: int
    titulo: str
    descripcion: str
    prioridad: Prioridad
    estado: Estado
    ultimo_motivo_reapertura: str | None


@contextmanager
def conexion():
    with closing(sqlite3.connect(RUTA_DB, timeout=5)) as db, db:
        db.row_factory = sqlite3.Row
        yield db


@asynccontextmanager
async def ciclo_de_vida(app: FastAPI):
    with conexion() as db:
        db.execute("""
            CREATE TABLE IF NOT EXISTS solicitudes (
                id INTEGER PRIMARY KEY,
                titulo TEXT NOT NULL,
                descripcion TEXT NOT NULL,
                prioridad TEXT NOT NULL CHECK (prioridad IN ('baja', 'media', 'alta')),
                estado TEXT NOT NULL CHECK (estado IN ('abierta', 'en_progreso', 'cerrada')),
                ultimo_motivo_reapertura TEXT
            )
        """)
    yield


app = FastAPI(
    title="MesaÁgil API",
    description="Registro, priorización y seguimiento de solicitudes de soporte.",
    version="0.1.0",
    lifespan=ciclo_de_vida,
)


def buscar(db: sqlite3.Connection, solicitud_id: int) -> dict:
    fila = db.execute(
        "SELECT * FROM solicitudes WHERE id = ?", (solicitud_id,)
    ).fetchone()
    if fila is None:
        raise HTTPException(status_code=404, detail="Solicitud no encontrada.")
    return dict(fila)


@app.post("/solicitudes", response_model=Solicitud, status_code=status.HTTP_201_CREATED)
def crear_solicitud(datos: SolicitudNueva):
    with conexion() as db:
        cursor = db.execute(
            """INSERT INTO solicitudes (titulo, descripcion, prioridad, estado)
               VALUES (?, ?, ?, ?)""",
            (datos.titulo, datos.descripcion, datos.prioridad.value, Estado.ABIERTA.value),
        )
        return buscar(db, cursor.lastrowid)


@app.get("/solicitudes", response_model=list[Solicitud])
def listar_solicitudes(
    estado: Estado | None = None,
    prioridad: Prioridad | None = None,
    limite: Annotated[int, Query(ge=1, le=100)] = 20,
    desplazamiento: Annotated[int, Query(ge=0)] = 0,
):
    with conexion() as db:
        filas = db.execute(
            """SELECT * FROM solicitudes
               WHERE (? IS NULL OR estado = ?)
                 AND (? IS NULL OR prioridad = ?)
               ORDER BY id LIMIT ? OFFSET ?""",
            (estado, estado, prioridad, prioridad, limite, desplazamiento),
        ).fetchall()
        return [dict(fila) for fila in filas]


@app.get("/solicitudes/{solicitud_id}", response_model=Solicitud)
def consultar_solicitud(solicitud_id: IdSolicitud):
    with conexion() as db:
        return buscar(db, solicitud_id)


@app.patch("/solicitudes/{solicitud_id}/prioridad", response_model=Solicitud)
def cambiar_prioridad(solicitud_id: IdSolicitud, datos: CambioPrioridad):
    with conexion() as db:
        db.execute(
            "UPDATE solicitudes SET prioridad = ? WHERE id = ?",
            (datos.prioridad.value, solicitud_id),
        )
        return buscar(db, solicitud_id)


@app.patch(
    "/solicitudes/{solicitud_id}/estado",
    response_model=Solicitud,
    responses={409: {"description": "Transición inválida"}},
)
def cambiar_estado(solicitud_id: IdSolicitud, datos: CambioEstado):
    with conexion() as db:
        # La lectura, validación y actualización comparten la transacción.
        db.execute("BEGIN IMMEDIATE")
        solicitud = buscar(db, solicitud_id)
        actual = Estado(solicitud["estado"])
        try:
            motivo = validar_cambio_estado(actual, datos.estado, datos.motivo)
        except MotivoRequerido as exc:
            raise HTTPException(status_code=422, detail=str(exc)) from exc
        except TransicionInvalida as exc:
            raise HTTPException(status_code=409, detail=str(exc)) from exc

        if datos.estado == actual:
            return solicitud
        db.execute(
            """UPDATE solicitudes
               SET estado = ?, ultimo_motivo_reapertura =
                   COALESCE(?, ultimo_motivo_reapertura)
               WHERE id = ?""",
            (datos.estado.value, motivo, solicitud_id),
        )
        return buscar(db, solicitud_id)
