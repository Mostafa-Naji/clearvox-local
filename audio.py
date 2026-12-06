"""Local edition of the ClearVox preset engine."""
import json
import math
import subprocess
from pathlib import Path

PRESETS: dict[str, dict[str, str]] = {
    "auto": {
        "name": "Auto Enhance",
        "description": "Balanced cleanup for wind, hiss, low volume and everyday background noise.",
        "filter": (
            "highpass=f=75:poles=2,"
            "lowpass=f=16500:poles=2,"
            "adeclick=w=20:o=75:a=2,"
            "afftdn=nr=14:nf=-48:tn=1:gs=8,"
            "acompressor=threshold=-20dB:ratio=2.2:attack=20:release=250:makeup=2dB,"
            "speechnorm=e=3:c=2.5:r=0.0008:f=0.0008:l=1,"
            "loudnorm=I=-16:LRA=8:TP=-1.5,"
            "alimiter=limit=0.95"
        ),
    },
    "voice": {
        "name": "Voice Focus",
        "description": "Prioritizes speech clarity and lifts quiet voices.",
        "filter": (
            "highpass=f=90:poles=2,"
            "lowpass=f=14500:poles=2,"
            "afftdn=nr=18:nf=-46:tn=1:gs=12,"
            "equalizer=f=180:t=q:w=1.1:g=-2,"
            "equalizer=f=2800:t=q:w=1.0:g=2.2,"
            "equalizer=f=5200:t=q:w=1.2:g=1.2,"
            "acompressor=threshold=-23dB:ratio=3:attack=12:release=220:makeup=3dB,"
            "speechnorm=e=4:c=3:r=0.001:f=0.001:l=1,"
            "loudnorm=I=-15:LRA=6:TP=-1.5,"
            "alimiter=limit=0.94"
        ),
    },
    "strong": {
        "name": "Strong Noise Removal",
        "description": "Stronger cleanup for wind, fans and difficult recordings; may soften ambience.",
        "filter": (
            "highpass=f=105:poles=2,"
            "lowpass=f=13500:poles=2,"
            "adeclick=w=25:o=80:a=2,"
            "afftdn=nr=24:nf=-43:tn=1:gs=18,"
            "acompressor=threshold=-24dB:ratio=3.4:attack=10:release=240:makeup=3dB,"
            "speechnorm=e=4.5:c=3.2:r=0.001:f=0.001:l=1,"
            "loudnorm=I=-15:LRA=5:TP=-1.5,"
            "alimiter=limit=0.93"
        ),
    },
}


def run(command: list[str], timeout: int = 900) -> subprocess.CompletedProcess[str]:
    return subprocess.run(
        command,
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
        text=True,
        timeout=timeout,
        check=True,
    )


def probe_media(path: Path) -> dict:
    result = run(
        [
            "ffprobe", "-protocol_whitelist", "file,pipe", "-format_whitelist", "mov,matroska,webm,avi",
            "-v",
            "error",
            "-print_format",
            "json",
            "-show_format",
            "-show_streams",
            str(path),
        ],
        timeout=60,
    )
    data = json.loads(result.stdout)
    streams = data.get("streams", [])
    video = next((s for s in streams if s.get("codec_type") == "video"), None)
    audio = next((s for s in streams if s.get("codec_type") == "audio"), None)
    if not video:
        raise ValueError("The selected file does not contain a video stream.")
    if not audio:
        raise ValueError("The selected video does not contain an audio stream.")
    duration = float(data.get("format", {}).get("duration") or video.get("duration") or 0)
    if not math.isfinite(duration) or duration <= 0:
        raise ValueError("The video duration could not be read.")
    return {
        "duration": duration,
        "width": int(video.get("width") or 0) or None,
        "height": int(video.get("height") or 0) or None,
        "video_codec": video.get("codec_name"),
        "audio_codec": audio.get("codec_name"),
        "format_name": data.get("format", {}).get("format_name"),
    }


def enhance(source: Path, preset: str, output: str) -> Path:
    """Write a new file inside the caller's per-request temporary directory."""
    if preset not in PRESETS or output not in ('video', 'audio'):
        raise ValueError('Choose a valid preset and output.')
    if probe_media(source)['duration'] > 90:
        raise ValueError('Select a clip up to 90 seconds.')
    target = source.parent / ('clean.mp4' if output == 'video' else 'clean.mp3')
    command = [
        'ffmpeg', '-nostdin', '-v', 'error', '-n',
        '-protocol_whitelist', 'file,pipe', '-format_whitelist', 'mov,matroska,webm,avi',
        '-i', str(source), '-map_metadata', '-1', '-map_chapters', '-1',
    ]
    if output == 'video':
        command += ['-map', '0:v:0', '-c:v', 'copy', '-movflags', '+faststart']
    command += [
        '-map', '0:a:0', '-af', PRESETS[preset]['filter'], '-ar', '48000',
        '-ac', '2', '-c:a', 'aac' if output == 'video' else 'libmp3lame',
        '-b:a', '192k', '-t', '90', str(target),
    ]
    run(command, timeout=180)
    return target
