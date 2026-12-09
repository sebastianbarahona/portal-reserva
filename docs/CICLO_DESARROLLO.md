# Ciclo de desarrollo asistido por IA

Este proyecto se implementará con un ciclo sencillo de desarrollo dirigido por IA:

1. **Definir:** tomar una unidad pequeña de la especificación y fijar su resultado, límites y criterios de aceptación.
2. **Construir:** implementar únicamente esa unidad, con cambios pequeños y revisables.
3. **Comprobar:** ejecutar pruebas automatizadas y comprobaciones manuales pertinentes; corregir resultados inesperados.
4. **Revisar:** presentar el resultado, evidencia y decisiones pendientes para la revisión del solicitante.
5. **Registrar:** actualizar documentación, comandos comprobados y el estado del plan antes de iniciar la siguiente unidad.

No se considerará una etapa terminada por haber escrito código: necesita evidencia de comprobación y una revisión registrada. Si aparece una decisión que cambie alcance, seguridad, arquitectura o experiencia de usuario, el ciclo se detiene en **Revisar** hasta recibir definición.

## Plan incremental

| Etapa | Resultado verificable | Comprobación para cerrar |
| --- | --- | --- |
| 0. Base de trabajo | Estructura inicial, versiones fijadas, configuración de ejemplo y herramientas de prueba documentadas. | Versiones de Python/Podman registradas, puerto elegido libre, entorno de pruebas ejecutable. |
| 1. Persistencia | Migraciones idempotentes, SQLite, diez auditorios y creación segura del primer administrador. | Pruebas de esquema, siembra repetible y conservación de datos. |
| 2. Identidad y permisos | Sesiones, login/logout, CSRF, límites de login y administración básica de usuarios. | Pruebas de anónimo, roles, sesión expirada, CSRF y último administrador activo. |
| 3. Motor de reservas | Disponibilidad, creación, consulta propia, cancelación e historial a través de la API. | Pruebas de validaciones, solapamientos, intervalos contiguos, cancelación y fechas en Santiago. |
| 4. Concurrencia y administración | Conflictos transaccionales, respuesta recuperable por bloqueo y funciones administrativas de reservas. | Pruebas simultáneas que dejan una sola reserva y pruebas de autorización administrativa. |
| 5. Interfaz de usuario | Acceso, inicio, calendario, formulario, mis reservas y administración en español. | Recorrido de navegador: acceso → reserva → calendario → cancelación; teclado y vista móvil. |
| 6. Operación con contenedores | Nginx, API, volumen, red y scripts Podman rootless. | Solo el portal expone el puerto acordado; salud, persistencia y acceso desde otro equipo comprobados. |
| 7. Resiliencia y entrega | Backup/restauración, registros seguros, documentación operativa y evidencia final. | Restauración en volumen de prueba, pruebas completas y README con comandos realmente ejecutados. |

## Orden de cada etapa

Para cada etapa se abrirá una ficha breve con: alcance, archivos previstos, criterios de aceptación concretos y pruebas. Después de construirla se anotarán comandos ejecutados, resultados y cualquier desviación. Las pruebas de API se escribirán junto con el comportamiento; las pruebas E2E se añadirán cuando exista el flujo visible correspondiente.

## Punto de partida

La primera unidad es la **etapa 0: Base de trabajo**. Su objetivo es establecer una estructura reproducible sin implementar aún autenticación ni reservas. Al cerrarla, el repositorio debe tener el manifiesto de dependencias, configuración no secreta, esqueleto de pruebas y las versiones/herramientas efectivamente disponibles documentadas.

### Definiciones confirmadas para esta etapa

- El despliegue objetivo es Linux con Podman rootless. Windows se usará solo para desarrollo y pruebas locales.
- El único puerto publicado del portal será `8088`.
- Se fijarán versiones compatibles de las dependencias y de las imágenes al implementarlas, tras verificarlas en el entorno correspondiente.
- Se mantienen como supuestos de negocio: zona `America/Santiago`, atención de 08:00 a 22:00 y sin reservas que crucen de día.
- La grilla será de 30 minutos. Para la primera implementación se asume que las duraciones ofrecidas serán 30 o 60 minutos; esta restricción debe confirmarse antes de cerrar el motor de reservas de la etapa 3.
- Se entregarán scripts Bash para Linux y equivalentes PowerShell para la prueba local en Windows. Los scripts PowerShell no reemplazan el flujo de despliegue Linux.

### Evidencia inicial de entorno Windows (2026-11-03)

| Comprobación | Resultado |
| --- | --- |
| Python | 3.13.9 disponible |
| Node.js | v24.12.0 disponible |
| Podman | 5.8.3 instalado mediante WinGet; máquina WSL2 rootless iniciada correctamente |
| Puerto 8088 | Disponible al momento de la comprobación |

Por tanto, la etapa 0 puede preparar el proyecto y ejecutar pruebas Python locales. La configuración de Podman para Windows fue validada el 2026-11-03: WSL2 3.0.3.0, Ubuntu y `podman-machine-default` están disponibles; la máquina se inició en modo rootless, informó runtime `crun` y almacenamiento `overlay`, y ejecutó correctamente `quay.io/podman/hello`. Esta validación es local en Windows y no sustituye la validación final del despliegue Linux.

La secuencia detallada original y los criterios globales permanecen en [IMPLEMENTACION.md](IMPLEMENTACION.md). La fuente funcional y técnica es [ESPECIFICACION.md](ESPECIFICACION.md).
