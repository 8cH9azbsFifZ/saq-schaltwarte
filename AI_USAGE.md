# KI-Nutzung — Token-Ledger

<!-- ai-tokens-ledger v1 — automatisch gepflegt von ki-skills/ai-tokens; nicht von Hand bearbeiten -->

Eine Zeile pro Commit mit KI-Unterstützung (Copilot CLI, Claude Code, Codex CLI).
Die Zeile wird beim Commit (`pre-commit`-Hook) im **selben** Commit ergänzt; die
Zahlen entsprechen den `AI-Tokens:`-Trailern der Commit-Nachricht. Anonym: nur
Tool, Modell und Zahlen. Abschalten pro Repo: `git config ai-tokens.ledger false`.

| Spalte | Bedeutung |
|---|---|
| ID | Zeilenkennung (8 Hex = beim Commit erfasst, `bf-<sha>` = per `backfill` aus Trailern). Commit finden: `git log -S'| <ID> |' --reverse -- AI_USAGE.md` |
| Datum | lokale Zeit des Commits (ISO 8601) |
| Betreff | erste Zeile der Commit-Nachricht; `(offen)` = beim Commit unbekannt, wird später nachgetragen |
| Agent/Modell(e) | `tool/modell` |
| Calls | Modellaufrufe |
| Input | Prompt-Tokens inkl. Cache |
| Cached | davon Cache-Lesezugriffe |
| Output | Output-Tokens inkl. Reasoning |
| AIU | Copilot-Kosteneinheiten (nur Copilot) |
| Zeilen c/t/d/k/− | hinzugefügte/geänderte Zeilen Code/Tests/Doku/Konfig, gelöschte Zeilen |
| Std. ohne KI | geschätzte Personenstunden ohne KI (Heuristik, siehe unten) |

**Aufwandsschätzung — grobe Heuristik, keine Messung:**

    h = 1 × (0.25 + Code/15 + Tests/30 + Doku/60 + Konfig/60 + Gelöscht/300)

Raten in Zeilen pro Stunde, Fixaufwand je Commit in Stunden. Grundlage: 10–50
ausgelieferte LOC je Personentag über den ganzen Lebenszyklus großer Projekte
(McConnell, Jones); für fokussierte Einzelarbeit sind ~15 LOC/h Code inkl.
Entwurf, Debugging und Selbstreview eine optimistische Größenordnung. Tests sind
repetitiver, Doku/Specs/Konfig ≈ 600 Wörter/h, Löschen/Umbau schnell. Nicht
gezählt: Binärdateien, Lockfiles, generierte/vendorte Dateien, `AI_USAGE.md`.
Anpassbar: `git config ai-tokens.effort-factor`, `ai-tokens.rate-{code,tests,docs,config,deleted}`,
`ai-tokens.effort-overhead`, `ai-tokens.effort-exclude`.

## Summe

| Commits | Calls | Input | Cached | Output | AIU | Std. ohne KI |
|--:|--:|--:|--:|--:|--:|--:|
| 4 | 762 | 174436302 | 169139833 | 1433351 |  | 101.5 |

## Commits

| ID | Datum | Betreff | Agent/Modell(e) | Calls | Input | Cached | Output | AIU | Zeilen c/t/d/k/− | Std. ohne KI |
|---|---|---|---|--:|--:|--:|--:|--:|---|--:|
| e1691180 | 2026-12-24T11:07+01:00 | docs: Veröffentlichung vorbereitet, Lizenzen, Quellen und Dokumentation | claude-code/claude-opus-5-6 | 11 | 2088592 | 1982337 | 25784 |  | 25/2/1366/10/65 | 25.1 |
| f06a1c29 | 2026-12-24T11:17+01:00 | feat: Oberfläche, Erklärungen und Dokumentation auf Englisch | claude-code/claude-opus-5-6 | 9 | 2418021 | 2335124 | 24761 |  | 137/1/122/2/257 | 12.3 |
| 87cc3206 | 2026-12-24T19:19+01:00 | feat!: Schaltwarte fotorealistisch in 8K, Maschinenhalle und Antennense… | claude-code/claude-fable-5-2, claude-code/claude-opus-5-6 | 512 | 116025616 | 111630566 | 1122798 |  | 715/47/89/79/409 | 53.6 |
| 5f265529 | 2026-12-24T22:12+01:00 | (offen) | claude-code/claude-fable-5-2 | 230 | 53904073 | 53191806 | 260008 |  | 120/44/36/2/41 | 10.5 |
