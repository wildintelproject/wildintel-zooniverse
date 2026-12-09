# Camtrap DP examples

Small synthetic packages to try *Upload images → Camtrap DP package*. Not real field data: the images are placeholders.
Each one is here as a **folder** (use *Local folder*) and as a **zip** in `zips/` (use *Remote address*).

| Example | What it is | What you should see |
|---|---|---|
| `basic` | 2 deployments, 5 images | 1 image marked as not public, left out unless you tick the box |
| `sequences` | 1 deployment, 20 images in 3 bursts; a person in the middle one, said by an event | with the default filters, 3 sequences, 4 images removed and 10 uploaded. Its zip has everything inside one folder |
| `all-private` | 1 deployment, 4 images, all marked as not public | nothing to upload until you tick the box |
| `missing-image` | 1 deployment, 3 images; one file is not in the package | a warning that one image will fail |
| `gzipped-tables` | 2 deployments, 6 images; the tables are `.csv.gz`, as Trapper exports them | they are read as they are |
| `with-video` | 1 deployment, 3 images and a video | the video is left out |

All of them pass the Camtrap DP validation (which needs internet, to fetch the schemas).

## Trying a zip as a remote address

Serve this folder from your computer and give the app the address of a zip:

```bash
cd examples/camtrapdp
python3 -m http.server 8000
# then: http://localhost:8000/zips/basic.zip
```

## Regenerating them

```bash
uv run python tools/examples/camtrapdp.py
```

Needs ImageMagick (`magick`) and ffmpeg.
