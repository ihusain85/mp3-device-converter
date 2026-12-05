# MP3 Device Converter

A small Windows app that converts audio or video files into MP3s that play on
old button phones (Symphony, GDL, Nokia and similar), basic MP3 players and
Bluetooth MP3 players.

Old devices are picky: they dislike big cover art, long or non-English file
names, and unusual MP3 headers. This app uses safe settings for them.

## Features

- Device presets: button phone (safest), button phone (small files),
  MP3 / Bluetooth player, high quality
- Plain constant-bitrate MP3 with ID3v2.3 and ID3v1 tags for maximum compatibility
- Optional simple file names (short, English letters only)
- Optional cover art removal
- Batch conversion with progress and a log
- Optional links via `yt-dlp` (see the legal note below)

## Download and run (Windows)

1. Download the latest zip from the **Releases** page.
2. Unzip it and run `MP3DeviceConverter.exe`. `ffmpeg.exe` is included in the zip.
3. Add files, pick your device, press **Convert to MP3**.
4. Copy the MP3 files from the output folder to your phone or player.

To convert from links, also download `yt-dlp.exe` from
<https://github.com/yt-dlp/yt-dlp/releases> and put it in the same folder as the app.

## Run from source

```
python mp3_device_converter.py
```

Requires Python 3.9+ (with Tkinter, included in the Windows installer) and
`ffmpeg.exe` on your PATH or next to the script.

## Build the .exe yourself

```
pip install -r requirements-dev.txt
pyinstaller --onefile --windowed --name MP3DeviceConverter mp3_device_converter.py
```

Or just run `build_exe.bat`. Pushing a tag such as `v1.0.0` makes GitHub Actions
build the release zip automatically.

## Tests

```
pip install -r requirements-dev.txt
pytest
```

## Legal note

Downloading from YouTube and similar sites may violate their terms of service
and copyright law. Only use links for content you own, that is licensed for
download (for example Creative Commons), or that you have permission to copy.
The authors are not responsible for misuse. Converting files you already have
is unaffected.

## License

MIT, see [LICENSE](LICENSE). The release zip bundles an FFmpeg build, which has
its own license: <https://ffmpeg.org/legal.html>.
