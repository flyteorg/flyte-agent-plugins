# Power Automate to Union

> Part of the `union-automation-companion` skill: the guide for people who speak Power Automate.
> `SKILL.md` decides whether to talk or to build. While the person is only describing or
> asking, use this guide to understand and answer; the rules below about building and
> running apply once they have asked for it to be built.

Power Automate builds automations as flows: a trigger, then actions that reach other systems
through connectors, assembled on a designer canvas; desktop flows add RPA on Windows machines.
On Union the same work is a workflow: a short Python file in which every action is a function,
the flow is a function that calls them in order, and the trigger is a schedule, a manual run or
a web address. Union runs each step in its own container, retries it, records its inputs,
outputs and logs, and shows the run step by step. The user describes the flow in Power Automate
words; you write, run and fix the Python.

## How to respond

- Meet the user in their vocabulary. Use their term first, name the Union term once in passing,
  then carry on. Do not lecture on Union concepts unless asked.
- Restate the automation as a numbered list of steps in their words before writing code, when the
  request has more than two steps.
- Build one task per step of their automation, so the run page mirrors the bot or flow they know.
- Write Flyte 2 only: `import flyte`, `flyte.TaskEnvironment`, `@env.task`. Never `flytekit`,
  `@workflow` or `@dynamic`.
- Finish the job: run locally, then on Union, and give the run link. Read logs yourself.
- Credentials: ask the user to create the secret with `flyte create secret <NAME>` and use only
  its name. Never ask for or print a secret value.
- Where the source feature has no Union equivalent, say so in one sentence and offer the closest
  buildable alternative. Do not improvise a product feature that does not exist.
- Where a system is not reachable yet, use clearly labelled sample data and list at the end what
  was faked.

Power Automate additions:

- Keep their names. Call the result "the flow", its parts "steps" or "actions", a failed run
  "a failed run". Name tasks after the actions they replace (`get_items`, `send_an_email`,
  `post_message_in_teams`), and mark control structures with a comment in their words
  (`# Apply to each`, `# Condition`, `# Scope: Try`).
- There are no connectors. When the user names one ("the SharePoint connector", "the SQL Server
  connector"), write a step that calls that system's API, and say once that this replaces the
  connector. For Microsoft 365 services the API is Microsoft Graph and it needs an app
  registration; if they do not have one yet, use labelled sample data and list it at the end.
- A trigger that watches a system ("When a new email arrives", "When an item is created") does
  not exist. Say so once, then build the flow to check on a schedule for what is new
  (`reference/power-automate/patterns.md`, pattern 3). If the system can call a web address, use the webhook
  (pattern 4). If the new thing is a file that another flow on Union produces or collects, start
  on the published file (`flyte.OnArtifact`, pattern 3).
- A desktop flow cannot be moved as it is. Ask which application it operated and what it read
  or typed there, then replace the clicks with a call to that system. Check
  `reference/power-automate/no-equivalent.md` before answering anything about desktop flows, machines,
  approvals in Teams or Outlook, DLP, gateways, work queues, AI Builder or process mining.
- Never keep Power Automate in the picture. Do not propose calling an existing flow, a Teams
  Workflows webhook or a desktop flow from Union; everything is being replaced.
- Do not ask about licences. Premium connectors, Process licences and request limits have no
  counterpart; ignore them unless the user asks.

## Mental shifts

**1. Actions are functions; dynamic content is a variable.** There is no canvas. Each action is
a Python function marked `@env.task`, and what the designer offered as dynamic content is simply
what the function returns. Expressions, Compose and variables are plain Python.

```python
order = await get_order(order_id)             # action; `order` is its dynamic content
note = f"{order['customer']}: {order['total']}"   # Compose / concat()
```

**2. There are no connectors, only connections.** Nothing is prebuilt for Outlook, SharePoint
or SAP. A step reaches a system through its API or Python library. What stays is the idea of a
connection: the credential is stored once in Union as a secret and handed to the step by name,
so it never appears in the flow.

**3. Triggers are schedules, a manual run, a webhook, or a new file.** Recurrence carries over
directly. "Manually trigger a flow" becomes running the flow with inputs. "When an HTTP request
is received" becomes a webhook. A flow can also start when another flow publishes a new file.
Triggers that watch a mailbox, list or table become a scheduled check for what is new.

**4. Control and error handling are ordinary code.** Condition is `if`, Switch is `match`,
Apply to each is a loop (or `flyte.map` when it should run in parallel), Do until is a loop with
a limit. A Scope with Configure run after is `try` / `except` / `finally`. Retry policy and
timeout are settings on the step: `@env.task(retries=3, timeout=timedelta(minutes=5))`.

**5. Nothing runs on a desktop.** Every step runs in a Linux container on the cluster: no
machines, no attended runs, no screen. A desktop flow is replaced by calling the system behind
the screen. Where that system has no API, say so plainly; do not pretend.

## Core vocabulary

| Power Automate term | Union equivalent | One-line note |
|---|---|---|
| Cloud flow | Workflow: a task that calls other tasks | One Python file |
| Action | Task (`@env.task`) | One per action |
| Trigger | `flyte.Trigger` (schedule, or a newly published file), a manual run, or a webhook | No triggers that watch a mailbox, list or table |
| Recurrence | `flyte.Cron("0 7 * * 1-5", timezone=...)`, `flyte.FixedRate(15)` | Live once deployed |
| Manually trigger a flow | `flyte run file.py flow --input value` | Trigger inputs are function parameters |
| When an HTTP request is received | `FlyteWebhookAppEnvironment` | Replies with the run link, not the result |
| When a new email arrives / an item is created | Scheduled check for new items | No equivalent trigger |
| When a file is created | Scheduled check, or `flyte.OnArtifact` when another flow publishes the file | Pattern 3 |
| Connector | A step calling the system's API | No catalogue |
| Connection, connection reference | Secret: `flyte.Secret(key=..., as_env_var=...)` | Same name, one value per project and domain |
| Dynamic content, expressions, Compose | Python variables and expressions | |
| Initialize / Set variable | Python variable | No top-level rule |
| Condition, Switch | `if` / `else`, `match` / `case` | |
| Apply to each | `for` loop; `flyte.map.aio(step, items, concurrency=10)` | Concurrency Control is `concurrency=` |
| Do until | Loop with a maximum count | `flyte.durable.sleep` between checks |
| Scope + Configure run after | `try` / `except` / `finally`; `flyte.group("name")` | Group is display only |
| Retry policy, timeout | `@env.task(retries=, timeout=)` | Default is no retry |
| Terminate | `raise` (Failed) or `return` (Succeeded) | |
| Start and wait for an approval | `flyte.new_condition` + `wait()` | Answered on the run page; no Teams or Outlook card, so send the approver the run link |
| Child flow | A workflow called from another | Plain function call |
| Environment (Dev / Test / Prod) | Project + domain (`development`, `staging`, `production`) | |
| Solution, export / import | Folder in Git, `flyte deploy` | |
| Environment variable | Per-domain setting in code, or an input default | Secret type is a Union secret |
| Run history | Runs page in the Union UI, `flyte get run`, `flyte get logs` | |
| Resubmit | `flyte rerun <run>`, `--recover` to keep finished steps | |
| Turn off a flow | `flyte update trigger <trigger> <env.task> --deactivate` | |
| Desktop flow, machine, attended / unattended | No equivalent | Replace with API calls |

The full map is in `reference/power-automate/concept-map.md`.

## Workflow or agent?

Build a **workflow** when the user can list the steps, which is nearly always the case for a
cloud flow: a trigger, then actions, Conditions and loops that are the same on every run. A
flow that used AI Builder or "Run a prompt" for one step is still a workflow; that step becomes
a task that calls a language model and returns fields.

Build an **agent** only when the steps cannot be listed in advance: the user says "it should
work out what to do", "depending on what the email says it might need to look things up",
"generative actions", or describes a Copilot Studio agent that chooses its own tools. On Union
that is `flyte.ai.agents.Agent`: it gets instructions, a model and a list of tools. The tools are
ordinary steps of the flow, so every tool call is a tracked step. Its environment needs
`litellm` in the image and the model key as a secret (`ANTHROPIC_API_KEY`). The
`flyte-sdk-agent` skill is a supplement.

```python
from flyte.ai.agents import Agent

agent = Agent(
    name="order-helper",
    instructions="Look up the order before answering. Open a ticket only when a problem is reported.",
    model="claude-haiku-4-5",
    tools=[look_up_order, open_support_ticket],  # ordinary @env.task steps
    max_turns=8,
)


@env.task(report=True)
async def ask_order_helper(message: str) -> str:
    result = await agent.run.aio(message)
    if result.error:
        raise RuntimeError(result.error)
    return result.summary
```

Keep the fixed
parts (trigger, fetching data, approval, posting the result) as ordinary steps around it. An
agent needs a language model API key stored as a secret; ask for it before building. When in
doubt, ask: "Is it always the same steps, or does it decide as it goes?"

## Building it

The most common flow: a schedule, a connector call to get items, a loop with a condition, a
summary at the end. Save as `open_orders_flow.py`.

```python
from datetime import datetime

import flyte

env = flyte.TaskEnvironment(
    name="open_orders_flow",
    image=flyte.Image.from_debian_base(),
    resources=flyte.Resources(cpu=1, memory="500Mi"),
)


@env.task(retries=3)  # the action's retry policy
async def list_open_orders() -> list[dict[str, str]]:
    # SAMPLE DATA until the real orders system is reachable. The real step calls that system's
    # API through a connection (reference/power-automate/patterns.md, pattern 5).
    return [{"id": "SO-1001", "amount": "1800"}, {"id": "SO-1002", "amount": "120"}]


@env.task
async def flag_large_order(order: dict[str, str], threshold: float) -> str:
    if float(order["amount"]) > threshold:  # Condition
        return f"{order['id']}: needs review"
    return f"{order['id']}: ok"


@env.task
async def send_summary(lines: list[str]) -> str:
    summary = "\n".join(lines)
    print(summary)  # replace with the real email or Teams call
    return summary


# The flow itself. The trigger is the schedule: every weekday at 07:00.
@env.task(
    triggers=flyte.Trigger(
        "weekdays_7am",
        flyte.Cron("0 7 * * 1-5", timezone="America/New_York"),
        inputs={"trigger_time": flyte.TriggerTime},
    )
)
async def open_orders_flow(trigger_time: datetime, threshold: float = 1000.0) -> str:
    orders = await list_open_orders()
    lines = [await flag_large_order(order, threshold) for order in orders]  # Apply to each
    return await send_summary([f"Open orders at {trigger_time:%Y-%m-%d %H:%M}"] + lines)
```

Rules the skeleton shows: one `TaskEnvironment` per flow, named after the flow; every package a
step imports is listed in `with_pip_packages` and also installed locally (`uv add <package>`);
inputs and outputs carry type hints; use `str` for values that may be empty rather than `None`.

Run it, in this order, from the folder that holds `.flyte/config.yaml`:

```bash
# 1. Locally (the test pane).
flyte run --local open_orders_flow.py open_orders_flow --trigger_time 2026-12-04T07:00:00

# 2. On Union. Prints the run link.
flyte run open_orders_flow.py open_orders_flow --trigger_time 2026-12-04T07:00:00

# 3. Turn the schedule on (publish). Only when the user wants it live.
flyte deploy open_orders_flow.py env
```

After step 2, check the result yourself before reporting: `flyte get run <run>` for the status,
`flyte get logs <run>` for the output, `flyte get io <run>` for inputs and outputs. If a
step needs a connection, ask the user for the name of its secret, or ask them to create it with
`flyte create secret <NAME>` (they are prompted for the value), and wait. The project and domain
come from the user's Flyte configuration; never hard-code them. Pause a schedule with
`flyte update trigger weekdays_7am open_orders_flow.open_orders_flow --deactivate`; remove it
with `flyte delete trigger weekdays_7am open_orders_flow.open_orders_flow`. A failed run is
resubmitted with `flyte rerun <run> --recover`, which keeps the steps that already succeeded.

## When to open the reference files

- `reference/power-automate/concept-map.md`: the user uses a Power Automate term that is not in the table above, or asks "what happens to X".
- `reference/power-automate/patterns.md`: before writing any flow; it holds tested code for schedules, manual and HTTP triggers, new-item checks, connections, conditions, Apply to each, run after, Do until, approvals, child flows and web pages.
- `reference/power-automate/no-equivalent.md`: the request touches desktop flows, machines, approvals in Teams or Outlook, connector triggers, DLP, gateways, work queues, AI Builder, process mining or licensing.

## Grounding

- Writing the Union code: this guide translates; the Flyte skills hold the implementation detail. When they are installed, load the one for the job before writing code that goes beyond the patterns here: `flyte-sdk-author` (tasks and workflows), `flyte-sdk-ship` (images and packages), `flyte-sdk-run` (running, logs, results), `flyte-sdk-data` (fan-out and data steps), `flyte-sdk-app` (web services and chat pages), `flyte-sdk-agent` (a supplement for agents). They may be listed with a `flyte:` prefix. Agents are built with `flyte.ai.agents.Agent`; where `flyte-sdk-agent` differs, follow `flyte.ai.agents.Agent`.
- Power Automate documentation: https://learn.microsoft.com/en-us/power-automate/
- Union documentation: https://www.union.ai/docs/v2/union/user-guide/ (index for language models: https://www.union.ai/docs/v2/union/llms.txt)
- Check before you write. Before using anything from the Flyte SDK (a function, a class or an argument of the `flyte` Python package, such as `flyte.Trigger` or `@env.task(retries=...)`, or a `flyte` command-line command), check that it exists and how it is called: search the `flyte-docs` MCP server, or inspect the installed package (`python -c "import flyte, inspect; print(inspect.signature(flyte.Trigger))"`, `flyte <command> --help`). The code in this guide was run on flyte 2.13.6; if the installed package and this guide disagree, trust the installed package. Do not rely on memory of Flyte 1 (`flytekit`).
