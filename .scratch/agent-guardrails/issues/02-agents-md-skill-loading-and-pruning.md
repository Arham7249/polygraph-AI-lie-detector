# 02: AGENTS.md skill fallback and catalogue pruning

**What to build:** `AGENTS.md` tells an agent what to do when its harness does not surface `.claude/skills/`, and stops spending every turn on a catalogue of all 42 installed skills.

**Blocked by:** 01 (both edit `AGENTS.md`; land the Checks section first to avoid a conflict)

**Status:** done

- [x] The "harnesses load this path automatically, so the skills appear in `available_skills`" claim is replaced with the path plus a fallback: read `.claude/skills/<name>/SKILL.md` and resolve bundled files relative to that directory.
- [x] The 42-skill enumeration and the "rest of the set covers…" paragraph are removed in favour of a pointer plus the four skills this repo reaches for and the `ask-matt` router.
- [x] The issue tracker, triage label and domain docs pointers survive unchanged.
- [x] The resulting file is shorter than before and reads as navigation pointers, not documentation.

## Comments

- `AGENTS.md` went from 50 lines (~2.7k characters) to 30 lines (~1.5k characters); the three tracker/domain pointers are byte-identical.
- Kept `grill-me`, `tdd`, `code-review`, `retro` and the `ask-matt` router. Everything else is discoverable on disk via the pointer.
