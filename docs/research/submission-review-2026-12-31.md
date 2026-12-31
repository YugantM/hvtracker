# Submission review: four additions (31 Dec 2026)

Source: the public `/submit` queue, reviewed for the first time. Owner, 31 Dec, in the hv_marketing session: "Review and draft", then "Open the pull request" for these four. Nothing here is live until the PR is merged and deployed. The other submissions are recorded once their submitters have been answered.

> **Listing pause.** The resume criterion was not re-measured. As with batches 3–6, the owner chose to add before it was met. These are four agent-class rows, so they add four profiles to Google's crawl queue.

## Added (4)

| Repo | Stars | Category | Why it fits | Signals |
|---|---:|---|---|---|
| androoAGI/starnet | 2,162 | Multi-Agent Systems | Desktop harness with its own agent loop, tools, permissions and memory (`sidecar/loop.js`), not a wrapper around another agent's CLI. Precedent: Orkas | 3 contributors, 21,230 commits, at least 86 issue and PR authors, 52 watchers; MIT |
| ARPAHLS/skillware | 205 | Protocols & Tool Integration | Python framework that loads tested, typed tool bundles into any model host. Precedent: Composio | 37 contributors, 436 commits, at least 24 issue and PR authors; MIT; PyPI `skillware` (verified) |
| OtterMind/Nubase | 582 | Workflow Platforms | Self-hostable backend that a coding agent drives through MCP. Precedent: InsForge, the same kind of product | 9 contributors, 117 commits, at least 16 issue and PR authors; Apache-2.0 |
| arcmira/mcp | 31 | MCP Servers | YouTube transcript search. The data service is hosted, but the MCP server's own source is here. In the official MCP registry, and above the 10-star floor used for registry servers | 1 contributor, 114 commits; Apache-2.0 |

**Package ids.** Only `skillware` is wired. npm `arcmira` declares arcmira/arcmira, not this repo, and npm `nubase_cli` declares no repository, so neither is guessed.

**Names.** StarNet is the README's name (it was submitted as "StarnetOS"). "Arcmira MCP" is shorter than the submitted title. No name or slug collides with a listed or retired profile.

## Rank-churn gate (31 Dec)

The four rows were scored in a local `--pending-only` run against the live board (18:08 UTC render, 1,783 rows), inserted and re-ranked. The comparator reproduces live ranks exactly (0 of 1,783 mismatches).

| Project | Score | Grade | Agent rank | At Scorecard 3.0 / 5.0 / 7.0 |
|---|---:|---|---:|---|
| Skillware | 62.5 | C | #661 | #443 / #330 / #253 |
| StarNet | 23.5 | D | #1,377 | #923 / #822 / #687 |
| Arcmira MCP | 22.5 | D | #1,380 | #1,002 / #876 / #752 |
| Nubase | 20.4 | D | #1,384 | #1,103 / #1,009 / #878 |

- No top-100 row moves. 727 agents move, by at most 4 places, none above #661. The skill board is unchanged.
- No new eligibility warnings (51, the same as live). The only package failure is `AynOps/AynOps`, already on the live board. Board invariants `[]`.

**For the next local run:** `--pending-only` pings IndexNow with the full sitemap, including profiles that are not live yet. This run blocked that call.
