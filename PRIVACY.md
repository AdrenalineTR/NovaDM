# NovaDM privacy notice for Windows and its browser extensions

This notice covers the Windows source in this repository and its companion extensions. It does not cover the Android APK.

## On your device

NovaDM keeps settings, download URLs, file names, paths, job status, history and its backup, module files and browser pairing information under the current user's local NovaDM application data directory (normally `%LOCALAPPDATA%\NovaDM`). Portable mode uses its own data directory. Downloads and conversion outputs go to the chosen destination. URLs may include sensitive query parameters. Avoid sharing job files, pairing codes or screenshots containing private links.

The extension can inspect HTTP and HTTPS pages for media controls. It uses local browser storage for preferences, pairing information and recent job and page references. It communicates with the local application through native messaging and the loopback interface. A download request passes the selected address and options to NovaDM.

## Network connections

Downloads and media extraction contact the selected site and can contact redirects, media servers and services used by that site. Those services can receive your IP address, request headers and requested URLs. Local file conversion runs on your device. The application does not operate a central download history or analytics service.

Startup, module installation and update checks may contact GitHub and its delivery infrastructure automatically to obtain metadata and tools including yt-dlp, FFmpeg and Deno. Opening the optional support link contacts Buy Me a Coffee. See [GitHub privacy](https://docs.github.com/en/site-policy/privacy-policies/github-general-privacy-statement) and [Buy Me a Coffee privacy](https://www.buymeacoffee.com/privacy-policy). Third-party services apply their own policies.

## Managing data

Remove jobs from the application, disconnect or remove the extension, and delete unwanted output files separately. Uninstalling may leave local settings and history. For a full local reset, exit NovaDM, back up anything needed and remove its data directory and extension storage. Check portable folders separately. For questions use [GitHub Issues](https://github.com/AdrenalineTR/NovaDM/issues) without posting sensitive information.
