# Entrega para quien implementará

## Resultado esperado

Construir lo descrito en [ESPECIFICACION.md](ESPECIFICACION.md). Esta entrega contiene documentación, no código ejecutable. No modificar `AGENTS.md` para realizar la implementación.

## Estructura a crear

```text
frontend/             # HTML, CSS y JavaScript, calendario y pantallas
backend/app/          # autenticación, reservas, usuarios y acceso SQLite
backend/migrations/   # esquema versionado y diez auditorios iniciales
backend/tests/        # pytest: API, permisos, fechas y concurrencia
deploy/               # Containerfiles y configuración Nginx
scripts/              # scripts Bash Linux y equivalentes PowerShell de prueba local
tests/e2e/            # recorrido del portal con Playwright
.env.example          # configuración de muestra sin credenciales
```

## Secuencia de trabajo

1. Comprobar `podman --version`, espacio disponible y que el puerto 8088 esté libre. Si está ocupado, documentar otro puerto y mantener un único binding `0.0.0.0` para el portal. Registrar versiones reales; no se han comprobado en esta preparación.
2. Crear dependencias fijadas, esquema y migraciones; implementar inicialización idempotente y comando interactivo para el administrador inicial.
3. Implementar sesiones, CSRF, permisos y cuentas. Verificar acceso deshabilitado y protección del último administrador.
4. Implementar disponibilidad, creación y cancelación; resolver concurrencia en la transacción antes de construir la interfaz.
5. Construir pantallas en español, calendario mes/día y filtros. Integrar rutas relativas `/api/`, estados de carga y manejo de conflictos.
6. Crear imágenes y scripts Bash para Podman rootless en Linux, más equivalentes PowerShell para pruebas locales en Windows. Nginx en 8080 interno y API en 8000 interno; volumen persistente y red dedicada. Arranque debe esperar salud y fallar claramente si un servicio no inicia.
7. Ejecutar pruebas, backup/restauración y verificación desde otro equipo. Actualizar README con comandos comprobados y evidencia.

## Interfaz operativa a entregar

Los siguientes scripts son requisitos futuros; **todavía no existen**:

| Comando previsto | Responsabilidad |
| --- | --- |
| `./scripts/build.sh` | Construir ambas imágenes con Podman |
| `./scripts/up.sh` | Crear red/volumen si faltan e iniciar sin duplicar contenedores |
| `./scripts/create-admin.sh` | Pedir correo y contraseña de forma interactiva, sin mostrarlos en logs |
| `./scripts/down.sh` | Detener y retirar contenedores, conservando datos |
| `./scripts/test.sh` | Ejecutar pruebas de API en contenedor con DB temporal |
| `./scripts/test-e2e.sh` | Ejecutar pruebas de navegador contra entorno de prueba |
| `./scripts/backup.sh` | Crear copia SQLite consistente con permisos restringidos |
| `./scripts/restore.sh <archivo>` | Validar copia y restaurar con API detenida y confirmación explícita |

Los comandos Bash son la interfaz de despliegue en Linux. Cada operación tendrá un equivalente `*.ps1` para pruebas locales en Windows; su documentación indicará cualquier diferencia de Podman Desktop o permisos y no se considerará validación del despliegue Linux.

Configuración de ejemplo: `TZ=America/Santiago`, `PORTAL_PORT=8088`, `DATABASE_PATH=/data/reservas.sqlite3`, `SESSION_TTL_SECONDS=28800`, `COOKIE_SECURE=false`. La configuración de producción con TLS debe cambiar `COOKIE_SECURE=true`. Nunca colocar contraseñas reales en `.env.example`.

## Criterios de aceptación

- [ ] Existen exactamente diez auditorios y se ve su disponibilidad por intervalo.
- [ ] Un usuario puede entrar, reservar, consultar lo propio y cancelar una reserva futura.
- [ ] El calendario muestra ocupación existente sin revelar datos ajenos.
- [ ] El administrador gestiona cuentas y consulta/cancela todas las reservas con motivo.
- [ ] La API rechaza acceso anónimo, manipulación de propietario y operaciones fuera de rol.
- [ ] Dos creaciones simultáneas superpuestas dejan una sola reserva; intervalos contiguos funcionan.
- [ ] Se prueban cruces parciales, reservas contenidas, fechas pasadas, cambio horario y valores inválidos.
- [ ] Cancelar libera el intervalo y preserva historial; reiniciar conserva usuarios y reservas.
- [ ] Las sesiones expiran, logout invalida acceso y peticiones sin CSRF son rechazadas.
- [ ] Calendario y formulario funcionan con teclado y en pantalla móvil.
- [ ] `podman port` muestra publicación solo para el portal en `0.0.0.0:8088`; API sin binding al host.
- [ ] El portal es accesible desde otro equipo mediante `http://<IP-del-host>:8088`; los puertos internos no se publican.
- [ ] Backup restaurado recupera usuarios y reservas en un volumen de prueba.
- [ ] README explica arranque desde cero, primer administrador, pruebas, logs, parada y restauración.

No hay cobertura porcentual impuesta: deben estar automatizadas las reglas de reserva, autorización y persistencia. Usar pytest para API y Playwright para el recorrido de acceso → reserva → calendario → cancelación, con datos aislados de cualquier despliegue real.
