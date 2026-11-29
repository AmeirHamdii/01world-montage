# Connecting 01world-montage through MCP

The server speaks the Model Context Protocol with no extra dependencies.

Tools: make_reel, make_story, get_job, qa_check, transcribe, voiceover, find_stock, list_styles, preview_styles, make_thumbnail, doctor.

## Local clients (stdio): Claude Desktop, Cursor, Gemini CLI, Codex, Claude Code
Linux/macOS:
```json
{ "mcpServers": { "01world-montage": { "command": "/path/to/01world-montage/.venv/bin/python", "args": ["-m", "o1montage", "mcp"] } } }
```
Windows:
```json
{ "mcpServers": { "01world-montage": { "command": "C:\\path\\01world-montage\\.venv\\Scripts\\python.exe", "args": ["-m", "o1montage", "mcp"] } } }
```
Claude Desktop: put it in claude_desktop_config.json. Gemini CLI: ~/.gemini/settings.json (same `mcpServers` block). Cursor: ~/.cursor/mcp.json. Claude Code: `claude mcp add 01world-montage -- /path/.venv/bin/python -m o1montage mcp`.

## Remote clients (HTTP): ChatGPT connectors, hosted agents
```
export O1M_MCP_TOKEN=choose-a-long-secret
./01world-montage mcp --http 8787
```
Endpoint: POST http://HOST:8787/mcp (JSON-RPC). Web clients such as ChatGPT need a public HTTPS URL, so put this behind a tunnel or reverse proxy (Cloudflare Tunnel, ngrok, Caddy) and send `Authorization: Bearer <token>`. Files are read and written on the machine running the server.

Long renders: call make_reel/make_story with `wait: false`, then poll get_job.
