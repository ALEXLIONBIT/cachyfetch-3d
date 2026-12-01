#!/usr/bin/env bash
# Rigenera le GIF in ../logo dal logo SVG di CachyOS.
# Serve: blender, rsvg-convert (librsvg), magick (imagemagick), ffmpeg.
#
#   ./make.sh                         blu + rosso da /usr/share/icons/cachyos.svg
#   ./make.sh logo.svg                da un altro SVG
#   COLORI="rosso:0 viola:150" ./make.sh
#       colori extra come nome:tinta, dove tinta è il valore di
#       "magick -modulate 100,115,<tinta>" (100 = nessun cambio, 0/200 = giro di 180°)
set -euo pipefail

here=$(cd "$(dirname "$0")" && pwd)
out=$here/../logo
svg=${1:-/usr/share/icons/cachyos.svg}
colori=${COLORI:-rosso:0}
work=$(mktemp -d)
trap 'rm -rf "$work"' EXIT

# texture: logo ritagliato, con i colori allargati oltre i bordi (niente alone nero sui lati)
rsvg-convert -w 1024 -h 1024 "$svg" -o "$work/logo1024.png"
magick "$work/logo1024.png" -trim +repage "$work/logo-trim.png"
magick "$work/logo-trim.png" \
    \( +clone -channel RGBA -blur 0x10 +channel \) \
    \( +clone -channel RGBA -blur 0x3 +channel \) \
    -delete 0 -compose Over -composite \
    \( "$work/logo-trim.png" \) -compose Over -composite \
    -alpha off "$work/logo-bleed.png"

blender -b --factory-startup -P "$here/spin3d.py" -- "$work/frames" "$work/logo-bleed.png" "$svg" 72 EEVEE

gif() {  # cartella_frame file.gif
    ffmpeg -y -loglevel error -framerate 24 -i "$1/f_%04d.png" -filter_complex \
        "scale=300:300:flags=lanczos,split[a][b];[a]palettegen=reserve_transparent=1:stats_mode=full[p];[b][p]paletteuse=alpha_threshold=100:dither=none" \
        -loop 0 "$2"
}

mkdir -p "$out"
gif "$work/frames" "$out/cachyos-3d.gif"
echo "creato logo/cachyos-3d.gif"
for c in $colori; do
    nome=${c%%:*}; tinta=${c#*:}
    mkdir -p "$work/frames-$nome"
    for f in "$work"/frames/f_*.png; do
        magick "$f" -modulate "100,115,$tinta" "$work/frames-$nome/$(basename "$f")"
    done
    gif "$work/frames-$nome" "$out/cachyos-3d-$nome.gif"
    echo "creato logo/cachyos-3d-$nome.gif"
done
