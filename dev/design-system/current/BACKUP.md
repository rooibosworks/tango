# Design system backup

An exact copy of the "Tango design system" artifact's own files (its `project/` folder), so the design survives even if the artifact or its chat is deleted.

- Taken: 2026-12-25, from artifact `22110757-a0f3-453e-80af-87c88e8b84ff`, version `1798181586-2a4a`. Each file matched the artifact's sha256 fingerprint.
- Start with `README.md` (look, voice, rules), then `patterns.md` (screens and behaviour) and `tokens.json` (colour names, sizes). The app's live colours are in `tangoapp/static/tango.css`.
- Not copied: the artifact type's own viewer files (`artifact-type/`, `index.html`, `SKILL.md`), which come from Claude, not from Tango.
- When the artifact changes, copy its `project/` files here again and update the version above.
