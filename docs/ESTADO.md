# Tablero de avance

Leyenda: `◻ Pendiente` · `◐ En curso` · `● Terminado` · `⚠ Bloqueado`

| Etapa | Estado | Puntos terminados | Siguiente punto |
| --- | --- | --- | --- |
| 0. Base de trabajo | ● Terminado | Entorno, estructura, dependencias, configuración y prueba de humo | Revisión continua durante las etapas siguientes |
| 1. Persistencia | ● Terminado | Migración, diez auditorios, restricciones iniciales y primer administrador comprobados | Revisión continua |
| 2. Identidad y permisos | ● Terminado | Sesiones, CSRF, roles, cuentas, protección del último administrador y límite de login persistente revisados | Revisión continua |
| 3. Motor de reservas | ● Terminado | Disponibilidad, creación transaccional, historial, cancelación y validaciones temporales revisadas | Revisión continua |
| 4. Concurrencia y administración | ● Terminado | Conflicto simultáneo, administración y bloqueo recuperable revisados | Revisión continua |
| 5. Interfaz de usuario | ◐ En curso | Selector visual de bloques 30/60 min, panel lateral por sección, capacidad por auditorio, agenda personal e historial, y agenda global exclusiva de administración | Recorrido E2E de teclado y vista móvil |
| 6. Operación con contenedores | ● Terminado | Imágenes saludables, red, volumen, proxy, scripts, respaldo/restauración aislada y publicación mínima verificados | Revisión continua |
| 7. Resiliencia y entrega | ◐ En curso | Reglas principales cubiertas por 28 pruebas aisladas y reinicio persistente comprobado | Recorrido E2E accesible, verificación desde otro equipo y entrega |

## Lista activa: etapa 0

- [x] Confirmar destino Linux con Podman rootless y prueba local Windows.
- [x] Confirmar puerto público `8088`.
- [x] Comprobar Python, Node.js y disponibilidad inicial del puerto.
- [x] Instalar y validar Podman rootless localmente.
- [x] Crear la estructura inicial del repositorio.
- [x] Fijar e instalar dependencias de desarrollo.
- [x] Añadir configuración no secreta y una aplicación mínima comprobable.
- [x] Ejecutar la prueba de humo y documentar comandos comprobados.
- [x] Revisar y cerrar la etapa 0.

Este tablero se actualiza al cierre de cada punto del ciclo **definir → construir → comprobar → revisar → registrar**.

## Lista activa: etapa 1

- [x] Crear la migración inicial y el registro de versiones aplicadas.
- [x] Sembrar exactamente los auditorios 1 a 10 de forma idempotente.
- [x] Activar y comprobar claves foráneas para cada conexión SQLite.
- [x] Completar y probar las restricciones iniciales del modelo de datos.
- [x] Implementar la creación interactiva y segura del primer administrador.
- [x] Revisar y cerrar la etapa 1.

## Lista activa: etapa 2

- [x] Implementar sesión opaca en cookie HttpOnly y almacenamiento SQLite.
- [x] Exigir CSRF antes del login y en logout.
- [x] Implementar login, consulta de usuario actual, logout y expiración.
- [x] Añadir autorización por rol y gestión de cuentas.
- [x] Aplicar límite de intentos de login.
- [x] Probar la protección del último administrador activo.
- [x] Probar invalidación de sesión tras cambio de contraseña o desactivación.
- [x] Revisar y cerrar la etapa 2.

## Lista activa: etapa 3

- [x] Implementar disponibilidad sin exponer datos personales.
- [x] Crear reservas con validación horaria y transacción SQLite.
- [x] Comprobar conflicto por solapamiento e intervalos contiguos.
- [x] Implementar listado propio e historial.
- [x] Implementar cancelación de reservas futuras.
- [x] Probar fechas pasadas, valores inválidos y cambios de hora.
- [x] Revisar y cerrar la etapa 3.

## Lista activa: etapa 4

- [x] Probar dos creaciones solapadas simultáneas: una `201` y una `409`.
- [x] Permitir al administrador consultar todas las reservas.
- [x] Exigir motivo al administrador para cancelar una reserva ajena.
- [x] Probar respuesta recuperable ante bloqueo SQLite agotado.
- [x] Revisar y cerrar la etapa 4.

## Lista activa: etapa 5

- [x] Construir acceso y cierre de sesión en español.
- [x] Mostrar los diez auditorios y su estado actual.
- [x] Conectar el formulario de reserva y el listado propio a la API.
- [x] Construir calendario mes/día, filtros y actualización periódica.
- [x] Añadir cancelación y administración de cuentas desde la interfaz.
- [x] Reemplazar el ingreso manual de horas por bloques visuales de 30/60 minutos y mejorar las vistas diaria/mensual.
- [x] Separar Reservar, Mi agenda, Usuarios y Configuración mediante navegación lateral accesible.
- [x] Añadir mantenedor administrativo de privilegios, auditorios y horarios operativos.
- [x] Añadir capacidad máxima al mantenedor de auditorios y al selector de reserva.
- [x] Separar la agenda personal de la disponibilidad global; limitar «Todas las reservas» al administrador.
- [x] Clasificar reservas propias como próximas, en curso o historial según la hora del servidor.
- [x] Añadir restablecimiento de contraseña y eliminación protegida de cuentas sin historial.
- [x] Distinguir visualmente bloques no disponibles y reservas ocupadas; tachar reservas realizadas en agenda mensual.
- [x] Comprobar manualmente inicio de sesión y creación de una reserva persistida.
- [ ] Ejecutar recorrido E2E de navegador, teclado y vista móvil.
- [ ] Revisar y cerrar la etapa 5.

## Lista activa: etapa 6

- [x] Construir imágenes, red, volumen y proxy de mismo origen.
- [x] Añadir scripts Linux y PowerShell para crear el administrador y ejecutar pruebas aisladas.
- [x] Implementar respaldo SQLite consistente y restauración con validación y confirmación.
- [x] Ejecutar una restauración en volumen de prueba y comprobar persistencia.
- [x] Revisar publicación de puertos, logs, salud y endurecimiento operativo.
- [x] Revisar y cerrar la etapa 6.

## Lista activa: etapa 7

- [x] Ejecutar la suite aislada de API y persistencia en contenedor.
- [x] Confirmar que el reinicio conserva el administrador y la reserva creados localmente.
- [ ] Automatizar o completar el recorrido E2E de teclado y vista móvil.
- [ ] Comprobar acceso desde otro equipo de la red al puerto publicado.
- [ ] Revisar documentación de entrega y cerrar la etapa 7.
