# Build NovaDM for Windows x64

Use a clean checkout on Ubuntu 24.04 x64 with Python 3.12 in a virtual environment, Node.js 22, Chrome, curl, unzip, dpkg-deb, FFmpeg and standard shell utilities. Run from the repository root.

```bash
python3 -m pip install ziglang==0.14.1 playwright==1.55.0 pillow==11.3.0
npm install --ignore-scripts --no-save jsdom@24.1.3
export CHROME_BIN=/usr/bin/google-chrome
mkdir -p /tmp/nd
python3 extensions/build_extensions.py
python3 -m unittest discover -s tests -v
python3 tests/test_languages_ui.py
bash installer/build.sh
(cd dist && sha256sum -c SHA256SUMS.txt)
```

The build verifies the downloaded CPython embedded runtime and NSIS packages against pinned SHA-256 values. Zig compiles both launchers from installer/start.c. NSIS produces an unsigned setup under dist. The extension build uses the public Chromium key and does not create a privately signed Yandex CRX. Use the unpacked Chromium directory for compatible browsers. This workflow builds Windows only and does not publish downloads.

Windows-only checks are skipped on Linux. To include the offline FFmpeg installer test set FFZIP to the local path of ffmpeg-8.1.1-essentials_build.zip from GyanD/codexffmpeg release 8.1.1. The test validates its digest before extraction. Test the installer in a clean Windows environment before distributing it.

See [privacy](PRIVACY.md) and [signing policy](SIGNING.md).
