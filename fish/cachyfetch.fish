# cachyfetch: fastfetch con il logo CachyOS 3D che gira IN SOTTOFONDO:
# il prompt resta libero e puoi scrivere mentre il logo gira.
# Il logo si ferma (sull'ultimo fotogramma) quando dai il primo Invio,
# quando ridimensioni la finestra o con: cachyfetch --stop
#
#   cachyfetch          fastfetch + logo animato
#   cachyfetch --stop   ferma il logo
#   cachyfetch --cache  prepara i fotogrammi di tutte le GIF
#
# Colore:  set -U cachyfetch_colore rosso      (torna blu: set -e -U cachyfetch_colore)
# Stile ASCII invece dei blocchi:  set -U cachyfetch_chafa "--symbols ascii --fg-only"
function cachyfetch --description 'fastfetch con il logo CachyOS 3D che gira in sottofondo'
    set -l dir (test -n "$XDG_DATA_HOME"; and echo $XDG_DATA_HOME; or echo ~/.local/share)/cachyfetch
    set -l anim python3 -I $dir/cachyfetch-anim.py
    set -l gif $dir/cachyos-3d.gif
    if set -q cachyfetch_colore; and test -f $dir/cachyos-3d-$cachyfetch_colore.gif
        set gif $dir/cachyos-3d-$cachyfetch_colore.gif
    end
    set -l chafa_args "--symbols block+border+space --fg-only --colors full"
    set -q cachyfetch_chafa; and set chafa_args $cachyfetch_chafa

    switch "$argv[1]"
        case --stop
            if set -q __cachyfetch_pid
                kill $__cachyfetch_pid 2>/dev/null
                set -e __cachyfetch_pid
            end
            functions -e __cachyfetch_stop_preexec __cachyfetch_stop_prompt 2>/dev/null
            return
        case --cache
            for g in $dir/cachyos-3d*.gif
                echo "cache: "(path basename $g)
                $anim frames $g 48 24 "$chafa_args" >/dev/null
            end
            return
    end
    cachyfetch --stop

    # una scheda nuova può partire a 80x24 prima di avere la misura vera:
    # aspetta fino a 0,5 s che la finestra si ingrandisca
    set -l size (stty size </dev/tty 2>/dev/null | string split ' ')
    for i in (seq 10)
        test (count $size) -eq 2; and test $size[2] -ge 110; and test $size[1] -ge 26; and break
        sleep 0.05
        set size (stty size </dev/tty 2>/dev/null | string split ' ')
    end
    if not test -f $gif; or test (count $size) -ne 2; or test $size[2] -lt 110; or test $size[1] -lt 26
        fastfetch
        return
    end

    set -l frames ($anim frames $gif 48 24 "$chafa_args" 2>/dev/null)
    set -l first $frames/0000.txt
    if test -z "$frames"; or not test -f $first
        fastfetch
        return
    end
    set -l h (count (cat $first))

    # fastfetch col primo fotogramma come logo; l'output passa da fish per
    # contarne le righe e sapere dove sta il logo sullo schermo
    set -l out (fastfetch --pipe false --logo-type file-raw --logo $first \
        --logo-width 48 --logo-height $h --logo-padding-top 0 --logo-padding-left 1 \
        --logo-padding-right 3 | string collect)
    printf '%s\n' $out
    # righe sullo schermo (una riga più larga della finestra va a capo e ne
    # occupa due) e colonne occupate, per seguire il logo se la finestra cambia
    set -l n 0
    set -l w 0
    for l in (string split \n -- $out | string length --visible)
        set n (math "$n + max(1, ceil($l / $size[2]))")
        test $l -gt $w; and set w $l
    end

    set -g __cachyfetch_pid ($anim start $frames $n $fish_pid $w)
    test -n "$__cachyfetch_pid"; or return

    # al primo comando (o al primo Invio a vuoto) il logo si ferma:
    # da lì in poi lo schermo può scorrere e il logo finirebbe sopra il testo
    function __cachyfetch_stop_preexec --on-event fish_preexec
        cachyfetch --stop
    end
    set -g __cachyfetch_prompts 0
    function __cachyfetch_stop_prompt --on-event fish_prompt
        set -g __cachyfetch_prompts (math $__cachyfetch_prompts + 1)
        test $__cachyfetch_prompts -ge 2; and cachyfetch --stop
    end
end
