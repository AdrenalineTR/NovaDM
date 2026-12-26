# NovaDM

[English](README.md) · [Türkçe](README.tr.md)

## NovaDM Mobile · Android 0.2.1 preview

**[Download the ad-free APK](https://raw.githubusercontent.com/AdrenalineTR/NovaDM/main/android/NovaDM-Android-0.2.1.apk)** · **[Illustrated installation and user guide](docs/android/en/README.md)** · [SHA-256](android/NovaDM-Android-0.2.1.apk.sha256)

For ARM64 phones running Android 10 or later. A new signing certificate means this installs alongside 0.2.0. The first media job downloads about 193 MB of tools.

Choose **File download**, **Video & audio** or **Media converter**. Choose a destination after converting a local file. Link downloads go to Download / NovaDM.

<details>
<summary>Show the media converter</summary>

![Media converter tab](docs/android/en/convert.svg)

</details>

## Windows

**Free download manager and media converter for Windows 10 and 11 (64-bit)**

Track download progress and conversion status in real time. NovaDM can automatically convert media after a download finishes. You can also use FFmpeg to convert files on your computer or extract audio from a video.

**Available in 7 languages** · English, German, French, Spanish, Italian, Russian and Turkish.

[Check for published releases](https://github.com/AdrenalineTR/NovaDM/releases)

## Illustrated setup guide · 0.4.0

The first launch requires internet access. Python is included.

**Settings → Language → Save**  
The app follows Windows, and the extension follows your browser language. Menu labels may vary by version.

### 1. Run setup

**NovaDM-Setup-0.4.0-x64.exe**

Quit NovaDM using its power button. Extract the ZIP and run the EXE. You can remove the USB drive after setup.

![Run setup](docs/en/setup.svg)

### 2. Modules

**Install / update**

Wait for the tools to download. For any missing tool, use the button next to it.

![Modules](docs/en/tools.svg)

### 3. Add NovaDM to Chrome

**chrome://extensions/ → Developer mode → Load unpacked**

Paste the path below into the folder picker. Select the installed chromium folder. Refresh open media tabs.

`%LOCALAPPDATA%\Programs\NovaDM\Uzantilar`

![Add NovaDM to Chrome](docs/en/chrome.svg)

### 4. Extensions

**Open app and connect / Connect with code**

Connect from the NovaDM icon in Chrome. If prompted, copy the pairing code from the app into the extension. Keep it private.

![Extensions](docs/en/pair.svg)

### 5. Modules · NovaDM

**Check → Install**

When an update is ready, pause downloads and confirm installation. Reload the extension in Chrome if it changed.

![Modules · NovaDM](docs/en/update.svg)

