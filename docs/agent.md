# Editing agent

`01world-montage agent "idea or story" [--video raw.mp4] [--scenes 6] [--quality draft|standard|high] [--plan-only] [--no-llm]`

Pipeline: plan (look, voice, music, hook, CTA, scenes) -> validate and repair -> Arabic glyph check -> render (story, or reel when `--video` is given) -> QA -> one automatic retry with a new seed and quieter music if QA fails. Output: the mp4 plus a project folder with `plan.json`, `script.yaml`, `report.json`.

LLM: any OpenAI-compatible endpoint. `O1M_LLM_URL` (base URL ending in /v1), `O1M_LLM_KEY` (optional for local servers), `O1M_LLM_MODEL`. `OPENAI_BASE_URL`, `OPENAI_API_KEY`, `OPENAI_MODEL` also work. Without one, local rules choose the look from the idea text and a template script is used (write a real script for best results).

Skills: `o1montage/agent/skills/*.md` (hooks, Egyptian Arabic, visual direction, style and pacing, QA). They are loaded into the system prompt; edit them to change the agent's taste.

MCP: tool `produce_reel` (`idea`, optional `video`, `scenes`, `lang`, `quality`, `plan_only`). The server uses its own LLM settings.

Limits: the report says audio was measured, not listened to. Stock images can be off-topic. Check Arabic text before publishing.

Stickman (v0.4.0): the plan can carry an optional `stickman` field (commands, see `docs/stickman.md`). Invalid commands are skipped with a note. The overlay is added after the reel passes QA; if it fails the reel is kept without it. Skill: `skills/stickman.md`. Working order for the agent: idea, plan (look, scenes, optional stickman), render, QA, stickman overlay, report.

Stickman is off by default and never mandatory: the agent adds it only when asked or when the idea clearly needs it.
