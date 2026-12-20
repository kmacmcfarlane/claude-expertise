# claude-expertise

A Claude Code plugin marketplace of **expertise packs**, named `kmac-expertise`: content
plugins that make Claude good at a domain or tool. [README.md](README.md) is the catalog and
the install guide; this file carries the rules for changing the repo.

## This repo is PUBLIC

Everything committed here is published at github.com/kmacmcfarlane/claude-expertise, history
included, and stays there once pushed.

- **Never commit a secret or credential**: no token, key, password, cookie or connection
  string, not even an expired one, and not in an example. Where text must point at one,
  name its path and key (for example "the `HF_TOKEN` entry in your shell's env file"),
  never its value.
- **Never commit details of a private setup**: host names, IP addresses, user names, email
  addresses, ssh details (hosts, ports, key names, config), home paths
  (`/home/<user>/…`, `/Users/…`), private or employer repo and project names, personal use
  cases, or real customer or personal data. Write generic placeholders instead: `<inference-host>`, `<user>`,
  `path/to/model`, `my-project`. An example that needs a host uses `localhost` or a
  placeholder. This rule covers file content and commit messages; the commit author
  identity (name and email) comes from the operator's git config and is allowed.
- **Before every commit**, read the staged diff (`git diff --cached`) and the commit
  message for all of the above, including commit-message trailers: no `Claude-Session:` or
  other link to a private session or tool. Run the Claude Code source check below over
  both, and the private-strings check below.
  A text scan cannot read a binary file, and a compiled `.pyc` embeds the absolute path of
  its source, so also check that `git diff --cached --numstat` shows no binary file (a `-`
  count) and that `git ls-files | grep -E '\.pyc$|__pycache__'` prints nothing.
  `.gitignore` keeps out `__pycache__/`, `*.pyc` and `.claude/`.
- **Before every push**, read everything the push would publish,
  `git log -p main --not --remotes`, and check that
  `git log --format=%B main --not --remotes | grep -i 'Claude-Session'` prints nothing.
- **Private strings.** A local list of strings that must never be published (host names,
  user names, private project names) may sit at
  `$(git rev-parse --path-format=absolute --git-common-dir)/info/private-denylist`, one per
  line, never committed. Grep the same text with it as `cc_scan` does; a missing list is a
  warning, not a pass or a failure:

  ```bash
  private_scan() {  # bash; text on stdin; prints matching lines
    local list; list="$(git rev-parse --path-format=absolute --git-common-dir)/info/private-denylist"
    if grep -q '[^[:space:]]' "$list" 2>/dev/null; then
      grep -niF -f <(grep -v '^[[:space:]]*$' "$list")
    else
      echo "private_scan: no private-denylist at $list; read the text yourself" >&2
    fi
  }
  { git diff --cached -U0 | grep '^+'; printf '%s\n' "$MSG"; } | private_scan
  ```
- **Push only on the operator's word.** Committing locally is not consent to publish.
- **On a leak**, stop. If it has not left this machine, rebuild the branch without it (a
  soft reset to the merge base and one clean recommit), never a fix commit on top. If it
  has been pushed, or merged into another branch, do not add a fix commit on top of it,
  which leaves the leak in history: hand it to the operator, who decides on rotating the
  secret and rewriting history. A leaked secret is rotated whatever happens to the history.

## Claude Code source material

Never commit Claude Code's source, from any copy of it, leaked or installed:

1. **Nothing verbatim or internal.** No verbatim code; no internal strings (message or error
   text, flag and event names) that the source holds and that are not externally
   observable; no minified or internal identifiers, including as a label in a comment; no
   extraction recipes (a grep of the bundle, a byte offset, an anchor to search for).
   Verbatim prompt, system-prompt and system-reminder text is forbidden whatever its source,
   your own context included; Claude Code's tool descriptions, built-in agent and command
   instructions and built-in slash-command text count as prompts.
2. **State behaviour as observed or documented.** Observed: say how (a transcript, a hook's
   input, a test run) and on which Claude Code version. Documented: give the public URL.
   Never cite internals as a source. Externally observable text (shown to users, written to
   transcripts, passed to hooks, in a public doc) may be quoted, labelled the same way.
   Inspecting the running program's code or memory is reading the source, not observing it.
3. **A fact only the internals show is not written down.** At most, a plain-words hint that
   it can be derived from Claude Code's internals, naming a behaviour a user can see, with
   no location, identifier, value or quote.
4. **Never describe an unreleased feature**: one not in the public docs and not observable
   in normal use on a public release. When unsure, treat it as unreleased.
5. **Check before every commit, every push, and every issue or PR text you post**: the
   shape greps and the deny-list below surface candidates, and you read the whole diff,
   the message and the post text yourself whatever they print. The deny-list is a local
   file, never committed: one exact internal string or name per line. `cc_scan` reads this
   repo's own `$(git rev-parse --git-common-dir)/info/claude-code-denylist` when one has
   been copied there, otherwise claude-plugins' copy in a checkout beside this one, and
   says so on stderr when neither has entries: a scan without it is not clean.

```bash
cc_scan() {  # bash; text on stdin; prints candidate lines to read, nothing when clean
  local t gd deny=; t=$(cat)
  if gd=$(git rev-parse --path-format=absolute --git-common-dir 2>/dev/null); then
    deny="$gd/info/claude-code-denylist"
    if ! grep -q '[^[:space:]]' "$deny" 2>/dev/null; then
      local pgd
      if pgd=$(git -C "$(dirname "$gd")/../claude-plugins" \
          rev-parse --path-format=absolute --git-common-dir 2>/dev/null); then
        deny="$pgd/info/claude-code-denylist"
      fi
    fi
  else
    echo "cc_scan: not in a git repo; deny-list not consulted" >&2
  fi
  {
    printf '%s\n' "$t" | grep -niE 'bundle|binary|cli\.js|minified|deobfusc'
    printf '%s\n' "$t" | grep -nE '(^|[^A-Za-z0-9_.])[A-Za-z_][A-Za-z0-9$_]{0,3}\(|[0-9]+\.[0-9]+\.[0-9]+|CLAUDE_CODE_[A-Z0-9_]+'
    printf '%s\n' "$t" | grep -nE '(^|[^A-Za-z0-9_$])([A-Za-z]+\$[A-Za-z0-9]*|[A-Za-z0-9]?[a-z][A-Z][A-Za-z0-9]?|[A-Za-z][0-9][A-Za-z][A-Za-z0-9]?)([^A-Za-z0-9_$]|$)'
    printf '%s\n' "$t" | grep -nE '(^|[^A-Za-z0-9_$])([A-Z]{2}[a-z][A-Za-z0-9]?|[A-Z][a-z][A-Z][A-Za-z0-9]?)([^A-Za-z0-9_$]|$)' \
      | grep -iE '\b(via|per|cop(y|ies|ied)|mirrors?|match(es)?|source|internal|chunk|derived|read from)\b'
    if [ -n "$deny" ] && grep -q '[^[:space:]]' "$deny" 2>/dev/null; then
      printf '%s\n' "$t" | grep -nF -f <(grep -v '^[[:space:]]*$' "$deny")
    elif [ -n "$deny" ]; then
      echo "cc_scan: deny-list missing or empty: $deny" >&2
    fi
  } | sort -t: -k1,1n -u
}
# before a commit: the staged lines and the message text (MSG set to it)
[ -n "$MSG" ] || echo "cc_scan: MSG is empty; the commit message was not scanned" >&2
{ git diff --cached -U0 | grep '^+'; printf '%s\n' "$MSG"; } | cc_scan
# before a push: every commit not yet on any remote
git log -p --cc main --not --remotes | cc_scan
# before posting an issue or PR: the text itself
cc_scan < body.md
```

Every hit that is banned material is removed before the commit, never after; found once
pushed, stop and hand it to the operator. Why: distributing verbatim code or prompts is
copyright infringement; observed behaviour is fact.

## Placement and content

Expertise plugins are **content**: knowledge, procedures and helper scripts for a domain or
tool, "make Claude good at X". Scripts are allowed (operator ruling, 2026-12-16). A plugin
here **never** ships hooks, settings (`settings.json` or settings writes) or a status line:
anything that changes harness behaviour belongs in the harness marketplace,
[kmacmcfarlane/claude-plugins](https://github.com/kmacmcfarlane/claude-plugins), whose README
holds the doctrine both marketplaces are measured against.

New domain or tool → new plugin; never stretch an existing plugin's description to cover
it. How to factor plugins is being worked out under a follow-up.

## Layout

```
.claude-plugin/marketplace.json        # the marketplace index, one entry per plugin
plugins/<name>/
  .claude-plugin/plugin.json
  skills/<name>/SKILL.md               # plus optional references/, scripts/, assets/
  skills/<name>/scripts/tests/test_*.py  # a plugin's own suite, optional
tests/test_descriptions.py             # the repo's check: the marketplace's shape
tests/test_plugin_suites.py            # the repo's check: runs every plugin's own suite
```

Skill reference paths are bare relative paths (`references/x.md`), no `./`. A new plugin
adds its `marketplace.json` entry and its README catalog row in the same commit.

## Plugin descriptions

A plugin's `description` is one summary sentence in plain words, about 100 characters and
120 at most, then, only where a real external tool is required, a names-only dependency
clause such as `(external, required: llama.cpp)`; 420 characters in all at most. The
plugin.json and marketplace.json descriptions are identical. Why: the plugin menu shows the
whole description, and a long one overflows it (claude-plugins CLAUDE.md § Conventions,
Plugin descriptions).

## Check

Run before every commit, from the repo root, without writing bytecode:

```bash
PYTHONDONTWRITEBYTECODE=1 python3 -m unittest discover -s tests -q
```

It holds the description lengths, the two description copies, the marketplace listing
against `plugins/`, and the no-hooks, no-settings rule. It also runs every plugin's own test
suite: each directory matching `plugins/*/skills/*/scripts/tests/` that holds a `test_*.py`
runs in its own subprocess, from its `scripts/` directory, under the interpreter that runs
the check (not a bare `python3` from `PATH`), as
`PYTHONDONTWRITEBYTECODE=1 <interpreter> -B -m unittest discover -s tests -q`, with stdin
from `/dev/null`. A suite that fails or times out fails the check, with the tail of its
output. A plugin's suite goes at that path to be run; there is no list to add it to, and a
`test_*.py` under `plugins/` that no suite would run fails the check.

## Librarian
Scope: whole repo (except .claude-sandbox/ and .claude/)
Push: main
