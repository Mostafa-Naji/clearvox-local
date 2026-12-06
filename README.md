# ClearVox Local

Clean up speech in a short video and export an MP3, an MP4, or both. ClearVox filters the sound with FFmpeg and copies the original video stream into the output MP4.

**Python · FastAPI · FFmpeg · Local processing**

## Run locally

Install Python 3.12 and an FFmpeg build with FFprobe, AAC and libmp3lame on your PATH. The synthetic tests also use libx264.

```sh
python -m venv .venv
```

Activate the environment with `source .venv/bin/activate` on macOS or Linux, or `.venv\Scripts\Activate.ps1` in Windows PowerShell.

```sh
python -m pip install -r requirements.txt
python -m unittest -v
python server.py
```

Open [127.0.0.1:8050](http://127.0.0.1:8050), choose a trusted clip with an audio track, select a preset and confirm local processing. Choose **Both** to compare playback and download both files. The two formats are processed sequentially.

| Preset | Best for | Processing |
| --- | --- | --- |
| Auto Enhance | Everyday recordings | Click removal, denoising and loudness normalization |
| Voice Focus | Quiet dialogue | Speech-band EQ, compression and normalization |
| Strong Cleanup | Steady fans or rumble | Stronger filtering that may also soften ambience |

## Try it without a personal recording

Generate a synthetic clip with test bars and a tone. It exercises the export path. For judging voice quality, use your own speech sample.

```sh
ffmpeg -f lavfi -i testsrc2=size=320x240 -f lavfi -i sine=frequency=440:sample_rate=48000 -t 3 -c:v libx264 -c:a aac sample.mp4
```

[Tests](test_audio.py) check the encoded video stream hash before and after filtering, exercise all three presets and reject silent clips and invalid options.

## Design and limits

The [web server](server.py) accepts one job at a time on loopback. It streams the selected clip to a temporary directory. The [media engine](audio.py) probes the input, applies the selected filter chain and exports the result. Temporary files are removed as the request finishes. Downloaded copies remain on your device.

- Maximum input is 64 MiB and 90 seconds. Browser playback support varies. H.264 MP4 with AAC audio is the recommended input.
- The video track must be compatible with MP4. If remuxing fails, try audio-only export.
- This edition reuses the original ClearVox interface and presets. It omits the hosted service, admin dashboard, database, upload history and cloud credentials. Use it locally with trusted files.
