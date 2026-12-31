# Furniture

Both pieces were found, not made here, and are licensed under [CC Attribution 4.0](https://creativecommons.org/licenses/by/4.0/). Keep these credits with the game.

| Piece | Source | Author | Changed here |
| --- | --- | --- | --- |
| Scratching post | [Cat Scratching Post](https://sketchfab.com/3d-models/b635eeea2cdd4d22899dc6d3381c3f59) | nickbroad | placed on the floor |
| Rocking chair | [IKEA_poang-rocking-chair](https://sketchfab.com/3d-models/f74c8e97e8514d8fac6b4860272b1a76) | CGHUGGE | scaled to .605, rocked until the seat lies level, blue cushion, fewer triangles |

`make.py` turns the two downloaded `.glb` files into `build/props/*.fbx` and textures. `STRIPES_ONLY=props,level unreal/editor.sh --cat` imports them.
