# RealMap Forever 1.1.1 · Native map source

These are the build inputs for the [CurseForge release for WoW Forever 1.60.1](https://www.curseforge.com/wow/addons/realmap-forever/files/all). Players only need the addon ZIP. Keep this directory outside the game.

## Get the editable sources

1. Download the original **RealMapForever-1.1.1.zip** from the release above. It supplies the editable Lua, bindings, TOCs, notices and packaged navigation fields.
2. Download the [Shortest Path Forever source ZIP at the exact revision](https://github.com/cjber/shortest-path-forever/archive/c7a1e42db753db84758ac6df96cfd6ae036e9259.zip). Save it as **upstream.zip**. The public revision contains the original routing, packing and terrain generation sources, including the road tools and upstream notices.
3. Extract this repository into a working directory. Put the two unopened ZIPs one directory above it. Read the scripts, then run the following from the directory containing prepare.py. Choose unused output paths.

```powershell
python -I -B -X utf8 prepare.py ../RealMapForever-1.1.1.zip ../upstream.zip ../editable
```

The script checks the release ZIP and every upstream file it reads. It uses the public unpacker to restore all 18 editable terrain fields, restores the original cave inventory from the included Lua and assembles a working tree. The inputs are supplied in parts to avoid a second copy of the addon and its terrain.

## Rebuild

Use Python 3.13.5, NumPy 2.3.1, Pillow 11.3.0, Node.js and the Windows fonts referenced by the drawing scripts. No game installation or 4K artwork is required. After preparation these commands work offline.

```powershell
python -I -B -X utf8 ../editable/Source/rebuild.py ../built
Get-FileHash -Algorithm SHA256 ../built/RealMapForever-1.1.1.zip
```

The reference player ZIP is 30,243,695 bytes. Its SHA-256 is `e632c54cfb502c203337322d0ceaf538a03d4251ed6220aea4cf6961e46ef77d`. Fonts, library versions and line endings can affect exact output.

Edit Lua in the three addon folders directly for ordinary changes. Regeneration replaces the navigation files mapped in Source/navigation.json, the cave and mask tables and generated images. Edit Source/fields, Source/upstream and Source/tools/navigation_patches.py for routing changes. Edit Source/caves.json, Source/water.json and the drawing scripts and layout in Source/tools for graphics. Use a fresh output path each time. The upstream terrain baker documentation describes separate requirements for a new survey.

## Rebuilding 1.1.0

For [1.1.0 on CurseForge](https://www.curseforge.com/wow/addons/realmap-forever/files/10786649), use RealMapForever-1.1.0.zip in the preparation and verification commands with fresh directories. The reference SHA-256 is `bc7c7f49a5da3e34ffef113c4bf59ada30a48269bb7575f83237b5fe29cd8f16`.

## Rebuilding 1.0.0

The same commands also work with the [original 1.0.0 release](https://www.curseforge.com/wow/addons/realmap-forever/files/10713284). Substitute RealMapForever-1.0.0.zip in both commands and use fresh directories. The reference SHA-256 for 1.0.0 is `ecfe660ee5f318469285d463d83b38981a638b31c19c5a17e4b5785a6c2c302b`.

## License and credits

Copyright 2026 Psyli and the respective contributors. Combined code under [GNU GPL version 3](LICENSE). See RealMapForever/SOURCES.txt and RealMapForever/Licenses in the player download for the complete notices. Shortest Path Forever by Cillian Berragan and contributors, revision `c7a1e42db753db84758ac6df96cfd6ae036e9259`, includes credited Polestar contributions. RealMap modifies the routing code and data namespace. The source preparation and build layout were streamlined on 31 December 2026. Original game artwork belongs to Blizzard Entertainment.
