# NovaDM

[English](README.md) · [Türkçe](README.tr.md)

## Windows 10 / 11 · 64-bit · 0.4.14

**[Download Windows installer (.exe)](https://github.com/AdrenalineTR/NovaDM/releases/download/v0.4.14/NovaDM-Setup-0.4.14-x64.exe)**

**[Download full Windows package (.zip)](https://github.com/AdrenalineTR/NovaDM/releases/download/v0.4.14/NovaDM-0.4.14-Windows-x64.zip)** · Installer, browser extensions and illustrated guides in seven languages

**[Pre-release](https://github.com/AdrenalineTR/NovaDM/releases/tag/v0.4.14) · Unsigned installer.** Windows may display an “Unknown publisher” warning. Automatic app updates are disabled. To update manually, right-click the NovaDM tray icon, select **Exit** and run the new installer. Keep extension 0.4.9 if already installed.

[Watch the 24-second demo](https://raw.githubusercontent.com/AdrenalineTR/NovaDM/main/docs/preview/demo.mp4) · [Matching source code](https://github.com/AdrenalineTR/NovaDM/tree/v0.4.14) · [Report bugs or suggest improvements](https://github.com/AdrenalineTR/NovaDM/issues)

<details>
<summary>Verify the installer’s SHA-256 checksum</summary>

Open PowerShell in the folder containing the downloaded installer and run

```powershell
Get-FileHash .\NovaDM-Setup-0.4.14-x64.exe -Algorithm SHA256
```

Expected value `c7b15ac9761ffaf78e4d0a5c3ba09814e5b787c7134d62632af80683311adb79`. If the values differ, do not run the installer. The checksum checks file integrity. It does not verify publisher identity.

[EXE and ZIP checksums](https://github.com/AdrenalineTR/NovaDM/releases/download/v0.4.14/SHA256SUMS.txt)
</details>

Video downloads retry up to twice after recognized temporary network or server errors. NovaDM waits 2 seconds before the first retry and 5 before the second, keeping the selected quality limit. Permanent or unrecognized errors stop the download immediately.

## NovaDM Mobile · Android 0.2.1 preview

**[Download the ad-free APK](https://raw.githubusercontent.com/AdrenalineTR/NovaDM/main/android/NovaDM-Android-0.2.1.apk)** · **[Illustrated installation and user guide](docs/android/en/README.md)** · [SHA-256](android/NovaDM-Android-0.2.1.apk.sha256)

For ARM64 phones running Android 10 or later. A new signing certificate means this installs alongside 0.2.0. The first media job downloads about 193 MB of tools.

Choose **File download**, **Video & audio** or **Media converter**. Choose a destination after converting a local file. Link downloads go to Download / NovaDM.

<details>
<summary>Show the media converter</summary>

![Media converter tab](docs/android/en/convert.svg)

</details>

## Windows features

**Free download manager and media converter for Windows 10 and 11 (64-bit)**

Track download progress and conversion status in real time. NovaDM can automatically convert media after a download finishes. You can also use FFmpeg to convert files on your computer or extract audio from a video.

**Available in 7 languages** · English, German, French, Spanish, Italian, Russian and Turkish.

## NovaDM screenshots

Download tracking and local file conversion in the 0.4.14 interface with sample data.

![Download speed, transfer progress and pause controls](docs/preview/en-home.png)

![Converting a local WebM file to MP4 with a resolution limit](docs/preview/en-convert.png)

## Illustrated setup guide · 0.4.14

The first launch requires internet access. Python is included.

**Settings → Language → Save**  
The app starts in the language selected during installation, and the extension follows your browser language. Menu labels may vary by version.

### 1. Run setup

**[NovaDM-Setup-0.4.14-x64.exe](https://github.com/AdrenalineTR/NovaDM/releases/download/v0.4.14/NovaDM-Setup-0.4.14-x64.exe)**

Exit NovaDM from the system tray. If you downloaded the ZIP, extract it first. Run the EXE. You can remove the USB drive after setup.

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

### 5. Updating NovaDM

Download the latest installer from the top of this page. In-app installation is disabled until a trusted publisher certificate is configured. FFmpeg and FFprobe use the pinned 8.1.1 build.

## Windows source and policies

[Source](NovaDM/) · [Build and test instructions](BUILD.md) · [Privacy notice](PRIVACY.md) · [Code signing policy](SIGNING.md)
