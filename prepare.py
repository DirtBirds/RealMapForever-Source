"""Prepare editable RealMap Forever 1.1.1, 1.1.0 and 1.0.0 sources from the two original downloads.
Copyright 2026 Psyli and contributors. GPL-3.0-or-later. See LICENSE.
"""
import argparse
import hashlib
import json
from pathlib import Path
import re
import shutil
import sys
import tempfile
from zipfile import ZipFile

ORIGINAL_PLAYER = "ecfe660ee5f318469285d463d83b38981a638b31c19c5a17e4b5785a6c2c302b"
PREVIOUS_PLAYER = "bc7c7f49a5da3e34ffef113c4bf59ada30a48269bb7575f83237b5fe29cd8f16"
CURRENT_PLAYER = "e632c54cfb502c203337322d0ceaf538a03d4251ed6220aea4cf6961e46ef77d"
REVISION = "c7a1e42db753db84758ac6df96cfd6ae036e9259"
HERE = Path(__file__).resolve().parent
VENDOR = b"RealMapForeverPathData"
ORIGINAL = b"ShortestPathForeverPathData"
UPSTREAM = {'Data/Portals.lua': '1a9e022274b7e99d66e9e0e6c1beec6b515a2cb0d945dcaab32eb67bd8b5f0bf',
 'Data/RoadCells.lua': '3e843e30463261538106f430ae7b7906b3bf515a5a54833ed196254350d5f72c',
 'Data/RoadEdges.lua': 'f87a2dae6398decf10700390e70eae7c2ec03299120e7f83f598d4a109c79be4',
 'Data/Routes.lua': '49533a1ea7936068b481df0a2fa8947817abd6f8db1b3ab9dfdc7df827994085',
 'Data/Transports.lua': '0c8d8c4479190898d5f0b0552c76f802c548f403cba3e3d9f77bed4250503ea1',
 'LICENSE': '3972dc9744f6499f0f9b2dbf76696f2ae7ad8af9b23dde66d6af86c9dfb36986',
 'Routing/Path.lua': 'db3a850d6d1f4edc3378c81a1734c5d22ea435d2cdd9441ff2a0a40ef2b52ca7',
 'Routing/PathCeiling.lua': '6e8cfc0092b21b6ddae014129f9d2b2b2e3f2b059552b760b926fb086efe395c',
 'Routing/PathGrid.lua': '6f39fe7cb80fc26d3bf9796640c5c402eed66a4cffb76a69cc9e9c8bedab205a',
 'Routing/PathJobs.lua': 'e4d816c37fcc8a1f54cea6c105c6df763dc4418ad8283a101d71d03219ab3cc8',
 'THIRD_PARTY.md': 'c60304801c8ed43d6fc5ba073b85f61dac391e15e5ea3ade3fb8045d5d5ebf26',
 'tools/forever_tools/fsio.py': 'a6af0c5ce14823f67f00553dde5c3c014be596e2e4e0b12aaa902349c173e41c',
 'tools/pack_nav.py': '6889a717d16865005702abd36281abd1e0168b466b2de8c985dd6cc2d56835ec',
 'tools/pack_nav_clearance.py': '27c2260690b2b4ba3ef1b588d30f89f90641dc9a787bb99abd795d7fad60a86a'}
MAPPINGS = {'Data/Portals.lua': 'RealMapForever/Data/SPF-Portals.lua',
 'Data/RoadCells.lua': 'RealMapForever_Navigation/RoadCells.lua',
 'Data/RoadEdges.lua': 'RealMapForever_Navigation/RoadEdges.lua',
 'Data/Routes.lua': 'RealMapForever/Data/SPF-Routes.lua',
 'Data/Transports.lua': 'RealMapForever/Data/SPF-Transports.lua',
 'LICENSE': 'RealMapForever/Licenses/ShortestPathForever-GPL.txt',
 'Routing/Path.lua': 'RealMapForever/Vendor/Path.lua',
 'Routing/PathCeiling.lua': 'RealMapForever/Vendor/PathCeiling.lua',
 'Routing/PathGrid.lua': 'RealMapForever/Vendor/PathGrid.lua',
 'Routing/PathJobs.lua': 'RealMapForever/Vendor/PathJobs.lua',
 'THIRD_PARTY.md': 'RealMapForever/Licenses/ShortestPathForever-Inputs.txt'}


def write(path, data):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(data)


def legacy(cave):
    rows = cave.split('ns.MapCaveMinimap = {')[1].split('\n}')[0].strip().splitlines()
    table = []
    for i, row in enumerate(rows, 1):
        start, parts = row.split('--')[0].strip().strip('{} ').split('{')
        table.append(['WMO', 'MapCaveMinimap', str(i), start.split(',')[0].strip()])
        parts = [p.strip() for p in parts.strip().rstrip('}, ').split(',')]
        if len(parts) % 7:
            raise ValueError('Unexpected cave layout')
        for j in range(0, len(parts), 7):
            if parts[j].isdigit():
                table.append(['WMO_TILE', 'MapCaveMinimap', str(i), parts[j],
                              format(float(parts[j+1]), '.14g'), format(float(parts[j+2]), '.14g')])
    return table


def prepare(player, upstream, directory):
    with player.open("rb") as stream:
        digest = hashlib.file_digest(stream, "sha256").hexdigest()
    if digest not in (CURRENT_PLAYER, PREVIOUS_PLAYER, ORIGINAL_PLAYER):
        raise ValueError("Use the unchanged 1.1.1, 1.1.0 or 1.0.0 ZIP from RealMap Forever on CurseForge.")
    if directory == HERE or directory.is_relative_to(HERE):
        raise ValueError("Choose a fresh working directory outside this source folder.")
    directory.mkdir(parents=True, exist_ok=False)
    source = directory / 'Source'
    shutil.copytree(HERE / 'Source', source)
    # Keep the original recipe intact for legacy ZIPs. Only the archive name changes.
    if digest != ORIGINAL_PLAYER:
        recipe = source / 'rebuild.py'
        data = recipe.read_bytes()
        if data.count(b'RealMapForever-1.0.0.zip') != 1:
            raise ValueError('Unexpected build recipe')
        filename = b'RealMapForever-1.1.1.zip' if digest == CURRENT_PLAYER else b'RealMapForever-1.1.0.zip'
        recipe.write_bytes(data.replace(b'RealMapForever-1.0.0.zip', filename))
    vendor = source / 'upstream'
    with ZipFile(upstream) as z:
        for name, digest in UPSTREAM.items():
            data = z.read('shortest-path-forever-' + REVISION + '/' + name)
            if hashlib.sha256(data).hexdigest() != digest:
                raise ValueError('Unexpected upstream input ' + name)
            write(vendor / name, data)

    # Use the unmodified public decoder. Only the checked files above are imported.
    sys.path.insert(0, str(vendor / 'tools'))
    import pack_nav
    mappings = dict(MAPPINGS)
    with tempfile.TemporaryDirectory(dir=directory) as scratch, ZipFile(player) as z:
        temp = Path(scratch)
        for entry in z.namelist():
            if not entry.endswith(('.lua', '.toc', '.xml', '.txt', '.md')):
                continue
            data = z.read(entry)
            write(directory / entry, data)
            if re.fullmatch(r'RealMapForever_Navigation/Nav\d+(?:_\d+)?\.lua', entry):
                name = entry.split('/')[-1]
                mappings['Nav/' + name] = entry
                # Retain notices in the actual addon. Normalize only the decoder's work copy.
                write(temp / name, data.split(b'\n', 2)[2].replace(VENDOR, ORIGINAL))
        caves = json.loads((source / 'caves.json').read_bytes())
        caves['legacy'] = legacy(z.read('RealMapForever/Data/OpenMap-CaveMinimap.lua').decode())
        write(source / 'caves.json', (json.dumps(caves, separators=(',', ':')) + '\n').encode())
        for key in (0, 1, 2991):
            name = 'Nav' + str(key) + '.lua'
            header, fields, _, _ = pack_nav.read_packed(temp / name, key)
            # Empty placeholders are filled with the edited values during packing.
            header = re.sub(r'(?m)^\tcounts = .*$', lambda line: re.sub(r'\d+', '0', line[0]), header)
            write(vendor / 'Nav' / name, header.encode())
            for field, values in fields.items():
                text = json.dumps(dict(sorted(values.items())), indent=1) + '\n'
                write(source / 'fields' / str(key) / (field + '.json'), text.encode())
    manifest = {'revision': REVISION, 'outputs': dict(sorted(mappings.items()))}
    write(source / 'navigation.json', json.dumps(manifest, indent=2).encode())
    print('Ready for editing:', directory)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('player', type=Path)
    parser.add_argument('upstream', type=Path)
    parser.add_argument('directory', type=Path)
    args = parser.parse_args()
    prepare(args.player, args.upstream, args.directory.resolve())

