# Relevo del orquestador

## Abrir el proyecto

El repositorio está en `/home/javier/proyectos/multimedia-privado`. Abre esa carpeta en Codex o ejecuta `make orquestar` desde ella. Usa GPT‑6.2 Sol con esfuerzo `xhigh` para el orquestador, el implementador y el revisor. `make modelo` comprueba la configuración efectiva del proyecto. Contrasta también el modelo y el esfuerzo del chat. Javier mantiene el control de las prioridades, la apertura remota, las fuentes y el gasto.

## Estado al cierre

**H5 sigue abierto en su chat de coordinación.** La revisión restauró una invitada, su petición de T1, 65 segundos de progreso y las reservas SQLite. Firefox reanudó el vídeo y el coordinador emitió cero órdenes nuevas. Caddy revocó el acceso a la invitada deshabilitada y el otro invitado siguió funcionando. *Sintel* y los cuatro primeros episodios de *Pioneer One* pasaron la adquisición en la misma instancia local. El 15 de diciembre, Firefox reprodujo ambos títulos en ventanas de escritorio y estrecha. El nodo Tailscale asociado a Javier sirvió Moonfin, ambas peticiones y rangos de los dos medios con un certificado HTTPS válido. Falta ensayar desde el móvil y el ordenador de Javier. El piloto sigue pendiente de la decisión de apertura. [Pruebas de H5](plan.md#ejecución-de-h5).

**H3 y H4 siguen aceptados en el laboratorio con fuentes sintéticas.** H3 quedó acreditado en `b640955` desde una instancia nueva. E1 arrancó después de la autoaprobación de T1. Ana activó E3 al 10 % y un proceso nuevo confirmó la captura sin duplicarla. La ventana conjunta con Luis añadió E6 y dejó fuera T2. H4 acreditó petición autoaprobada, descarga e importación de película. Consulta el [resultado de H3](precarga.md#aceptación-con-servicios-reales) y el [resultado de H4](adquisicion.md#aceptación-de-la-autoaprobación).

La evidencia privada de primera ejecución de H3 está en `.local/h3/validacion/evidencia.json`. La prueba de autoaprobación de H4 está en `.local/h4/autoaprobacion/evidencia.json`. Los informes de `aceptacion` conservan la repetición de H3 y la petición previa de H4 que se aprobó manualmente. En otra máquina, usa los resúmenes versionados y repite la aceptación en instancias de ensayo nuevas.

## Dónde está el contexto

| Si necesitas | Consulta |
| --- | --- |
| Alcance aprobado, estado de los hitos y decisiones del propietario | [Tablero](plan.md) y [contrato del servidor](arquitectura.md) |
| Trabajo del implementador, del revisor y del integrador | [Guía de colaboración](colaboracion.md) y el historial de Git |
| Regla de tres episodios, evidencia y límites de Sonarr | [Precarga](precarga.md), `make probar-h3` y `make probar-coordinador` |
| Prueba de adquisición y autoaprobación de película | [Adquisición](adquisicion.md) y `.local/h4/autoaprobacion/evidencia.json` |
| Decisiones, encargos y condiciones de apertura del piloto | [Preparación de H5](plan.md#preparación-de-h5--14-de-diciembre-de-2026) |
| Comprobaciones de documentación | `make comprobar-docs` y [criterio de revisión](colaboracion.md#documentación-en-cada-cambio) |

El laboratorio básico usa Moonfin en 18096 y Seerr en 15055. La instancia H3 habitual usa Moonfin en 18596, Seerr en 18555 y Sonarr en 18589. H4 usa Moonfin en 18496, Seerr en 18455 y Radarr en 18478. Consulta su estado con `make estado`, `make estado-h3` y `make estado-h4`. Cada instancia guarda sus credenciales por separado dentro de `.local/`. El remoto de GitHub es público. Publica cuando Javier lo encargue y mantén fuera de Git las credenciales y trazas locales.

## Decisiones que conserva el siguiente chat

- Los invitados buscan, piden y reproducen en Moonfin. Seerr aprueba automáticamente las nuevas solicitudes de películas y temporadas para las cuentas privadas. Jellyfin sirve la biblioteca.
- Para series, el coordinador autorizado tiene una ventana de tres posiciones, umbral inclusivo del 10 %, unión de espectadores y exclusión de episodios disponibles, en cola, sin emitir o de temporadas sin aprobar. La simulación y el ensayo de adquisición de película son recorridos distintos.
- En H3 el coordinador es la única vía automática de captura. Seerr conserva la autoaprobación y Sonarr mantiene la cola y la importación. La prueba usa una serie y una fuente sintética. Para el piloto hay que ampliar el catálogo, configurar la fuente que elija Javier y decidir cómo supervisar el proceso.
- Javier eligió ordenador y móvil, pidió una sola arquitectura de acceso para piloto y versión final y autorizó el ensayo privado con Tailscale y Caddy para HTTPS. Él asocia el nodo a su cuenta e identifica los dos dispositivos. Él decide la apertura a invitados al terminar la prueba.
- Javier autorizó estudiar y ensayar fuentes gratuitas y pidió priorizar las de catálogo amplio. El ensayo acreditó *Sintel* de Blender Foundation y E1–E4 de *Pioneer One* desde Internet Archive. Las condiciones y las demás candidatas están en el [tablero](plan.md#fuentes-gratuitas-para-h5).
- Usa un solo chat de coordinación por hito. Javier abrirá el del siguiente hito al cerrar H5.
- Los agentes entregan el cambio, la prueba reproducible, los resultados y lo pendiente. El integrador conserva los criterios, las decisiones y las pruebas en Git para que una sesión nueva pueda retomar el trabajo con los archivos pertinentes.

## Primer encargo técnico pendiente

Termina H5 en el mismo chat. El móvil de Javier ya está autorizado en Caddy. El cliente temporal `ordenador-h5` debe asociarse a la misma cuenta. Una vez conectado, incorpora ambos dispositivos a Caddy y ejecuta `uv run h5/navegador.py --remoto` desde el ordenador. Verifica desde una red exterior HTTPS, búsqueda, petición, reproducción y reanudación. Retira el permiso de red de un dispositivo de ensayo y comprueba la revocación de la sesión invitada. Registra el resultado y lleva a Javier la decisión de apertura.

El integrador sustituye este borrador por el prompt definitivo al cerrar H5. La coordinación de H5 continúa en su chat actual.

## Prompt para el siguiente chat

```text
Asume la coordinación técnica del siguiente hito de /home/javier/proyectos/multimedia-privado con Javier como propietario. Usa GPT-6.2 Sol y razonamiento xhigh. Lee AGENTS.md, docs/relevo.md y docs/plan.md, confirma en Git el cierre de H5 y sigue el primer encargo del relevo. Mantén un solo chat hasta cerrar el nuevo hito.
```
