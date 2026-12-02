#!/usr/bin/env bash
# Installa cachyfetch per l'utente corrente (niente sudo, niente file di sistema).
set -euo pipefail

here=$(cd "$(dirname "$0")" && pwd)
data=${XDG_DATA_HOME:-$HOME/.local/share}/cachyfetch
conf=${XDG_CONFIG_HOME:-$HOME/.config}

missing=()
for c in fish fastfetch chafa ffmpeg python3; do
    command -v "$c" >/dev/null || missing+=("$c")
done
if ((${#missing[@]})); then
    pkgs=$(printf '%s\n' "${missing[@]}" | sed 's/^python3$/python/' | tr '\n' ' ')
    echo "Mancano: ${missing[*]}"
    echo "Su CachyOS/Arch:  sudo pacman -S --needed $pkgs"
    exit 1
fi

mkdir -p "$data" "$conf/fish/functions"
cp "$here"/logo/*.gif "$data/"
cp "$here/fish/cachyfetch-anim.py" "$data/"
cp "$here/fish/cachyfetch.fish" "$conf/fish/functions/"

# Il saluto va in fondo a config.fish: su CachyOS config.fish carica
# cachyos-config.fish, che definisce già un fish_greeting con fastfetch.
cfg="$conf/fish/config.fish"
touch "$cfg"
if ! grep -q '# cachyfetch: saluto' "$cfg"; then
    cat >>"$cfg" <<'EOF'

# cachyfetch: saluto con il logo CachyOS 3D che gira mentre scrivi
function fish_greeting
    cachyfetch
end
EOF
    echo "Aggiunto il saluto in fondo a $cfg"
fi

fish -c "source '$conf/fish/functions/cachyfetch.fish'; cachyfetch --cache"

echo "Fatto. Apri un nuovo terminale."
echo "Logo rosso: set -U cachyfetch_colore rosso   (blu: set -e -U cachyfetch_colore)"
