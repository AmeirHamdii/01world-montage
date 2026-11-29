# Getting started

**English** · [العربية](getting-started.ar.md)

1. Install. Linux/macOS: `./install.sh`. Windows: `powershell -ExecutionPolicy Bypass -File install.ps1`. Python 3.9+ is the only requirement; ffmpeg is bundled.
2. Check: `01world-montage doctor` (green checks mean ready; it tells you how to fix anything red).
3. Easiest start: `01world-montage ui` opens the editor in your browser. Pick a video, press Render.
4. One command: `01world-montage reel raw.mp4 --transcript "exact words" --hook "Title" --cta "Follow us"`.
5. Idea to video: `01world-montage agent "your idea"` (add an LLM with `O1M_LLM_URL`, `O1M_LLM_KEY`, `O1M_LLM_MODEL`, optional).
6. Full control: `01world-montage params` lists every parameter. Put the ones you want in a project file (`examples/project.yaml`) and run `reel raw.mp4 --config project.yaml`. Same names work in `brand.yaml` (looks), the editor and MCP.
7. Use from Claude, ChatGPT, Gemini or any MCP client: see [mcp.md](mcp.md).

Defaults are safe: standard quality, balanced pacing, punchy zoom, mixed transitions, auto music, auto b-roll. Arabic tip: free speech recognition makes mistakes in dialect, so pass `--transcript` with the exact text.
