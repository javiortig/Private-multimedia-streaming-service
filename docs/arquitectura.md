# Contrato del servidor multimedia privado

Cada invitado usará Moonfin para buscar, pedir y reproducir. Jellyfin gestiona cuentas privadas, bibliotecas y progreso. Moonbase sirve la aplicación web y conecta la identidad del usuario con Seerr. Los paneles internos pertenecen al administrador. La primera versión propone archivos completos y 1080p, audio original y español si existe, pistas multicanal y subtítulos seleccionables. Los metadatos presentan carátula y sinopsis. La biblioteca local puede seguir reproduciéndose aunque una fuente de descarga deje de estar disponible.

## Flujos previstos

1. **Reproducción.** Moonfin → Jellyfin → archivo completo. El navegador es el primer cliente de ensayo. La prueba en televisor depende de disponer de un modelo representativo.
2. **Petición.** Cualquier cuenta invitada habilitada puede pedir películas y temporadas sin aprobación manual. Para un título con ficha, Moonfin → Moonbase → Seerr registra y autoaprueba la petición. H6 definirá cómo registrar títulos sin ficha. La petición se conserva mientras falte identificar la obra o encontrar una edición compatible en las fuentes autorizadas. Los gestores consultan las fuentes, usan qBittorrent para BitTorrent e importan en la biblioteca. Prowlarr es la integración prevista para índices compatibles. Una adquisición en curso se comparte. Jellyfin indexa el archivo y Seerr actualiza la disponibilidad.
3. **Series.** La petición autoaprobada autoriza las temporadas seleccionadas. Se empieza por el primer episodio emitido. Al alcanzar el umbral del 10 %, se prepara una ventana configurable, inicialmente los tres episodios siguientes por espectador. La cola reúne esas ventanas, descuenta lo presente o en curso y respeta emisión, temporada y perfil. Ante un paquete que exceda la ventana se espera otra edición. Se conserva lo ya visto. El coordinador debe poder reiniciar y reconciliar la cola sin duplicados. Dos automatizaciones concurrentes no deben decidir qué episodios pedir.
4. **Subtítulos y disco.** Bazarr completa subtítulos. Descargas y biblioteca comparten sistema de archivos para permitir enlaces duros. Jellyfin monta la biblioteca de solo lectura. Se priorizan peticiones sobre precarga, con espacio reservado para importar y transcodificar; ante falta de espacio se pausa y se avisa.
5. **Apertura futura.** Caddy termina HTTPS en una dirección alcanzable. La topología depende de la conexión del servidor. Probar restauración de cuentas, progreso y peticiones antes de abrir acceso a invitados. El propietario elige las fuentes cuya distribución está autorizada y da la aprobación para abrir el piloto.

El coste previsto en licencias obligatorias y modelos durante el visionado es 0 €. La infraestructura y el uso de modelos durante el desarrollo se contabilizan aparte. El streaming directo mediante torrents y el asistente conversacional quedan para una decisión posterior basada en el piloto.

El estado de cada flujo se mantiene en [el plan](plan.md).
