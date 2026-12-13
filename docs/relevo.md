# Relevo del orquestador

## Abrir el proyecto

El repositorio está en `/home/javier/proyectos/multimedia-privado`. Abre esa carpeta en Codex o ejecuta `make orquestar` desde ella. Usa GPT‑6.2 Sol con esfuerzo `xhigh` para el orquestador, el implementador y el revisor. `make modelo` comprueba la configuración efectiva. Javier mantiene el control de las prioridades, la apertura remota, las fuentes y el gasto.

## Estado al cierre

**H4 aceptado en el laboratorio.** El commit de cierre de H4 es `424edd5` en `main`. El vídeo sintético solicitado por Ana llegó a Jellyfin, fue reproducido en Firefox y quedó disponible en Seerr. `make probar-h4` pasó también al repetir el ensayo tras detener los contenedores. El resumen de resultados permanece en [Adquisición](adquisicion.md#resultado-de-la-prueba). Usa `make estado` y `make estado-h4` para consultar la disponibilidad actual de ambos laboratorios.

Un agente en una sesión nueva usó esta página para reconstruir el resultado de H4, reconocer las dependencias del piloto y formular la primera prueba de H3. Para continuar en otra máquina, parte del resumen versionado de adquisición y ejecuta allí `make probar-h4` si necesitas evidencia de ese entorno.

## Dónde está el contexto

| Si necesitas | Consulta |
| --- | --- |
| Alcance aprobado, estado de los hitos y decisiones del propietario | [Tablero](plan.md) y [contrato del servidor](arquitectura.md) |
| Trabajo del implementador, del revisor y del integrador | [Guía de colaboración](colaboracion.md) y el historial de Git |
| Regla de tres episodios, simulación y límites de Sonarr | [Precarga](precarga.md) y `make probar-coordinador` |
| Prueba de adquisición de película y sus datos | [Adquisición](adquisicion.md) y `.local/h4/aceptacion/evidencia.json` tras un ensayo completado |
| Comprobaciones de documentación | `make comprobar-docs` y [criterio de revisión](colaboracion.md#documentación-en-cada-cambio) |

El laboratorio básico corre en el proyecto Compose `multimedia-privado`, con Moonfin en 18096 y Seerr en 15055. El H4 aceptado usa `multimedia-h4-aceptacion`, con Moonfin en 18496, Seerr en 18455 y Radarr en 18478. Las dos instancias son locales y guardan sus credenciales en carpetas distintas dentro de `.local/`. El repositorio remoto de GitHub es público. Publica los cambios cuando Javier lo encargue y mantén fuera de Git las credenciales y trazas locales.

## Decisiones que conserva el siguiente chat

- Los invitados buscan, piden y reproducen en Moonfin, con Jellyfin como biblioteca y Seerr como gestor de solicitudes.
- Para series, el coordinador autorizado tiene una ventana de tres posiciones, umbral inclusivo del 10 %, unión de espectadores y exclusión de episodios disponibles, en cola, sin emitir o de temporadas sin aprobar. La simulación y el ensayo de adquisición de película son recorridos distintos.
- H3 aún requiere comprobar aprobación de una temporada en Seerr, su traducción a episodios y la orden controlada a Sonarr. El ensayo debe verificar la cobertura completa de las ediciones antes de solicitar una y reconciliar una respuesta perdida.
- Antes de H5, Javier debe decidir dispositivos y forma de acceso. El piloto requiere una prueba de restauración y revocación de invitado.
- Los agentes entregan el cambio, la prueba reproducible, los resultados y lo pendiente. El integrador conserva los criterios, las decisiones y las pruebas en Git para que una sesión nueva pueda retomar el trabajo con los archivos pertinentes.

## Primer encargo técnico pendiente

La integración de series de H3 es el paso técnico previo al piloto. Si Javier lo prioriza, pide al implementador comprobar la aprobación de una temporada desde Moonfin y Seerr en una instancia aislada. El implementador debe producir un registro que vincule la identidad, el ID de serie, la temporada aprobada y los episodios autorizados. Pide a un revisor que reproduzca esa comprobación desde el requisito original.

La ficha candidata para ese ensayo ya se consultó en Seerr. `The Office` (EE. UU., 2005) tiene TMDB `2316`, TVDB `73244`, seis episodios en la primera temporada y veintidós en la segunda. Pide solo la primera temporada desde la interfaz, comprueba que la segunda queda excluida y registra cero órdenes de adquisición en esta fase. El primer encargo de H3 dejará el comando o los pasos para reproducirlo.

Con esa evidencia, abre otro encargo para adaptar el simulador a eventos de Jellyfin y consultas a Sonarr. El primer ensayo debe mostrar las órdenes que emitiría para dos espectadores, el avance del 9 al 10 %, un episodio en cola y una edición con cobertura fuera de la ventana. Antes de probar descargas reales, acuerda con Javier las fuentes y confirma que exista una sola vía que pueda autorizar la captura. Usa una instancia aparte para conservar el laboratorio de películas como prueba de referencia.

## Prompt para el siguiente chat

```text
Asume la coordinación técnica de /home/javier/proyectos/multimedia-privado con Javier como propietario. Trabaja con GPT-6.2 Sol y razonamiento xhigh. Lee AGENTS.md, docs/relevo.md y docs/plan.md. Verifica la rama, los laboratorios y el modelo con make estado, make estado-h4 y make modelo.

H4 ya está aceptado en el laboratorio. Retoma la integración pendiente de H3. Presenta el encargo del implementador y la prueba del revisor. El primer objetivo es verificar en una instancia aislada que un invitado puede pedir desde Moonfin la temporada 1 de la serie indicada en el relevo y que el administrador puede aprobarla en Seerr. Comprueba que la temporada 2 queda excluida y se emiten cero órdenes de adquisición. Registra la prueba reproducible y eleva a Javier cualquier decisión material sobre fuentes o acceso.

Al cerrar el hito, actualiza el tablero y el relevo, verifica el prompt con make relevo y pega su texto completo en tu respuesta final para que Javier pueda abrir el chat siguiente.
```
