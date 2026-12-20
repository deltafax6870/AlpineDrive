# AlpineDrive

A Mercedes-Benz W124 300 E in a lakeside mountain pass, with studio studies and three portraits of Aemeath in her original outfit. Built in Blender 4.5 LTS and rendered in Cycles.

[![The 300 E on the alpine road at dusk](previews/W124_Alpine_Road_4K.jpg)](W124_Alpine_Road_4K.png)

[All previews](GALLERY.md) · [Alpine road scene](W124_Alpine_Road.blend) · [Full-size photo collection](W124_Photos.zip)

## Getting the files

The JPEG previews are ordinary Git files. Models, ZIP archives and large original images use [Git Large File Storage](https://git-lfs.com/). With Git LFS installed, run these commands from a clone to fetch the complete collection.

```sh
git lfs install --local
git lfs pull
```

The finished images include a studio front and rear view, the alpine road and three views of Aemeath in her original outfit.

## Scenes

| Blender file | What to look for |
| --- | --- |
| [W124 300 E](W124_300E.blend) | The first studio model |
| [W124 300 E II](W124_300E_II.blend) | Second modeling pass and studio lighting |
| [Alpine Road](W124_Alpine_Road.blend) | Lakeside pull-off, traffic, vegetation and distant mountains |
| [Aemeath](Aemeath_W124.blend) | Three character compositions with the original outfit |

[![Studio view of the second W124 pass](previews/W124_300E_II_4K.jpg)](W124_300E_II_4K.png)

| Lakeside | Portrait | Last light |
| --- | --- | --- |
| [![Lakeside](previews/Aemeath_01_Lakeside.jpg)](Aemeath_01_Lakeside.png) | [![Portrait](previews/Aemeath_02_Portrait.jpg)](Aemeath_02_Portrait.png) | [![Last light](previews/Aemeath_03_Last_Light.jpg)](Aemeath_03_Last_Light.png) |

## Working with the scenes

Use the scene selector to switch compositions. In the road scene, move the car with the W124 root empty. Its wheels and lights follow it. The landscape is a photographic set with linked vegetation.

The Python builders preserve the progression from the studio model to the road and the character scenes. Run them in a fresh background Blender process. The road builder takes a directory of environment assets. Recreating the character import requires a separately supplied Aemeath FBX and textures. You can open the finished Blender files directly.

## Sources

The environment uses [Asphalt 02](https://polyhaven.com/a/asphalt_02), [Gravel Road](https://polyhaven.com/a/gravel_road), [Rock Face 03](https://polyhaven.com/a/rock_face_03), [Fir Tree 01](https://polyhaven.com/a/fir_tree_01) and [Qwantani Sunset](https://polyhaven.com/a/qwantani_sunset_puresky) from Poly Haven.

## License and credits

[MIT](LICENSE) covers the original project contributions. See [third-party materials](THIRD_PARTY.md) for the character, third-party assets, branding and separate terms.
