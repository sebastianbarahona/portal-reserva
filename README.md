# Portal de reservas de auditorios

Portal liviano de reservas de auditorios, con calendario y accesos de usuario y administrador. La cantidad de auditorios activos se administra desde la configuración.

**Estado:** aplicación local implementada y verificada en contenedores para desarrollo. Quedan pendientes el recorrido E2E automatizado, la prueba de respaldo/restauración y la comprobación desde otro equipo antes de una entrega operativa.

- [Especificación funcional y técnica](docs/ESPECIFICACION.md)
- [Plan de trabajo y criterios de entrega](docs/IMPLEMENTACION.md)
- [Ciclo de desarrollo asistido por IA](docs/CICLO_DESARROLLO.md)
- [Tablero visual de avance](docs/ESTADO.md)
- [Guía para colaboradores](AGENTS.md)

## Decisiones de partida

Frontend con HTML, CSS y JavaScript sin framework; API Python con Flask y Gunicorn; SQLite como archivo persistente. Dos contenedores Podman: portal Nginx y API. SQLite vive en un volumen de la API y no necesita contenedor propio.

Único puerto publicado previsto: **`0.0.0.0:8088`**, dirigido al portal. Nginx entrega la interfaz y reenvía `/api/` a la API interna; el navegador utiliza siempre el mismo origen. La API y la base no publican puertos en el host.

La siguiente persona debe seguir el plan y registrar versiones exactas y comandos comprobados al implementar. Los comandos del plan son objetivos de entrega, no herramientas existentes.

## Comprobación local de la base

En Windows PowerShell, desde la raíz del proyecto:

```powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r backend\requirements-dev.txt
.\.venv\Scripts\python.exe -m pytest -c backend\pyproject.toml backend\tests
```

En Linux, los comandos equivalentes usan `.venv/bin/python`. La prueba actual solo comprueba el esqueleto de la API mediante `GET /health`; las reglas de negocio se incorporarán en sus etapas respectivas.

## Administrador inicial

Cuando corresponda crear la primera cuenta, el comando pide correo y contraseña de forma interactiva y no muestra la contraseña ni su hash:

```powershell
.\.venv\Scripts\python.exe backend\create_admin.py --database .\data\reservas.sqlite3
```

El comando aplica las migraciones antes de crear la cuenta. Solo funciona si aún no existe un administrador y exige una contraseña de al menos 12 caracteres. En el despliegue Linux se ejecutará dentro del contenedor API con `DATABASE_PATH=/data/reservas.sqlite3`.

## Contenedores locales

En Windows PowerShell, con Podman iniciado:

```powershell
.\scripts\build.ps1
.\scripts\up.ps1
```

El portal queda disponible en `http://127.0.0.1:8088`; Nginx sirve la interfaz y reenvía `/api/` internamente a la API. Para detener los contenedores sin borrar el volumen de datos:

```powershell
.\scripts\down.ps1
```

En Linux se usan los equivalentes `./scripts/build.sh`, `./scripts/up.sh` y `./scripts/down.sh`.

## Operación y comprobaciones

Los siguientes comandos se ejecutan desde la raíz. Los scripts Linux son la interfaz objetivo; los `.ps1` son equivalentes para pruebas locales de Windows.

| Acción | Linux | Windows PowerShell |
| --- | --- | --- |
| Crear primer administrador | `./scripts/create-admin.sh` | `.\scripts\create-admin.ps1` |
| Ejecutar pruebas aisladas | `./scripts/test.sh` | `.\scripts\test.ps1` |
| Crear respaldo SQLite consistente | `./scripts/backup.sh` | `.\scripts\backup.ps1` |
| Restaurar respaldo validado | `./scripts/restore.sh backups/archivo.sqlite3` | `.\scripts\restore.ps1 .\backups\archivo.sqlite3` |

El respaldo se guarda en `backups/`, que está excluido de Git. La restauración exige que la API esté detenida, pide escribir `RESTAURAR` y valida la integridad SQLite antes de reemplazar la base. Tras restaurar, iniciar de nuevo con `up.sh` o `up.ps1`.
