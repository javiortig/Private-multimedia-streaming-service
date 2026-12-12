# Tablero del proyecto

**Propietario:** Javier. **Coordinación:** Javier y el agente integrador. **Entorno:** laboratorio local. El propietario puede reordenar un encargo en el chat principal. El integrador actualiza este archivo al abrir un hito, recibir una entrega o elevar una decisión.

| Hito | Responsable técnico | Estado | Evidencia y siguiente entrega |
| --- | --- | --- | --- |
| H0 · Organización | Integrador y auditoría | Verificado | Repositorio de confianza por decisión de Javier. Orquestador y delegados en Sol con esfuerzo muy alto. `make modelo` y revisión con traza. |
| H1 · Acceso y reproducción | Implementación y aceptación | Probado en el laboratorio | Dos invitados, carátula y sinopsis, audio y subtítulo, lectura de MP4, reanudación entre clientes y progreso individual. Firefox reprodujo el vídeo y el subtítulo en español. `make probar`. |
| H2 · Peticiones en Moonfin | Integración de solicitudes | Probado en la API de Moonbase y Seerr | Petición pendiente de Ana conservada al repetir. Luis tiene su propia cuenta y recibe 403 al abrir la solicitud de Ana. |
| H3 · Ventana de tres episodios | Precarga y aceptación | Ensayo de Episeerr terminado. Integración pendiente. | `make precarga` reproduce la búsqueda de un episodio en cola y el salto a una temporada sin aprobar en la regla ensayada. |
| H4 · Adquisición e importación | Implementación, tras H3 | Pendiente | Ensayar una fuente autorizada desde petición hasta biblioteca. Probar selección de audio y subtítulos, importación atómica, carátulas y espacio libre. |
| H5 · Piloto remoto | Integrador y Javier, tras H1–H4 | Pendiente de decisión del propietario | Elegir dispositivos y vía de acceso. Antes de invitar, probar HTTPS, restauración de cuentas y datos y revocación de un invitado. |

## Encargos y entregas del 12 de diciembre de 2026

| De → a | Encargo y criterio de aceptación | Devolución al integrador |
| --- | --- | --- |
| Javier → integrador | Mantener un orquestador híbrido y usar GPT 6.2 Sol con razonamiento muy alto. Confiar exclusivamente en la carpeta de este proyecto. | Configuración nativa verificada en esta carpeta y valores declarados en los dos roles. Se conservó la configuración general del modelo de Javier. |
| Integrador → auditoría | Revisar modelo efectivo del chat, los subagentes, la herencia y las capas de confianza. | El chat de preparación se inició en Astra/xhigh. Auditoría, integración de solicitudes y aceptación local ejecutaron turnos de Sol/xhigh. El proyecto nuevo abre Sol/xhigh. |
| Integrador → integración de solicitudes | Vincular identidades en Moonbase y Seerr. Pedir una película de ensayo dos veces y verificar permisos y persistencia. | Seerr guardó una solicitud pendiente de Ana para «A Trip to the Moon» y la reutilizó. La ficha de catálogo puede incluir quién solicitó un título. |
| Integrador → aceptación local | Comprobar el acceso por navegador y reproducir la prueba de Episeerr desde un contexto independiente. | Se confirmó que la prueba separa las llamadas a Sonarr de una descarga real. Se corrigió el catálogo de ensayo para que el episodio que Ana ya estaba viendo tuviera archivo. |
| Integrador → orquestador del proyecto | Revisar el reparto de autoridad y proponer un encargo para el revisor de precarga. | La revisión de solo lectura confirmó el control del propietario sobre acceso, experiencia y presupuesto. El encargo de revisión exige identificar qué episodios se seleccionan, cuándo y con qué evidencia. La primera traza registró 17 eventos y cinco ejecuciones de comandos terminadas, con código final 0. Se conserva en `.local/trazas/`. |

## Incidencias del laboratorio

En una prueba de accesibilidad, el formulario de Moonfin mostró la clave de ensayo de Luis en la salida de depuración. Se rotó la clave, se revocaron las sesiones afectadas y se verificó que el token y la clave anteriores devolvían HTTP 401. El nuevo inicio de sesión y la vinculación a Seerr funcionaron con la misma identidad. Las comprobaciones de navegador leen controles concretos y evitan volcar formularios de acceso.

## Decisiones reproducibles

**Pedir desde la misma aplicación.** Moonbase comunica Moonfin con Seerr; los invitados tienen permiso de petición y el administrador controla el alta. Un invitado no puede abrir directamente la petición de otro. El objeto de catálogo compartido puede identificar al solicitante. Antes de abrir el piloto, Javier podrá decidir si la visibilidad compartida es aceptable.

**Tres episodios por delante.** Para el episodio 2, la ventana es 3–5. Si el 4 ya está y el 5 está en cola, solo falta pedir el 3. En el ensayo, la regla de Episeerr buscó el 5 desde dos sesiones y, al acabar la temporada 1, buscó los tres primeros capítulos de la temporada 2. La prueba usa el webhook y la lógica de selección originales de Episeerr v4.1.2 con cola y catálogo de Sonarr simulados. Acredita los comandos que se emitirían. El rango 50–55 % de la prueba sirve para observar el disparo. El valor de producto propuesto es 10 %. [Código de Episeerr ensayado](https://github.com/Vansmak/episeerr/tree/c3dee3ad985331adbf4ef559591d753a24b722ee).

**Próximo encargo propuesto.** Al implementador le corresponde comparar un ajuste pequeño a Episeerr con un coordinador local que reutilice las API de Jellyfin y Sonarr. El revisor recibirá el mismo catálogo y deberá comprobar dos espectadores, episodios presentes o en cola, fin de temporada, episodios sin emitir y reinicio durante una petición. La elección que añada un componente de mantenimiento vuelve a Javier con el coste y la evidencia. La aprobación de una temporada autoriza los episodios comprendidos por la ventana.
