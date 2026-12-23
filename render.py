#!/usr/bin/env python3
"""Runner generik video-engine.  Pakai: python render.py SRC_DIR WORK_DIR MODE PROJECT
Log publik hanya berisi nama tahap; semua keluaran lain masuk WORK_DIR/render.log."""
import os, sys, json, shutil, subprocess, zipfile, traceback
from pathlib import Path
from multiprocessing import Pool

MODES = {  # lebar, tinggi, fps, crf, preset, nama file
    'preview':    (854, 480, 24, '26', 'veryfast', 'preview.mp4'),
    'final':      (1920, 1080, 30, '20', 'veryfast', 'final.mp4'),
    'final-4k':   (3840, 2160, 30, '20', 'veryfast', 'final.mp4'),
}

def run(*cmd):
    subprocess.run([str(c) for c in cmd], check=True)

def segment(job):
    proj, scripts, mode, a, b, out = job
    sys.path[:0] = [scripts, proj]
    import ency_lib as E
    E.load_project(proj)
    import scenes
    sc = scenes.build(E)
    w, h, fps, crf, preset, _ = MODES[mode]
    p = subprocess.Popen(['ffmpeg', '-y', '-loglevel', 'error', '-f', 'rawvideo', '-pix_fmt', 'rgb24',
        '-s', '1920x1080', '-r', str(fps), '-i', '-', '-vf', f'scale={w}:{h}:flags=lanczos',
        '-c:v', 'libx264', '-threads', '1', '-preset', preset, '-tune', 'animation', '-crf', crf, '-pix_fmt', 'yuv420p', out],
        stdin=subprocess.PIPE)
    for i in range(a, b):
        p.stdin.write(E.compose_frame(sc, i / fps).tobytes())
    p.stdin.close()
    if p.wait():
        raise RuntimeError('ffmpeg gagal pada satu bagian')

def main(src, work, mode, name, say):
    say('1/5 Membuka proyek')
    with zipfile.ZipFile(src / f'{name}.zip') as z:
        z.extractall(work)
    proj, scripts = work / 'project', work / 'style' / 'scripts'

    say('2/5 Menyiapkan voiceover')
    exts = ('m4a', 'mp3', 'wav', 'aac', 'ogg')
    own = [src / f'voiceover.{e}' for e in exts if (src / f'voiceover.{e}').exists()]
    packed = [proj / f'voiceover.{e}' for e in exts if (proj / f'voiceover.{e}').exists()]
    vo = (own or packed)[0]
    clean = work / 'clean.wav'
    run('ffmpeg', '-y', '-loglevel', 'error', '-i', vo, '-af',
        'highpass=f=70,afftdn=nf=-30,loudnorm=I=-16:TP=-1.5:LRA=11', '-ar', '44100', '-ac', '2', clean)
    for f in packed:
        f.unlink()
    shutil.move(clean, proj / 'voiceover.wav')
    dur = float(subprocess.check_output(['ffprobe', '-v', 'error', '-show_entries', 'format=duration',
        '-of', 'csv=p=0', str(proj / 'voiceover.wav')]))
    script = json.loads((proj / 'script.json').read_text(encoding='utf-8'))
    script['duration'] = dur
    (proj / 'script.json').write_text(json.dumps(script, ensure_ascii=False), encoding='utf-8')

    say('3/5 Sinkronisasi dan campur audio')
    run(sys.executable, scripts / 'ency_align.py', proj)
    run(sys.executable, scripts / 'ency_audio.py', proj)

    fps = MODES[mode][2]
    total = int(round(dur * fps))
    n = (os.cpu_count() or 2) * 3
    cuts = [total * i // n for i in range(n + 1)]
    out = work / 'out'
    out.mkdir(exist_ok=True)
    jobs = [(str(proj), str(scripts), mode, cuts[i], cuts[i + 1], str(out / f'p{i:03d}.mp4')) for i in range(n)]
    say(f'4/5 Render ({n} bagian)')
    with Pool(os.cpu_count() or 2) as pool:
        for i, _ in enumerate(pool.imap(segment, jobs), 1):
            say(f'    bagian {i}/{n} selesai')

    say('5/5 Menggabungkan')
    (out / 'list.txt').write_text(''.join(f"file '{j[5]}'\n" for j in jobs))
    run('ffmpeg', '-y', '-loglevel', 'error', '-f', 'concat', '-safe', '0', '-i', out / 'list.txt',
        '-i', proj / 'data' / 'mix.wav', '-c:v', 'copy', '-c:a', 'aac', '-b:a', '192k', '-shortest',
        '-movflags', '+faststart', work / MODES[mode][5])

if __name__ == '__main__':
    src, work = Path(sys.argv[1]).resolve(), Path(sys.argv[2]).resolve()
    mode, name = sys.argv[3], sys.argv[4]
    work.mkdir(parents=True, exist_ok=True)
    console = os.fdopen(os.dup(1), 'w', buffering=1)
    log = open(work / 'render.log', 'w')
    os.dup2(log.fileno(), 1)
    os.dup2(log.fileno(), 2)
    try:
        main(src, work, mode, name, lambda s: print(s, file=console, flush=True))
    except BaseException:
        traceback.print_exc()
        sys.stderr.flush()
        print('GAGAL. Rincian ada di error.7z (bagian Artifacts).', file=console)
        sys.exit(1)
