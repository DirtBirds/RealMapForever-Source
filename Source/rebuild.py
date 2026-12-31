"""Build the RealMap Forever native 1.0.0 offline in an empty directory.
Copyright 2026 Psyli and contributors. GPL-3.0-or-later. See ../RealMapForever/LICENSE.txt in the source distribution.
"""
import argparse
import importlib.util
import json
from pathlib import Path
import shutil
import subprocess
import sys
import struct
import zipfile

SOURCE = Path(__file__).resolve().parent


def read(name):
    return json.loads((SOURCE / name).read_bytes())


def write(path, data):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(data)


def navigation(work):
    upstream = work / 'upstream'
    shutil.copytree(SOURCE / 'upstream', upstream)
    sys.path.insert(0, str(upstream / 'tools'))
    import pack_nav
    from navigation_patches import patch_grid, patch_jobs, patch_path

    info = read('navigation.json')
    fields = {}
    bases = sorted((upstream / 'Nav').glob('Nav*.lua'))
    for base in bases:
        key = pack_nav.nav_map_id(base)
        fields[key] = {}
        for field in pack_nav.FIELDS:
            values = read(f'fields/{key}/{field}.json')
            fields[key][field] = {int(k): v for k, v in values.items()}
    pack_nav.write_bundle(upstream, bases, extra=fields)
    header = (f"-- Vendored from Shortest Path Forever, {info['revision']}. GPL-3.0-or-later.\n"
              "-- Modified 2026-12-03: isolate terrain data in RealMapForeverPathData.\n")
    patches = {'Routing/PathGrid.lua': patch_grid, 'Routing/PathJobs.lua': patch_jobs,
               'Routing/Path.lua': patch_path}
    outputs = dict(info['outputs'])
    # A modified map can span a different number of parts.
    outputs = {n: dest for n, dest in outputs.items() if not n.startswith('Nav/')}
    for part in (upstream / 'Nav').glob('Nav*.lua'):
        outputs['Nav/' + part.name] = 'RealMapForever_Navigation/' + part.name
    for name, dest in outputs.items():
        text = (upstream / name).read_bytes().decode('utf8')
        text = text.replace('ShortestPathForeverPathData', 'RealMapForeverPathData')
        if name in patches:
            text = patches[name](text)
        if name.startswith(('Routing/', 'Nav/')):
            text = header + text
        write(work / dest, text.encode('utf8'))


def background(data):
    """Average 2x2 pixels in the generated full-size decorative background."""
    import numpy as np
    w, h, bits = struct.unpack_from('<HHB', data, 12)
    if data[:3] != b'\0\0\2' or bits != 32 or w != 1024 or h not in (512, 1024):
        raise ValueError('Unexpected generated background')
    header = bytearray(data[:18])
    struct.pack_into('<HH', header, 12, w // 2, h // 2)
    px = np.frombuffer(data, offset=18, dtype=np.uint8).reshape(h // 2, 2, w // 2, 2, 4)
    return header + ((px.sum(axis=(1, 3), dtype=np.uint16) + 2) // 4).astype(np.uint8).tobytes()


def art(work):
    media = work / 'RealMapForever/Media'
    media.mkdir(parents=True)

    def run(script):
        subprocess.run([sys.executable, '-B', '-X', 'utf8', str(work / 'tools' / script)],
                       cwd=work, check=True)

    for name in ('floor-plans', 'icons', 'guard-flag', 'quest-area', 'quest-icons', 'objective-star', 'hover', 'rim'):
        run('build-' + name + '.py')
    mask = b''.join(bytes(row) for row in read('water.json'))
    subprocess.run(['node', str(work / 'tools/build-underbelly.cjs'),
                    str(media / 'FloorPlans/UnderbellyChannels.tga')], input=mask, check=True)
    spec = importlib.util.spec_from_file_location('masks', work / 'tools/build-world-masks.py')
    masks = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(masks)
    for name, data in masks.generated().items():
        if name in ('RealMapForever/Media/Coast/Water.tga', 'RealMapForever/Media/Coast/Paper.tga'):
            data = background(data)
        write(work / name, data)
    cave = read('caves.json')
    audit = work
    write(audit / 'physical-tiles.json', json.dumps(cave['tiles']).encode())
    write(audit / 'geometry-comparison.json', json.dumps(dict(caves=cave['caves'])).encode())
    write(audit / 'inventory.tsv', ''.join('\t'.join(r) + '\n' for r in cave['legacy']).encode())
    run('build-forever-caves.py')


def package(work):
    # Only the three runtime folders belong in the addon. Exclude working
    # files, preview sheets, source documents and independent 4K content.
    folders = ('RealMapForever', 'RealMapForever_Navigation', 'RealMapForever_Diagnostics')
    archive = work / 'RealMapForever-1.0.0.zip'
    with zipfile.ZipFile(archive, 'x') as z:
        for folder in folders:
            for path in sorted((work / folder).rglob('*'), key=lambda p: tuple(s.casefold() for s in p.parts)):
                if not path.is_file():
                    continue
                if path.is_symlink() or path.suffix.lower() not in ('.lua', '.xml', '.toc', '.txt', '.md', '.tga', '.blp'):
                    raise ValueError('Unexpected runtime file ' + str(path))
                name = path.relative_to(work).as_posix()
                entry = zipfile.ZipInfo(name, (2026, 12, 27, 0, 0, 0))
                entry.create_system, entry.external_attr = 3, 0o100644 << 16
                z.writestr(entry, path.read_bytes(), zipfile.ZIP_DEFLATED, 9)
    print('Player ZIP', archive)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('destination', type=Path, help='New output directory outside the source folder')
    parser.add_argument('--only', choices=['art','navigation'])
    args = parser.parse_args()
    output = args.destination.resolve()
    if output.is_relative_to(SOURCE.parent):
        parser.error('Choose a new path outside the extracted distribution')
    output.mkdir(parents=True, exist_ok=False)
    shutil.copytree(SOURCE / 'tools', output / 'tools')
    sys.path.insert(0, str(output / 'tools'))
    if not args.only:
        for folder in ('RealMapForever', 'RealMapForever_Navigation', 'RealMapForever_Diagnostics'):
            supplied = SOURCE.parent / folder
            for p in supplied.rglob('*'):
                if p.is_symlink() or not p.resolve().is_relative_to(supplied):
                    raise ValueError('Unexpected source path ' + str(p))
                if p.is_file() and p.suffix.lower() in ('.lua', '.toc', '.xml', '.txt', '.md'):
                    write(output / p.relative_to(SOURCE.parent), p.read_bytes())
    if args.only != 'art':
        navigation(output)
    if args.only != 'navigation':
        art(output)
    if not args.only:
        package(output)
    print('Generated components under', output)
