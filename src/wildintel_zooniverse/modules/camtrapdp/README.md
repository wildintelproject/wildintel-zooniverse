# camtrapdp

[Camtrap DP](https://camtrap-dp.tdwg.org/) packages as a source of images to upload: from a folder of this computer, or
from the address of a zip with the whole package, which is downloaded once and kept.

`CamtrapService`:

- `inspect`: validates the package with frictionless and says what it holds.
- `media_license`: the licence it gives its media.
- `selections_stream`: what the upload criteria keep of each chosen deployment, with the same sampling as Trapper's (`shared/sampling.py`).
- `preview_stream`: the counts of the same.

A package is content from outside: nothing of it is read from beyond its folder, and the original is never changed.
