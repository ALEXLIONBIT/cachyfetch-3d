#!/usr/bin/env python3
"""cachyfetch-anim: fa girare il logo di cachyfetch in sottofondo, accanto al prompt.

  cachyfetch-anim.py frames <gif> <larg> <alt> <chafa-args>   prepara i fotogrammi, stampa la cartella
  cachyfetch-anim.py start  <cartella> <righe> <pid-fish> [larg] anima in sottofondo, stampa il pid
                                                              (larg = colonne usate da fastfetch)

Ogni fotogramma viene scritto con una sola write() su /dev/tty, salvando e
ripristinando il cursore: la tty serializza le write, quindi non si mescola
con quello che fish scrive mentre digiti.
"""
import fcntl, glob, hashlib, os, re, shlex, struct, subprocess, sys, tempfile, termios, time

ANSI = re.compile(r"\x1b\[[0-9;?]*[A-Za-z]")
FPS = 24


def cache_root():
    return os.path.join(os.environ.get("XDG_CACHE_HOME") or os.path.expanduser("~/.cache"), "cachyfetch")


def make_frames(gif, w, h, chafa_args):
    st = os.stat(gif)
    key = hashlib.sha256(f"{gif}|{st.st_mtime_ns}|{st.st_size}|{w}x{h}|{chafa_args}|v1".encode()).hexdigest()[:16]
    out = os.path.join(cache_root(), key)
    if os.path.isfile(os.path.join(out, "done")):
        return out
    os.makedirs(out, exist_ok=True)
    with tempfile.TemporaryDirectory() as tmp:
        subprocess.run(["ffmpeg", "-loglevel", "error", "-i", gif, "-fps_mode", "passthrough",
                        os.path.join(tmp, "%04d.png")], check=True)
        pngs = sorted(glob.glob(os.path.join(tmp, "*.png")))
        frames = []
        for p in pngs:
            r = subprocess.run(["chafa", "--format", "symbols", "--animate", "off", "--polite", "on",
                                "--size", f"{w}x{h}", *shlex.split(chafa_args), p],
                               capture_output=True, text=True, check=True)
            lines = r.stdout.replace("\x1b[?25l", "").replace("\x1b[?25h", "").rstrip("\n").split("\n")
            frames.append(lines)
    height = max(len(f) for f in frames)
    for i, lines in enumerate(frames):
        lines = lines + [""] * (height - len(lines))
        # ogni riga larga esattamente w colonne, così copre il fotogramma prima
        fixed = [l + "\x1b[0m" + " " * max(0, w - len(ANSI.sub("", l))) for l in lines]
        with open(os.path.join(out, f"{i:04d}.txt"), "w") as f:
            f.write("\n".join(fixed) + "\n")
    open(os.path.join(out, "done"), "w").close()
    return out


def cursor_row(fd):
    old = termios.tcgetattr(fd)
    new = termios.tcgetattr(fd)
    new[3] &= ~(termios.ICANON | termios.ECHO)
    new[6][termios.VMIN], new[6][termios.VTIME] = 0, 2  # 0,2 s di timeout
    termios.tcsetattr(fd, termios.TCSANOW, new)
    try:
        os.write(fd, b"\x1b[6n")
        buf, t0 = b"", time.time()
        while time.time() - t0 < 1:
            c = os.read(fd, 1)
            if not c:
                continue
            buf += c
            m = re.search(rb"\x1b\[(\d+);(\d+)R", buf)
            if m:
                return int(m.group(1))
        return None
    finally:
        termios.tcsetattr(fd, termios.TCSANOW, old)


def winsize(fd):
    return struct.unpack("HHHH", fcntl.ioctl(fd, termios.TIOCGWINSZ, b"\0" * 8))[:2]


def start(folder, nlines, fish_pid, width=0):
    files = sorted(glob.glob(os.path.join(folder, "[0-9]*.txt")))
    frames = [open(f).read().rstrip("\n").split("\n") for f in files]
    fd = os.open("/dev/tty", os.O_RDWR | os.O_NOCTTY)
    row = cursor_row(fd)
    rows, cols = winsize(fd)  # misurata insieme al cursore: un resize dopo questo punto lo vede il ciclo
    if row is None or not frames:
        return
    top = row - nlines  # il logo è la prima riga stampata da fastfetch
    if top < 1:
        return
    width = width or cols
    # righe nello scrollback sopra lo schermo: se il cursore non è in fondo non è
    # mai scorso niente (scheda nuova); se è in fondo, lo scrollback c'è
    back = 0 if row < rows else 1 << 30

    def render(top):
        # fotogrammi già pronti da scrivere (padding sinistro 1 colonna)
        return [("\x1b7\x1b[?2026h" + "".join(f"\x1b[{top + i};2H{l}" for i, l in enumerate(lines))
                 + "\x1b[?2026l\x1b8").encode() for lines in frames]
    blobs = render(top)

    if os.fork():
        return
    os.setsid()
    if os.fork():
        os._exit(0)
    print(os.getpid(), flush=True)
    for s in (0, 1, 2):
        os.close(s)
    i, t0 = 1, time.monotonic()
    try:
        while True:
            os.kill(fish_pid, 0)              # fish chiuso -> esco
            r, c = winsize(fd)
            if (r, c) != (rows, cols):
                # finestra ridimensionata (anche solo la barra delle schede che compare):
                # il terminale sposta il testo in blocco, il logo lo segue
                # righe che vanno (o andavano già) a capo: il terminale le rimpagina
                # e il testo si sposta in modo diverso -> esco
                if c != cols and (c < width or width > cols):
                    break
                if r < rows:                  # più bassa: il testo sale solo se il cursore uscirebbe
                    move = -max(0, row - r)
                else:                         # più alta: ridiscendono righe dallo scrollback
                    move = min(r - rows, back)
                row, top, back = row + move, top + move, back - move
                rows, cols = r, c
                blobs = render(top)
            if top < 1:                       # logo fuori dallo schermo: aspetto
                time.sleep(1 / FPS)
                t0 = time.monotonic() - i / FPS
                continue
            os.write(fd, blobs[i % len(blobs)])
            i += 1
            delay = t0 + i / FPS - time.monotonic()
            if delay > 0:
                time.sleep(delay)
    except OSError:
        pass
    os._exit(0)


if __name__ == "__main__":
    cmd = sys.argv[1]
    if cmd == "frames":
        print(make_frames(sys.argv[2], int(sys.argv[3]), int(sys.argv[4]), sys.argv[5]))
    elif cmd == "start":
        start(sys.argv[2], int(sys.argv[3]), int(sys.argv[4]), int(sys.argv[5]) if len(sys.argv) > 5 else 0)
