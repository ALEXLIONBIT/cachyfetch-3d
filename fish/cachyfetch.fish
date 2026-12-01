# cachyfetch: fastfetch con il logo CachyOS 3D che gira (anifetch + chafa)
#
#   cachyfetch          gira finché non premi un tasto
#   cachyfetch -l 2     gira 2 volte (3 s a giro)
#   cachyfetch --cache  prepara la cache (lo fa install.sh; rifallo se cambi GIF o stile)
#
# Colore:  set -U cachyfetch_colore rosso      (torna blu: set -e -U cachyfetch_colore)
# Stile ASCII invece dei blocchi:  set -U cachyfetch_chafa "--symbols ascii --fg-only"
function cachyfetch --description 'fastfetch con il logo CachyOS 3D che gira'
    set -l dir (set -q XDG_DATA_HOME; and echo $XDG_DATA_HOME; or echo ~/.local/share)/cachyfetch
    set -l gif $dir/cachyos-3d.gif
    if set -q cachyfetch_colore; and test -f $dir/cachyos-3d-$cachyfetch_colore.gif
        set gif $dir/cachyos-3d-$cachyfetch_colore.gif
    end
    set -l chafa_args "--symbols block+border+space --fg-only --colors full"
    set -q cachyfetch_chafa; and set chafa_args $cachyfetch_chafa
    set -l opts -W 48 -H 24 -r 24 -pr 24 --chafa-arguments="$chafa_args" -c cachyfetch

    # cachyfetch --cache: prepara la cache di tutte le GIF lontano dal terminale.
    # Al primo avvio chafa interroga il terminale e le risposte, finite nello
    # stdin, farebbero chiudere anifetch come se avessi premuto un tasto.
    if test "$argv[1]" = --cache
        for g in $dir/cachyos-3d*.gif
            echo "cache: "(path basename $g)
            anifetch $g $opts -b </dev/null >/dev/null 2>&1
        end
        return
    end

    # una scheda nuova può partire a 80x24 prima di avere la misura vera:
    # aspetta fino a 0,5 s che la finestra si ingrandisca
    set -l size (stty size </dev/tty 2>/dev/null | string split ' ')
    for i in (seq 10)
        test (count $size) -eq 2; and test $size[2] -ge 110; and test $size[1] -ge 26; and break
        sleep 0.05
        set size (stty size </dev/tty 2>/dev/null | string split ' ')
    end
    # finestra piccola o anifetch assente -> fastfetch normale
    if not type -q anifetch; or not test -f $gif; or test (count $size) -ne 2; or test $size[2] -lt 110; or test $size[1] -lt 26
        fastfetch
        return
    end

    # sotto anifetch fastfetch vedrebbe "anifetch" come shell: shell, terminale
    # e font del terminale li legge fish e li passa a fastfetch
    for l in (fastfetch --pipe -l none -s shell:terminal:terminalfont)
        switch $l
            case 'Shell: *'
                set -fx FF_SHELL (string replace 'Shell: ' '' -- $l)
            case 'Terminal: *'
                set -fx FF_TERM (string replace 'Terminal: ' '' -- $l)
            case 'Terminal Font: *'
                set -fx FF_TERMFONT (string replace 'Terminal Font: ' '' -- $l)
        end
    end
    anifetch $gif $opts $argv
end
