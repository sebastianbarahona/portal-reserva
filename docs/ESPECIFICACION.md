# Especificación del portal

## Alcance y decisiones iniciales

Gestionar auditorios activos configurables. Interfaz en español, adaptable a móvil y escritorio. Reservas individuales con confirmación inmediata; sin pagos, correos, recurrencias ni aprobación administrativa en la primera versión.

Supuestos editables: zona horaria `America/Santiago`, atención todos los días de 08:00 a 22:00, intervalos de 30 minutos y duraciones permitidas de 30, 60, 90 o 120 minutos. No permitir reservas que crucen de día. Estas son decisiones iniciales, no requisitos confirmados por el solicitante.

## Accesos y permisos

Un formulario de acceso y dos áreas según rol; enlaces visibles «Acceso usuario» y «Acceso administrador». La API comprueba el rol en cada operación.

| Acción | Usuario | Administrador |
| --- | --- | --- |
| Ver disponibilidad del auditorio seleccionado | Sí | Sí |
| Ver disponibilidad global y agenda de todos los auditorios | No | Sí |
| Crear reserva propia | Sí | Sí |
| Ver detalle y cancelar reserva propia futura | Sí | Sí |
| Ver detalle y cancelar cualquier reserva futura | No | Sí |
| Crear, desactivar, restablecer contraseña o eliminar cuentas sin historial | No | Sí |
| Asignar privilegio `user` o `admin` | No | Sí, preservando al último administrador activo |
| Crear, renombrar, definir capacidad o desactivar auditorios | No | Sí |
| Cambiar horario mínimo y máximo de reservas | No | Sí, si no contradice reservas futuras |

No hay registro público. El administrador crea cuentas de usuario; el primer administrador se genera con un comando interactivo dentro del contenedor. No incluir credenciales predeterminadas. Impedir desactivar al último administrador activo. Las reservas pasadas permanecen como historial.

## Pantallas y comportamiento

1. Acceso: correo, contraseña, errores claros y cierre de sesión.
2. Navegación: panel lateral de secciones «Reservar» y «Mi agenda» para toda sesión; «Todas las reservas», «Usuarios» y «Configuración» solo para administrador.
3. Reservar: selector de auditorios activos con su capacidad máxima y selector visual de bloques. Mostrar únicamente la disponibilidad del auditorio y fecha elegidos.
4. Mi agenda: próximas, en curso e historial; las realizadas y canceladas no se pueden cancelar. Mantener una vista mensual personal que detalle auditorio y horario; las realizadas se muestran tachadas.
5. Todas las reservas: solo administrador; estado actual de cada auditorio y agenda diaria/mensual global sin identidad ni motivo de quien reservó.
6. Administración: gestión de cuentas y privilegios `user/admin`; mantenedor de nombre, capacidad, estado de auditorios y horario operativo. Sin edición directa de reservas: cancelar y volver a crear.

Otros usuarios ven únicamente auditorio y horario ocupado. Motivo, identidad y correo quedan limitados al propietario y al administrador. Incluir estados de carga, vacío y error, navegación por teclado y etiquetas en formularios.

## Reglas de reserva y concurrencia

La API valida auditorio existente, usuario activo, fechas futuras, horario y duración. Intervalos semiabiertos `[inicio, fin)`: 10:00–11:00 y 11:00–12:00 son compatibles.

Existe choque si una reserva activa del mismo auditorio cumple `existente.inicio < nuevo.fin AND existente.fin > nuevo.inicio`. Ejecutar comprobación e inserción en una misma transacción SQLite `BEGIN IMMEDIATE`; aplicar también al reactivar cualquier dato futuro si se agrega esa función. Dos solicitudes simultáneas para el mismo intervalo deben producir una sola reserva y un conflicto `409`. Configurar espera acotada por bloqueo; si se agota, devolver `503` recuperable, sin crear datos parciales.

La disponibilidad consultada no garantiza la reserva hasta recibir `201`. Cancelar conserva el registro, autor, fecha y motivo; deja de bloquear horarios. Las cancelaciones repetidas no crean efectos adicionales.

## Arquitectura y despliegue

```text
Navegador → host:8088 → portal Nginx:8080
                           └─ /api/ → api:8000 → /data/reservas.sqlite3
```

Dos contenedores separados unidos por una red bridge dedicada `reservas-net`. Únicamente el portal lleva `-p 0.0.0.0:8088:8080`; API sin `-p`, sin red host. No publicar SQLite ni montar su volumen en Nginx. No montar el socket Podman. El binding interno de la API puede ser `0.0.0.0:8000` dentro de su contenedor.

Nginx sirve archivos estáticos y conserva el prefijo `/api/` al hacer proxy. API con Flask, Gunicorn y consultas parametrizadas del módulo estándar `sqlite3`. Frontend sin compilación y sin CDN obligatoria. Fijar dependencias e imágenes a versiones verificadas al construir; ejecutar procesos sin privilegios y comprobar permisos del volumen con Podman rootless.

Volumen nombrado `reservas-data`, montado en `/data` únicamente en API. Activar claves foráneas en cada conexión. Una instancia de API es suficiente para este alcance. Guardar tiempos como enteros UTC y convertir a Santiago al mostrar; recibir RFC 3339 con offset y validar su correspondencia con la zona, incluyendo cambios de hora.

HTTP en 8088 corresponde al despliegue inicial en red controlada. Antes de usar credenciales sobre Internet, terminar TLS en el propio portal y conservar un solo puerto publicado; activar cookies `Secure` con HTTPS.

## Modelo de datos

| Tabla | Campos principales y restricciones |
| --- | --- |
| `users` | `id`, `email` único normalizado, `password_hash`, `role` (`user/admin`), `active`, `created_at` |
| `auditoriums` | `id` PK, `name` único, `capacity` entre 1 y 10.000 o pendiente en registros históricos, `active`; conservar historial al desactivar |
| `app_settings` | fila única con horario mínimo y máximo de reservas, más actor/fecha de última actualización |
| `audit_log` | actor, operación administrativa, recurso, detalle no sensible y fecha |
| `reservations` | `id`, FK `auditorium_id`, FK `user_id`, `starts_at`, `ends_at`, `purpose`, `status` (`active/cancelled`), `created_at`, FK `cancelled_by`, `cancelled_at`, `cancellation_reason`; CHECK inicio menor que fin |
| `sessions` | hash de token aleatorio, FK `user_id`, `expires_at`, token CSRF |
| `schema_migrations` | versión aplicada y fecha |

Índices por auditorio/estado/inicio/fin y propietario/inicio. Desactivar cuentas en lugar de borrar registros vinculados; invalidar sus sesiones. Las migraciones deben preservar reservas existentes y poder repetirse sin duplicar auditorios.

## Contrato API mínimo

Todas las rutas bajo `/api`; JSON, excepto respuestas `204`. Autenticación obligatoria salvo login, obtención inicial de CSRF y salud. Fechas y horas RFC 3339 con offset en solicitudes y respuestas.

| Método y ruta | Función |
| --- | --- |
| `GET /auth/csrf` | Entrega token CSRF ligado a sesión anónima previa al login |
| `POST /auth/login` | Recibe `email,password`; establece sesión; devuelve usuario y token CSRF |
| `GET /auth/me` | Usuario actual y token CSRF para recarga de página |
| `POST /auth/logout` | Invalida sesión y limpia cookie; `204` |
| `GET /auditoriums` | Lista auditorios activos y su capacidad |
| `GET /availability?from=…&to=…&auditorium_id=…` | Bloques ocupados sin datos personales; el detalle de un auditorio sirve para reservar; la consulta global sin auditorio es solo admin |
| `GET /reservations?scope=mine&from=…&to=…&phase=…&page=1` | Reservas propias; `scope=all` solo admin; `phase` separa próximas, en curso e historial; páginas de 50 registros |
| `POST /reservations` | `auditorium_id,starts_at,ends_at,purpose`; propietario obtenido de la sesión; `201` |
| `POST /reservations/{id}/cancel` | Propietario o admin; `reason` obligatorio para cancelación administrativa; devuelve registro actualizado |
| `GET /admin/users?page=1` | Cuentas paginadas, solo admin |
| `POST /admin/users` | Crea usuario con `email,password`; rol inicial `user`; `201` |
| `PATCH /admin/users/{id}` | Cambia `active`, `role` o restablece `password`; invalida sesiones; solo admin |
| `DELETE /admin/users/{id}` | Elimina una cuenta sin reservas ni acciones auditadas; no permite borrar la propia cuenta ni al último administrador activo |
| `GET/PATCH /admin/settings` | Consulta o cambia horario operativo; solo admin |
| `GET/POST /admin/auditoriums` | Lista todos o crea un auditorio; solo admin |
| `PATCH /admin/auditoriums/{id}` | Renombra o activa/desactiva un auditorio; solo admin |
| `GET /settings` | Expone el horario operativo al usuario autenticado |
| `GET /health` | Salud mínima y acceso a DB, sin rutas ni secretos; `200/503` |

Ejemplo de creación:

```json
{"auditorium_id":3,"starts_at":"2026-12-01T10:00:00-03:00","ends_at":"2026-12-01T11:00:00-03:00","purpose":"Reunión de equipo"}
```

Errores uniformes: `{"error":{"code":"RESERVATION_CONFLICT","message":"El auditorio ya está reservado en ese horario"}}`. Usar `400` para validación, `401` sin sesión, `403` permisos, `404` recurso ausente, `409` choque o correo duplicado, `429` límite de login y `503` indisponibilidad transitoria. Nunca devolver hashes, contraseñas ni trazas.

## Seguridad y operación

Contraseñas con scrypt mediante Werkzeug; sesiones opacas aleatorias en cookie HttpOnly y SameSite=Lax con vencimiento de 8 horas. Exigir CSRF en operaciones con cambios, incluido login con token previo entregado mediante `GET /auth/csrf`; validar ese token contra la sesión anónima y el origen permitido. Renovar sesión al autenticar y limitar intentos de login. No guardar tokens en localStorage. Deshabilitar CORS al usar el mismo origen.

Registrar errores y acciones de administración sin contraseñas ni cookies. Copias mediante API de backup SQLite, no copia cruda de un archivo en escritura; documentar restauración con API detenida. La baja y reconstrucción de contenedores deben conservar el volumen. No borrar volúmenes en el comando de parada.

Referencias técnicas: [transacciones SQLite](https://www.sqlite.org/lang_transaction.html) y [documentación Podman](https://podman.io/docs).
