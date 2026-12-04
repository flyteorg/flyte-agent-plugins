# Automation companion

One skill, `union-automation-companion`, for people who know automation from Automation
Anywhere, Power Automate or Copilot Studio (or from no tool at all) and are moving that work
to [Union](https://www.union.ai).

They talk in the words of their tool. The skill recognises the tool, understands what they
mean, says what that is on Union and what changes for them, and keeps a running sketch of the
automation (When, Does, Tells, Open). While they are describing, asking or thinking aloud it
writes and runs nothing. When they ask for it to be built, it builds on Union with Flyte 2,
runs it locally and then on Union, and reports back in their words. Switching on a schedule,
writing to a real system, messaging real people and going live each wait for a separate yes.

## Install

A separate plugin in this marketplace. It is not part of the `flyte` plugin, and
`flyte-skills install` / `flyte-agent-plugins install` do not include it.

```
/plugin marketplace add flyteorg/flyte-agent-plugins
/plugin install automation-companion@flyte-agent-plugins
```

For a harness without a plugin marketplace, copy the skill folder into its skills directory, e.g.
`cp -r plugins/automation-companion/skills/union-automation-companion ~/.agents/skills/`.

Building relies on the Flyte skills (`flyte-sdk-*`) and, for reading runs and docs, on the
`flyte-cluster` and `flyte-docs` MCP servers. Both come with the `flyte` plugin in this repo.
The person also needs a Flyte configuration for their Union organization
(`flyte create config --endpoint <org-address> --project <project> --domain development`).

## What is inside

```
skills/union-automation-companion/
├── SKILL.md                    # talk or build; which tool is being spoken
└── reference/
    ├── shared-words.md         # words that mean different things in each tool
    ├── patterns.md             # no source tool; and running what exists, for everyone
    ├── automation-anywhere/    # guide, concept-map, patterns, no-equivalent
    ├── power-automate/         # guide, concept-map, patterns, no-equivalent
    └── copilot-studio/         # guide, concept-map, patterns, no-equivalent
```

Only `SKILL.md` is discovered as a skill. `reference/patterns.md` covers a person with no source
tool, and the commands everyone needs after a try-out: schedules, approvals, "what ran, what
failed, what needs me", resuming a failed run, going live. The tool folders are reference files
the skill opens once it knows which tool the person is speaking:

- `guide.md`: the tool's vocabulary, the mental shifts, workflow or agent, the skeleton to build from.
- `concept-map.md`: every user-facing term of the tool and its Union equivalent.
- `patterns.md`: the automations people build most in that tool, as complete Flyte 2 code.
- `no-equivalent.md`: what Union does not have, what to say, and the closest alternative.

## Scope

- Everything built in the source tool is replaced by Union; the skill never proposes keeping the
  old tool in the loop.
- The code in `patterns.md` was run on flyte 2.13.6. The skill is told to check the installed
  `flyte` package or the `flyte-docs` MCP server before using an SDK call, and to trust the
  installed package where it differs.
- Secrets are used by name only; the person stores the value with `flyte create secret <NAME>`.
