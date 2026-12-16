"""Encode an Earth Studio image sequence or a stream of local RGB pictures."""

import os
import re
import shutil
import subprocess
import tempfile
from pathlib import Path


def encoder():
    binary = shutil.which("ffmpeg")
    if not binary:
        try:
            from imageio_ffmpeg import get_ffmpeg_exe

            binary = get_ffmpeg_exe()
        except (ImportError, RuntimeError):
            raise ValueError(
                "Install FFmpeg or run python -m pip install imageio-ffmpeg."
            ) from None
    return binary


def encode(source, path, fps, size=None):
    if path.suffix.lower() != ".mp4":
        raise ValueError("Choose a .mp4 output.")
    if path.exists():
        raise ValueError(f"Output already exists: {path}. Choose a new name.")
    path.parent.mkdir(parents=True, exist_ok=True)
    fmt = (
        ["-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{size[0]}x{size[1]}"]
        if size
        else ["-f", "image2pipe", "-c:v", "mjpeg"]
    )
    with tempfile.TemporaryDirectory(dir=path.parent) as tmp:
        stage = Path(tmp) / "video.mp4"
        cmd = [
            encoder(),
            "-hide_banner",
            "-loglevel",
            "error",
            "-xerror",
            *fmt,
            "-framerate",
            str(fps),
            "-i",
            "pipe:0",
            "-an",
            "-c:v",
            "libx264",
            "-crf",
            "17",
            "-preset",
            "veryfast",
            "-pix_fmt",
            "yuv420p",
            "-movflags",
            "+faststart",
            str(stage),
        ]
        with subprocess.Popen(cmd, stdin=subprocess.PIPE) as process:
            with process.stdin as stream:
                for block in source:
                    stream.write(block)
            if process.wait() or not stage.is_file() or stage.stat().st_size < 256:
                raise ValueError("Encoding failed. Check the frame files and FFmpeg output.")
        if path.exists():
            raise ValueError("The output appeared while encoding. Choose a new file.")
        os.replace(stage, path)


def sequence(folder, path, shot):
    if not folder.is_dir():
        raise ValueError("Select the folder with exported JPG frames.")
    files = {}
    prefix = None
    for image in folder.iterdir():
        if not image.is_file() or image.suffix.lower() not in (".jpg", ".jpeg"):
            continue
        parts = re.fullmatch(r"(.*?)([0-9]+)", image.stem)
        if not parts:
            raise ValueError(f"Expected numbered frames. Check {image.name}")
        stem, number = parts[1], int(parts[2])
        if prefix is None:
            prefix = stem
        if prefix != stem or number in files:
            raise ValueError("Mixed or duplicate frames. Use a folder with one image sequence.")
        files[number] = image
    ids = sorted(files)
    if len(ids) != shot.frames or ids[-1] - ids[0] != len(ids) - 1:
        raise ValueError(f"Expected {shot.frames} consecutive JPEG frames. Found {len(ids)}.")
    encode((files[n].read_bytes() for n in ids), path, shot.fps)


def verify(path, shot, size):
    """Verify decoded frame count, frame rate and dimensions, without altering footage."""
    if not path.is_file() or path.suffix.lower() != ".mp4":
        raise ValueError("Supply a downloaded .mp4 file.")
    cmd = [
        encoder(),
        "-hide_banner",
        "-nostdin",
        "-xerror",
        "-i",
        str(path.resolve()),
        "-map",
        "0:v:0",
        "-an",
        "-f",
        "null",
        "-",
    ]
    result = subprocess.run(cmd, capture_output=True, text=True, errors="replace")
    video = next((line for line in result.stderr.splitlines() if "Video:" in line), "")
    rate = re.search(r"([0-9.]+) fps", video)
    counts = re.findall(r"frame=\s*(\d+)", result.stderr)
    if (
        result.returncode
        or not counts
        or int(counts[-1]) != shot.frames
        or not rate
        or abs(float(rate[1]) - shot.fps) > 0.01
        or f" {size[0]}x{size[1]}" not in video
    ):
        raise ValueError(
            f"Expected {size[0]}x{size[1]} at {shot.fps} fps, {shot.frames} frames. "
            f"Got {video.strip()} and {counts[-1] if counts else 'unknown'} frames."
        )
    print(f"Verified {shot.frames} frames at {shot.fps} fps, {size[0]}x{size[1]}.")
