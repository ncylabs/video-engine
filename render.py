#!/usr/bin/env python3
"""Mesin render umum. Gaya, durasi, rasio, dan cara render ditentukan oleh zip proyek.
Pakai: python render.py SRC_DIR WORK_DIR MODE PROJECT

Zip proyek wajib punya render.json di akarnya:
  {"entry": "build.py", "pip": ["pillow"], "apt": []}
Skrip entry dijalankan dari folder zip dengan variabel:
  MODE = preview | final | final-4k     OUT = path mp4 yang harus dibuat
  SRC  = isi repo video-project         WORKERS = jumlah core
Log publik hanya berisi nama tahap; keluaran lain masuk WORK_DIR/render.log."""
import os, sys, json, subprocess, zipfile, traceback
from pathlib import Path

def run(*cmd, **kw):
    subprocess.run([str(c) for c in cmd], check=True, **kw)

def main(src, work, mode, name, say):
    say('1/4 Membuka proyek')
    root = work / 'proyek'
    with zipfile.ZipFile(src / f'{name}.zip') as z:
        z.extractall(root)
    cfg = json.loads((root / 'render.json').read_text(encoding='utf-8'))

    say('2/4 Memasang kebutuhan proyek')
    if cfg.get('apt'):
        run('sudo', 'apt-get', 'install', '-y', '-qq', *cfg['apt'])
    if cfg.get('pip'):
        run(sys.executable, '-m', 'pip', 'install', '-q', *cfg['pip'])

    say('3/4 Render')
    out = work / ('preview.mp4' if mode == 'preview' else 'final.mp4')
    env = dict(os.environ, MODE=mode, OUT=str(out), SRC=str(src), WORKERS=str(os.cpu_count() or 2))
    entry = cfg.get('entry', 'build.py')
    cmd = ['bash', entry] if entry.endswith('.sh') else [sys.executable, '-u', entry]
    run(*cmd, cwd=root, env=env)

    say('4/4 Memeriksa hasil')
    info = subprocess.check_output(['ffprobe', '-v', 'error', '-select_streams', 'v:0', '-show_entries',
        'stream=width,height:format=duration', '-of', 'csv=p=0', str(out)], text=True)
    print(info)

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
