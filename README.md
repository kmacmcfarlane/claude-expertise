# claude-expertise

**Make Claude good at a specific stack.** One plugin per domain or tool — install the stacks
you actually work in, and leave the rest.

This repository, [kmacmcfarlane/claude-expertise](https://github.com/kmacmcfarlane/claude-expertise),
is a Claude Code plugin marketplace for the **expertise family**: *content plugins*, whose
substance is knowledge, procedures and helper scripts the agent loads when the work calls
for them. A plugin here may ship scripts.
Its sibling marketplace, [kmacmcfarlane/claude-plugins](https://github.com/kmacmcfarlane/claude-plugins),
carries the **harness capabilities** — plugins that shape the development loop itself and may
register hooks, a status line, or settings writes. That repo's README holds the canonical
doctrine both marketplaces are measured against; this one does not restate it.

**No plugin here ships hooks, a status line, or a settings write — ever.** That is the point
of the split: the harness-behavior quarantine (doctrine principle 3) stops being a rule
someone has to remember and becomes a property of the repository. A content marketplace
simply has nowhere to put a hook.

## Catalog

| Plugin | Stack / aim | What it gives you | Depends on |
|---|---|---|---|
| `goa` | Goa v3 (Go) | Design-first API development — DSL design, code generation, HTTP/gRPC transports, error handling, security, interceptors | goa (external, required) |
| `playwright` | Playwright | End-to-end browser testing — test authoring, configuration, running suites, debugging failures | node (external, required) |
| `musubi-tuner` | kohya's musubi-tuner | LoRA training and inference for video/image models — dataset setup, pre-caching, training, inference, VRAM optimization | musubi-tuner (external, required) |
| `ai-scripts` | the [ai-scripts](https://github.com/kmacmcfarlane/ai-scripts) repo | Project context for its Python CLI utilities — captioning, model fetching, token counting, embeddings, rare-token generation | ai-scripts (external, required) |
| `software-practices` | Software development in general | Well-founded principles, each with its basis, scope and exceptions — starting with when a second source of truth is justified | none |

## Setup

Add the marketplace, then install the stacks you want:

```bash
claude plugin marketplace add kmacmcfarlane/claude-expertise
claude plugin install goa@kmac-expertise
```

Or, inside a session: `/plugin marketplace add kmacmcfarlane/claude-expertise`, then
`/plugin` → Discover tab.

The marketplace `name` field is `kmac-expertise`, so plugins install as
`<plugin>@kmac-expertise`. Like any marketplace name it suffixes every plugin-data directory
(`goa-kmac-expertise`, `musubi-tuner-kmac-expertise`, …), so it is frozen: never rename it.

## Structure

```
claude-expertise/
├── .claude-plugin/
│   └── marketplace.json         # Plugin index (points to ./plugins/)
├── plugins/
│   ├── ai-scripts/
│   ├── goa/
│   ├── musubi-tuner/
│   ├── playwright/
│   └── software-practices/
├── tests/                       # The repo's check (see CLAUDE.md § Check)
├── CLAUDE.md                    # Rules for changing this public repo
├── LICENSE
└── README.md                    # This file — the catalog
```

Skills are authored in place under `plugins/<plugin>/skills/<skill>/`, with optional
`references/`, `scripts/` and `assets/`. Per-plugin trees are
deliberately not listed here; the catalog above is the front door.

## Contributing a new expertise pack

1. It must be **content** — knowledge, procedures and helper scripts for a domain or tool,
   "make Claude good at X". Never hooks or settings: anything that alters harness behavior
   belongs in the harness marketplace instead.
2. New stack → new plugin (never stretch an existing plugin's description to cover it).
3. Add `plugins/<name>/.claude-plugin/plugin.json` and
   `plugins/<name>/skills/<name>/SKILL.md`, then add the catalog row and the
   `marketplace.json` entry **in the same commit**. [CLAUDE.md](CLAUDE.md) has the rules,
   including what may never be committed to this public repo.

---

**Provenance.** These plugins were factored out of
[kmacmcfarlane/claude-plugins](https://github.com/kmacmcfarlane/claude-plugins) in September
2026; `goa`, `playwright`, and `musubi-tuner` were skills inside its `claude-kit` plugin and
`ai-scripts` was a standalone plugin there. Content moved byte-identical. History predating
this repository lives in that repo's git log.
