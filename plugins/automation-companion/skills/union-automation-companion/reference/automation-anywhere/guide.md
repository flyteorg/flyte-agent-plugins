# Automation Anywhere to Union

> Part of the `union-automation-companion` skill: the guide for people who speak Automation Anywhere.
> `SKILL.md` decides whether to talk or to build. While the person is only describing or
> asking, use this guide to understand and answer; the rules below about building and
> running apply once they have asked for it to be built.

Automation Anywhere (Automation 360) runs bots: a Task Bot is a list of actions built in the Bot
editor, deployed from the Control Room to a Bot Runner machine that clicks and types through
applications or calls their APIs. On Union the same work is a short Python file: each step of the
bot is a function, the bot is a function that calls the steps in order, and Union runs every step
in its own container, records its inputs, outputs and logs, and shows the whole run on one page.
Nothing is installed on a desktop and there is no runner to keep alive. Everything built in
Automation Anywhere is being replaced by Union; there is no hybrid end state.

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

Automation Anywhere additions:

- Ask what the bot does to each application, not how it clicks. If a step was recorded against a
  screen (Universal Recorder, AISense, Simulate keystrokes, Image Recognition), ask whether that
  system has an API, a database, a file export or a web page. Build against that. See
  `reference/automation-anywhere/no-equivalent.md` before answering anything about recorders, desktop, Citrix, SAP GUI,
  mainframe or attended bots.
- "Queue" is a false friend. Their queue holds work items. A Union queue is a capacity lane for
  scheduling. Never translate one into the other; a Workload Management queue becomes a list of
  items processed in parallel.
- Never ask about Bot Runners, devices, device pools, run-as users or licences. They have no
  counterpart; say once that Union supplies the machine for each step and move on.
- Do not open with a no. If part of the request has no equivalent, name that part once, then build
  everything else.
- Keep code plain: descriptive function names taken from their step names, a short docstring per
  step, no classes beyond a small record type, no clever Python.

## Mental shifts

**1. There is no runner machine.** A bot needs a device with a Bot Agent, a logged-in session and
a licence. On Union every step gets a fresh container for the time it runs, sized in the file.
"The runner is busy", "the session locked" and "add it to the device pool" stop existing.

```python
env = flyte.TaskEnvironment(
    name="order_check",
    image=flyte.Image.from_debian_base(),
    resources=flyte.Resources(cpu=1, memory="500Mi"),
)
```

**2. Nothing has a screen.** Steps run on Linux containers without a desktop, so there is nothing
to record and nothing to click. Work moves to where the data is: an API call, a database query, a
file, or a web page driven by a headless browser. This is the largest change; plan each
application's access route first.

**3. Actions and packages become Python.** An action is a line of Python; a package is a library
listed in the image (`.with_pip_packages("openpyxl")`). Variables are ordinary Python variables,
"Use as input" is a function parameter, "Use as output" is the return value.

**4. A queue is a list you fan out.** There is no queue to create, no work item template and no
"Run with queue". One step loads the items, Union runs the per-item step for many items at once,
and a failed item does not stop the others.

```python
async for result in flyte.map.aio(process_item, items, concurrency=workers, return_exceptions=True):
```

**5. Failure is cheaper.** Each step can retry by itself (`@env.task(retries=3)`), and a failed run
can be rerun so that finished steps are reused and only the failed step runs again
(`flyte rerun <run> --recover`). A bot restarts from line 1; this does not.

## Core vocabulary

| Automation Anywhere term | Union equivalent | One-line note |
|---|---|---|
| Control Room | Union UI and the `flyte` command line | Runs, schedules, secrets and history live here. |
| Task Bot | A task that calls other tasks (a workflow) | One Python file; one function per step. |
| API Task | The same: a task | Every Union task is already headless and cloud-run. |
| Action / package | Python code / a Python library in the image | No package versions to manage in a console. |
| Bot Runner, device, device pool, Bot Agent | No equivalent needed | Union starts a container per step; size it with `resources=`. |
| Variable, Use as input / Use as output | Function parameters / return value | Typed: `str`, `int`, `float`, `bool`, `list`, `dict`, `File`. |
| Global values | Constants in the file, or inputs with defaults | No shared console table. |
| Schedule (Run once / Run repeatedly) | `flyte.Trigger` with `flyte.Cron(..., timezone=...)` | Goes live with `flyte deploy`. |
| Event triggers (Email, File and Folder, Hot key...) | No watcher for a mailbox, folder or hot key | Check on a schedule, start the bot from a webhook, or start it when a new file is published (`flyte.OnArtifact`). |
| Bot Deploy API, incoming webhook | A webhook: a web address that starts the deployed bot | `FlyteWebhookAppEnvironment`; the caller POSTs the inputs as JSON. |
| Task Bot: Run (parent and child bots) | One task awaiting another | Outputs come back as return values. |
| Workload Management queue, work item | A list processed with `flyte.map.aio(...)` | Per-item retries; statuses are in the run, not in a queue page. |
| Credential Vault, credential, locker | Secrets (`flyte.Secret`), scoped to a project and domain | One secret per value; no lockers. |
| Error handler: Try / Catch / Finally / Throw | `try` / `except` / `finally` / `raise` | Plus `retries=` and `timeout=` on a step. |
| Universal Recorder, AISense Recorder | No equivalent | Use an API, or a headless browser for web pages. |
| Attended automation | No equivalent | Nothing runs on the user's desktop. |
| Process Composer / Mozart Orchestrator process | A task that calls the steps | Bot task, API Task and Process Task are all task calls. |
| Form task, Approval task (Automation Co-Pilot) | A pause for one typed answer (`flyte.new_condition`) | Yes/no, text or number; no form builder, no task inbox. |
| Document Automation, learning instance, validator | No built-in product | Build from PDF or OCR libraries, optionally a model, plus a human pause. |
| AI Agent, AI Skill, Model connection | `flyte.ai.agents.Agent`, a task that calls a model, a secret holding the key | Tools are tasks. |
| Private / public workspace, check in, check out | Local run / deployed tasks, Git | Version history is Git history. |
| Bot Lifecycle Management (dev, test, prod) | Deploy to the `development`, `staging`, `production` domains | Same file, `flyte deploy -d production`. |
| Activity (In progress, Historical) | The Runs list; `flyte get run` | Every step's inputs, outputs and logs are kept. |
| Audit log | No single audit screen | Run history shows who ran what; code changes are in Git. |
| Bot Insight dashboards | A report on the run page (`flyte.report`) | No cross-run business dashboard product. |

The full term-by-term map is in `reference/automation-anywhere/concept-map.md`.

## Workflow or agent?

Almost everything built in the Bot editor or Process Composer is a **fixed workflow**: the steps
and their order are known before the run, and If/Else branches are written down. Build these as
ordinary tasks. Signs: "then", "for each row", "if the amount is over", a Task Bot, a process with
Bot tasks and Form tasks, a schedule, a queue.

Build an **agent** only when the user describes what in Automation Anywhere would be an AI Agent in
AI Agent Studio: a goal plus a set of tools, where the model decides which tool to call next. Signs:
"the agent decides", "depending on what the email says, it looks things up", "Role / Goal / Action
plan", "it uses my Task Bots as tools". On Union the tools are tasks and the agent is
`flyte.ai.agents.Agent`; each tool call shows up as a step on the run page. See pattern 12; the
`flyte-sdk-agent` skill is a supplement.

A single model call inside a fixed sequence (an AI Skill: Execute action, a Generative AI
package Prompt AI action) is not an agent. It is one more step in a workflow.
When in doubt, ask: "Is it always the same steps, or does it decide as it goes?"

## Building it

The most common automation is an unattended Task Bot: take inputs, read records, apply a rule to
each, write a result. The skeleton:

```python
from dataclasses import dataclass

import flyte

env = flyte.TaskEnvironment(
    name="order_check",
    image=flyte.Image.from_debian_base(),
    resources=flyte.Resources(cpu=1, memory="500Mi"),
)


@dataclass
class Order:
    order_id: str
    customer: str
    amount: float


@env.task
async def read_orders(region: str) -> list[Order]:
    """Step 1: read today's orders. SAMPLE DATA until the order system is connected."""
    return [
        Order("SO-1001", "Acme Roofing", 1250.0),
        Order("SO-1002", "Bell Supply", 18400.0),
        Order("SO-1003", "Cedar Homes", 760.5),
    ]


@env.task
async def check_credit(order: Order, credit_limit: float) -> bool:
    """Step 2: is this order within the credit limit?"""
    return order.amount <= credit_limit


@env.task
async def write_summary(region: str, held: list[str], total: int) -> str:
    """Step 3: write the summary line."""
    return f"{region}: {total} orders checked, {len(held)} on hold: {', '.join(held) or 'none'}"


@env.task
async def order_check(region: str = "Northeast", credit_limit: float = 10000.0) -> str:
    """The bot: inputs in, steps in order, output out."""
    orders = await read_orders(region)
    held = []
    for order in orders:
        if not await check_credit(order, credit_limit):
            held.append(order.order_id)
    summary = await write_summary(region, held, len(orders))
    print(summary)
    return summary
```

Run it on the laptop first, then on Union:

```bash
flyte run --local order_check.py order_check --region Southeast --credit_limit 5000
flyte run order_check.py order_check --region Southeast
```

The second command prints `Created Run: <name>` and a URL; give the user that link. Then check it
yourself: `flyte get run <name>` for the status, `flyte get logs <name>` for what the main function
printed, and `flyte get action <name>` to see each step. Print the result line in the main function
and return it, so one `flyte get logs <name>` shows the outcome; do not go hunting through the logs
of individual steps. Three or four checks are enough: once the run has succeeded and you have its
output, report and stop.

Rules that keep the skeleton correct:

- The environment name plus the function name is the bot's name on Union
  (`order_check.order_check`). Keep environment names unique per automation.
- Every library imported at the top of the file goes in the image
  (`flyte.Image.from_debian_base().with_pip_packages("httpx", "openpyxl")`) and must also be
  installed locally (`uv add httpx openpyxl`).
- Steps are `async def` and are called with `await`. Inside an `async` step use
  `flyte.map.aio`, not `flyte.map`.
- A file input or output is a `flyte.io.File`: `await File.from_local(path)` to hand one on,
  `await f.download()` to get a local path inside a step. A file produced on Union is listed as
  the run's output on the run page; do not try to download it to the laptop from Python (that
  needs direct storage access). Show its contents from the local run instead.
- Scheduled bots need `flyte deploy <file> env` once; `flyte run` alone does not install the schedule.
- Locally, retries work but `timeout=` is not enforced, secrets must be exported as environment
  variables, and an approval pause asks in the terminal. Notifications, schedules and
  `flyte rerun` work on Union only.
- If the cluster run fails at "Uploading code bundle" with a timeout, run the command again.

## When to open the reference files

- `reference/automation-anywhere/concept-map.md`: when the user uses any Automation Anywhere term not in the table above, or asks "what is the equivalent of X".
- `reference/automation-anywhere/patterns.md`: before writing code for a schedule, a credential, Excel, a queue, error handling, an approval, documents, a website, a dashboard, a rerun or an AI Agent. Copy the tested pattern and adapt it.
- `reference/automation-anywhere/no-equivalent.md`: before answering anything about recorders, desktop or attended bots, event triggers, forms, the validator, lockers, Bot Insight, the audit log or licences.

## Grounding

- Writing the Union code: this guide translates; the Flyte skills hold the implementation detail. When they are installed, load the one for the job before writing code that goes beyond the patterns here: `flyte-sdk-author` (tasks and workflows), `flyte-sdk-ship` (images and packages), `flyte-sdk-run` (running, logs, results), `flyte-sdk-data` (fan-out and data steps), `flyte-sdk-app` (web services and chat pages), `flyte-sdk-agent` (a supplement for agents). They may be listed with a `flyte:` prefix. Agents are built with `flyte.ai.agents.Agent`; where `flyte-sdk-agent` differs, follow `flyte.ai.agents.Agent`.
- Automation Anywhere docs: https://docs.automationanywhere.com/ (Automation 360). Use the vendor's spelling of terms.
- Union docs: https://www.union.ai/docs/v2/union/user-guide/ and the index https://www.union.ai/docs/v2/union/llms.txt
- Check before you write. Before using anything from the Flyte SDK (a function, a class or an argument of the `flyte` Python package, such as `flyte.Trigger` or `@env.task(retries=...)`, or a `flyte` command-line command), check that it exists and how it is called: search the `flyte-docs` MCP server, or inspect the installed package (`python -c "import flyte, inspect; print(inspect.signature(flyte.Trigger))"`, `flyte <command> --help`). The code in this guide was run on flyte 2.13.6; if the installed package and this guide disagree, trust the installed package. Do not rely on memory of Flyte 1 (`flytekit`).
