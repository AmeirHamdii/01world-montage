# Install on Windows

1. Install Python 3.10 or newer from python.org. Tick "Add python.exe to PATH".
2. Download the project folder (zip) and unzip it, for example to `C:\01world-montage`.
3. Open PowerShell in that folder and run:
   `powershell -ExecutionPolicy Bypass -File install.ps1`
   It finds Python, creates `.venv`, installs everything, writes `01world-montage.cmd` and runs `doctor`. If a step fails it stops and says which one.
4. Check: `.\01world-montage.cmd doctor` then `.\01world-montage.cmd --help`.
5. Every command with all its flags: [COMMANDS.md](COMMANDS.md).

Notes
- ffmpeg is bundled. Arabic letter joining works out of the box on Windows (Pillow wheels include raqm).
- Optional 3D scenes need Blender (free): `.\01world-montage.cmd blender --help`.
- Use quotes around paths with spaces. Arabic text in PowerShell: pass it in quotes, UTF-8.
- Honest status: the installer was written carefully but has not been run on a real Windows machine yet. If any step fails, send the red FAILED line.
