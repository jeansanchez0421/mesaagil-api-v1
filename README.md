# MesaÁgil API

**Fase 1 del reto de Testing automatizado y DevOps**

MesaÁgil es una pyme colombiana ficticia que administra solicitudes de soporte. Esta API permite registrar y consultar solicitudes, asignar prioridades y cambiar el estado. Una solicitud cerrada requiere un motivo para reabrirse.

El proyecto usa Python 3.10 o posterior, FastAPI y SQLite. Está pensado para ejecución local con datos ficticios. El archivo SQLite se crea al iniciar el servidor y conserva los datos entre reinicios.

## Ejecución local

Desde la carpeta que contiene main.py:

~~~bash
python -m venv .venv
~~~

Activa el entorno con uno de estos comandos:

| Entorno | Comando |
|---|---|
| macOS o Linux | source .venv/bin/activate |
| Windows PowerShell | .venv\Scripts\Activate.ps1 |

~~~bash
python -m pip install -r requirements.txt
python -m uvicorn main:app --reload
~~~

Abre [Swagger UI](http://127.0.0.1:8000/docs) para enviar solicitudes desde el navegador. El [esquema OpenAPI](http://127.0.0.1:8000/openapi.json) describe las operaciones y sus cuerpos JSON. La interfaz de Swagger carga sus recursos desde Internet. Los comandos de terminal de esta guía permiten hacer la demostración cuando la interfaz no está disponible.

La base predeterminada es mesaagil.sqlite3 en el directorio desde el que se ejecuta el servidor. Puedes indicar otra ruta mediante la variable de entorno MESAAGIL_DB. Usa una ruta nueva para preparar una clase con una base vacía.

## Operaciones

| Método y ruta | Función |
|---|---|
| POST /solicitudes | Crea una solicitud abierta. La prioridad predeterminada es media. |
| GET /solicitudes | Lista solicitudes con filtros opcionales estado y prioridad, y paginación mediante limite y desplazamiento. |
| GET /solicitudes/{solicitud_id} | Consulta la solicitud por identificador. |
| PATCH /solicitudes/{solicitud_id}/prioridad | Cambia la prioridad a baja, media o alta. |
| PATCH /solicitudes/{solicitud_id}/estado | Cambia el estado y exige un motivo al reabrir. |

## Estados y reglas

| Estado actual | Estados siguientes |
|---|---|
| abierta | en_progreso o cerrada |
| en_progreso | cerrada |
| cerrada | abierta, con motivo obligatorio |

Solicitar el mismo estado devuelve la solicitud sin modificarla. El campo ultimo_motivo_reapertura conserva el motivo de la última reapertura. Un cambio inválido de estado devuelve HTTP 409. Una reapertura con motivo ausente o vacío devuelve HTTP 422 y conserva el estado cerrado. Un identificador inexistente devuelve HTTP 404.

## Demostración para la clase

En Swagger UI, abre cada operación y pulsa **Try it out**. También puedes usar estos comandos en Bash. Después de crear la solicitud, cambia el valor de ID por el que devuelva la API.

~~~bash
BASE=http://127.0.0.1:8000
curl -sS -i -X POST "$BASE/solicitudes" \
  -H 'Content-Type: application/json' \
  -d '{"titulo":"No puedo iniciar sesión","descripcion":"El formulario devuelve un error."}'

ID=1
curl -sS -i -X PATCH "$BASE/solicitudes/$ID/prioridad" \
  -H 'Content-Type: application/json' -d '{"prioridad":"alta"}'
curl -sS -i -X PATCH "$BASE/solicitudes/$ID/estado" \
  -H 'Content-Type: application/json' -d '{"estado":"en_progreso"}'
curl -sS -i -X PATCH "$BASE/solicitudes/$ID/estado" \
  -H 'Content-Type: application/json' -d '{"estado":"cerrada"}'

# Debe devolver 422. Consulta la solicitud para comprobar que sigue cerrada.
curl -sS -i -X PATCH "$BASE/solicitudes/$ID/estado" \
  -H 'Content-Type: application/json' -d '{"estado":"abierta","motivo":"   "}'
curl -sS -i "$BASE/solicitudes/$ID"

# Debe devolver 200 con estado abierta y el motivo registrado.
curl -sS -i -X PATCH "$BASE/solicitudes/$ID/estado" \
  -H 'Content-Type: application/json' \
  -d '{"estado":"abierta","motivo":"El error volvió a ocurrir."}'
~~~

**Pregunta para la sesión.** ¿Qué evidencia aporta la prueba de la regla en dominio.py y qué evidencia aporta la solicitud HTTP seguida de una consulta?

## Pruebas de ejemplo

~~~bash
python -m unittest discover -s tests -v
~~~

Las tres pruebas de partida verifican el motivo obligatorio, su normalización y una transición inválida. Se pueden ampliar con los casos de cierre válido y repetición del mismo estado para el trabajo de la primera entrega.

## Ejecución de pruebas automatizadas (pytest)

Con el entorno virtual activo:

~~~bash
python -m pip install pytest
pytest -v
~~~
