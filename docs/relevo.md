# Relevo del orquestador

## Abrir el proyecto

El repositorio está en `/home/javier/proyectos/multimedia-privado`. Abre esa carpeta en Codex o ejecuta `make orquestar` desde ella. Usa GPT‑6.2 Sol con esfuerzo `xhigh` para el orquestador, el implementador y el revisor. `make modelo` comprueba la configuración efectiva. Javier mantiene el control de las prioridades, la apertura remota, las fuentes y el gasto.

Para iniciar el chat siguiente copia este encargo.

> Asume la coordinación técnica del proyecto multimedia privado con Javier como propietario. Lee `AGENTS.md`, `docs/relevo.md` y `docs/plan.md`. Comprueba la rama, el estado del laboratorio y el modelo con `make estado`, `make estado-h4` y `make modelo`. Usa un encargo acotado por agente y conserva cada seguimiento dentro de su mismo hilo. Propón el objetivo, los encargos y las pruebas antes de abrir el siguiente hito. Devuelve a Javier las decisiones materiales y registra resultados, instrucciones reproducibles y dudas abiertas en el tablero.

## Dónde está el contexto

| Si necesitas | Consulta |
| --- | --- |
| Alcance aprobado, estado de los hitos y decisiones del propietario | [Tablero](plan.md) y [contrato del servidor](arquitectura.md) |
| Trabajo del implementador, del revisor y del integrador | [Guía de colaboración](colaboracion.md) y el historial de Git |
| Regla de tres episodios, simulación y límites de Sonarr | [Precarga](precarga.md) y `make probar-coordinador` |
| Prueba de adquisición de película y sus datos | [Adquisición](adquisicion.md) y `.local/h4/evidencia.json` cuando el ensayo haya completado |
| Comprobaciones de documentación | `make comprobar-docs` y [criterio de revisión](colaboracion.md#documentación-en-cada-cambio) |

El laboratorio básico corre en el proyecto Compose `multimedia-privado`, con Moonfin en 18096 y Seerr en 15055. H4 usa `multimedia-h4`, con Moonfin en 18496, Seerr en 18455 y Radarr en 18478. Las dos instancias son locales y guardan sus credenciales en carpetas distintas dentro de `.local/`. El repositorio remoto de GitHub es público. Confirma la publicación de cada entrega con Javier y mantén fuera del repositorio credenciales y trazas locales.

## Decisiones que conserva el siguiente chat

- Los invitados buscan, piden y reproducen en Moonfin, con Jellyfin como biblioteca y Seerr como gestor de solicitudes.
- Para series, el coordinador autorizado tiene una ventana de tres posiciones, umbral inclusivo del 10 %, unión de espectadores y exclusión de episodios disponibles, en cola, sin emitir o de temporadas sin aprobar. La simulación y el ensayo de adquisición de película son recorridos distintos.
- H3 aún requiere comprobar aprobación de una temporada en Seerr, su traducción a episodios y la orden controlada a Sonarr. El ensayo debe verificar la cobertura completa de las ediciones antes de solicitar una y reconciliar una respuesta perdida.
- Antes de H5, Javier debe decidir dispositivos y forma de acceso. El piloto requiere una prueba de restauración y revocación de invitado.
- Los agentes entregan el cambio, la prueba reproducible, los resultados y lo pendiente. El integrador conserva los criterios, las decisiones y las pruebas en Git para que una sesión nueva pueda retomar el trabajo con los archivos pertinentes.
