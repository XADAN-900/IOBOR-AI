# IOBOR AI ☾

Local AI assistant that runs on your own computer (llama.cpp). Interface in English; you can write in **any language** and it answers in that language.
Mixed requests work too: *"Write an English MUN opening speech, explanation in Turkish"* → speech in English, notes in Turkish.

## Start
- Windows: double-click `IOBOR.bat` (runs in a single window). Linux/macOS: `./IOBOR.sh`
- Type `/help` to open the menu (↑/↓ move · Enter select · Esc back). Everything is reachable from there.

## Languages
- 64 hand-tuned languages with native-language system prompts, plus **every other living language** (300+ via Unicode CLDR / Babel; 600+ names accepted by `/lang <name>`).
- Detection of 140+ languages runs offline (py3langid) next to IOBOR AI's own detector. Both helper packages install automatically.

## Highlights
- Websites, documents (docx/pdf/pptx/xlsx/html/md), 10 project templates, code writing and checking
- Web search with sources, answers from your own files (/kb), memory, translation, calculator
- Voice: read aloud (/voice) and microphone (/listen)
- Speed: real tok/s is measured at startup; if the model is slow you are offered a faster one

## Code workflow (Claude Code style)
- The agent writes files, edits them, runs commands, builds sites/documents/projects; every change asks first (`all` = stop asking) and `/undo` restores files.
- `/git` opens a small menu: changes, commit (AI writes the message), code review. `/plan` is read-only mode, `/undo` restores files, `!command` runs a shell command.
- Health check: `/help` → Settings → Advanced. The conversation is compacted automatically when the context fills up.

## Useful commands
`/help` menu · `/commands` full list · `/lang` reply language · `/mode` · `/model` · `/new` · `/kb` · `/search` · `/status` · `/exit`
