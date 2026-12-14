#!/bin/sh
# Completa los metadatos del MKV que Radarr ya importó.
# Recibe la ruta dentro de /data y la clave de edición. Publica el NFO y
# un póster derivado de un fotograma junto al vídeo.

set -eu
video="$(realpath "$1")"
case "$video" in
    /data/biblioteca/peliculas/*/*.mkv) ;;
    *) printf '%s\n' 'La ruta del vídeo cae fuera de la biblioteca de ensayo.' >&2; exit 1 ;;
esac
test -s "$video"
folder="$(dirname "$video")"

# La ficha liga el título de catálogo al vídeo sintético transferido en la prueba.
nfo="$(mktemp "$folder/.nfo-h4.XXXXXX")"
poster="$(mktemp "$folder/.poster-h4.XXXXXX")"
trap 'rm -f -- "$nfo" "$poster"' EXIT

if [ "${2:-muestra}" = sintel ]; then
    cat > "$nfo" <<'NFO'
<?xml version="1.0" encoding="UTF-8"?>
<movie>
  <title>Sintel</title>
  <year>2010</year>
  <plot>Una viajera busca al dragón que salvó. Sintel, © Blender Foundation. CC BY 3.0. Póster adaptado de un fotograma. Fuente: https://durian.blender.org/ · Licencia: https://creativecommons.org/licenses/by/3.0/</plot>
  <uniqueid type="tmdb" default="true">45745</uniqueid>
  <tmdbid>45745</tmdbid>
</movie>
NFO
else
    cat > "$nfo" <<'NFO'
<?xml version="1.0" encoding="UTF-8"?>
<movie>
  <title>A Trip to the Moon</title>
  <year>1917</year>
  <plot>Muestra sintética del laboratorio H4. Contiene dos pistas de audio y subtítulos de ensayo.</plot>
  <uniqueid type="tmdb" default="true">174695</uniqueid>
  <tmdbid>174695</tmdbid>
</movie>
NFO
fi
/usr/lib/jellyfin-ffmpeg/ffmpeg -nostdin -loglevel error -y -i "$video" \
    -frames:v 1 -vf 'scale=300:450:force_original_aspect_ratio=increase,crop=300:450' \
    -c:v mjpeg -f image2 "$poster"
chmod 644 "$nfo" "$poster"
mv -f -- "$nfo" "$folder/movie.nfo"
mv -f -- "$poster" "$folder/poster.jpg"
printf '%s\n' 'Publicados la sinopsis NFO y el póster de la edición.'
