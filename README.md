# cachyfetch-3d

Il logo di CachyOS in **3D che gira** accanto alle informazioni di fastfetch, ogni volta che apri il terminale.

![anteprima nel terminale](preview/terminale.gif)

*(L'anteprima mostra solo il logo: nel terminale a destra ci sono le solite informazioni di fastfetch.)*

Il logo è un modello 3D fatto in Blender a partire dall'SVG ufficiale di CachyOS: la "C" in rilievo con le sue facce a origami e i tre pallini come sfere lucide. [anifetch](https://github.com/Notenlish/anifetch) lo trasforma in caratteri a blocchi colorati con [chafa](https://hpjansson.org/chafa/) e lo fa girare al posto del logo fisso di fastfetch.

## Cosa serve

- fish
- fastfetch, chafa, ffmpeg
- pipx (per installare `anifetch-cli`)
- un terminale con colori a 24 bit (GNOME Console, Ptyxis, Konsole, kitty, Alacritty…)

Su CachyOS/Arch:

```sh
sudo pacman -S --needed fish fastfetch chafa ffmpeg python-pipx
```

## Installazione

```sh
git clone https://github.com/ALEXLIONBIT/cachyfetch-3d
cd cachyfetch-3d
./install.sh
```

Poi apri un nuovo terminale. Lo script lavora solo nella tua home, senza sudo:

| Cosa | Dove |
|---|---|
| funzione `cachyfetch` | `~/.config/fish/functions/cachyfetch.fish` |
| config di fastfetch | `~/.config/fastfetch/cachyfetch.jsonc` |
| GIF del logo | `~/.local/share/cachyfetch/` |
| saluto all'avvio | in fondo a `~/.config/fish/config.fish` |
| `anifetch-cli` | con `pipx`, se non c'è già |

Alla fine prepara la cache dell'animazione, così al primo avvio parte subito.

## Uso

All'apertura del terminale il logo gira finché non premi un tasto. Quel tasto ferma l'animazione ma non viene scritto.

```sh
cachyfetch           # gira finché non premi un tasto
cachyfetch -l 2      # gira 2 volte (3 secondi a giro)
```

Se la finestra è più stretta di 110 colonne o più bassa di 26 righe, parte il fastfetch normale per non rompere l'impaginazione.

### Colore

```sh
set -U cachyfetch_colore rosso     # logo rosso
set -e -U cachyfetch_colore        # torna blu
```

### Stile ASCII

Al posto dei blocchi puoi usare lettere, come il logo originale di fastfetch:

```sh
set -U cachyfetch_chafa "--symbols ascii --fg-only"
cachyfetch --cache                 # prepara la cache per il nuovo stile
```

Per tornare ai blocchi: `set -e -U cachyfetch_chafa`.

## Rifare le GIF

`build/make.sh` rifà le GIF in `logo/` dall'SVG di CachyOS (`/usr/share/icons/cachyos.svg`). Servono Blender, librsvg, ImageMagick e ffmpeg, e ci mette pochi secondi.

```sh
build/make.sh                                # blu e rosso
COLORI="rosso:0 viola:150" build/make.sh     # altri colori: nome:tinta
```

La tinta è il terzo valore di `magick -modulate 100,115,<tinta>`: 100 lascia il colore com'è, 0 o 200 lo girano di 180° (il ciano diventa rosso). Dopo aver rifatto le GIF, rilancia `./install.sh`.

In `build/spin3d.py` puoi cambiare spessore del rilievo, luci, camera e materiali.

## Come funziona

- **3D**: `spin3d.py` importa l'SVG in Blender, estrude i triangoli del logo in un solido e ci proietta sopra i colori originali; i fianchi sono verde-acqua scuro per far vedere lo spessore. Le sfere girano insieme al logo. 72 fotogrammi con sfondo trasparente: un giro completo in 3 secondi che si ripete senza scatti.
- **Terminale**: anifetch usa una GIF e non un video, perché solo così mantiene la trasparenza e lo sfondo resta quello del terminale.
- **Shell e terminale giusti**: sotto anifetch fastfetch vedrebbe `anifetch` come shell. `cachyfetch` legge shell, terminale e font del terminale da fish e li passa a fastfetch (`FF_SHELL`, `FF_TERM`, `FF_TERMFONT`).
- **Schede nuove**: alcuni terminali avviano la shell a 80×24 prima di dare alla scheda la misura vera. `cachyfetch` aspetta fino a mezzo secondo prima di decidere se c'è spazio.

## English

Spinning 3D CachyOS logo next to fastfetch info in fish, made with Blender and played by anifetch + chafa. Install with `./install.sh` (needs fish, fastfetch, chafa, ffmpeg, pipx). `set -U cachyfetch_colore rosso` for the red logo. Rebuild the GIFs with `build/make.sh`.

## Licenza

Il codice è sotto licenza MIT (vedi `LICENSE`).

Il logo di CachyOS appartiene al progetto [CachyOS](https://cachyos.org). Questo è un progetto amatoriale, non ufficiale e non collegato a CachyOS. Le GIF in `logo/` sono rielaborazioni del logo fatte per uso personale nel terminale.
