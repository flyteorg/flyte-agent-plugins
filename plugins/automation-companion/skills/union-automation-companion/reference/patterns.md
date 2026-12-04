# Patterns: building and running in plain words

For a person with no source tool, and for running what already exists whatever tool the person
came from: the shape every automation starts from, one complete automation that uses every part of
the sketch, and what to do for each thing a person can say. All code was run as shown on this
computer and on Union (flyte 2.13.6), except for two addresses, which are placeholders here.

Placeholders to replace by asking the person: the two `example.com` addresses and the two key
names. Until they answer, keep SAMPLE DATA in the step and say so.

## The shape

The sketch on top, one function per step, one function that calls the steps in order, prints the
result and returns it.

```python
"""Supplier totals

When:  only when asked
Does:  read the invoice export, add up the amounts per supplier
Tells: the totals, here in the chat
"""

import flyte

env = flyte.TaskEnvironment(
    name="supplier_totals",
    image=flyte.Image.from_debian_base(),
    resources=flyte.Resources(cpu=1, memory="500Mi"),
)


@env.task
async def read_invoices() -> list[dict[str, str]]:
    """Step 1: read the invoice export. SAMPLE DATA until the real export is connected."""
    return [
        {"supplier": "Acme Roofing", "amount": "1250.00"},
        {"supplier": "Bell Supply", "amount": "18400.00"},
        {"supplier": "Acme Roofing", "amount": "760.50"},
    ]


@env.task
async def total_per_supplier(invoices: list[dict[str, str]]) -> dict[str, float]:
    """Step 2: add up the amounts per supplier."""
    totals: dict[str, float] = {}
    for invoice in invoices:
        totals[invoice["supplier"]] = totals.get(invoice["supplier"], 0.0) + float(invoice["amount"])
    return totals


@env.task
async def supplier_totals() -> str:
    """The automation: the steps in order. Prints and returns the result."""
    invoices = await read_invoices()
    totals = await total_per_supplier(invoices)
    result = "\n".join(f"{supplier}: {total:,.2f}" for supplier, total in sorted(totals.items()))
    print(result)
    return result
```

```bash
flyte run --local supplier_totals.py supplier_totals    # on this computer
flyte run supplier_totals.py supplier_totals            # on Union: prints "Created Run: <name>" and the link
flyte get run <name>                                    # has it finished?
flyte get logs <name>                                   # what the automation printed
```

Rules that keep it correct:

- Write Flyte 2 only: `import flyte`, `flyte.TaskEnvironment`, `@env.task`. Never `flytekit`,
  `@workflow` or `@dynamic`. One task per step, so the run page mirrors the steps they described.
- Name the environment after the automation and keep it unique; the automation is
  `<environment>.<function>` on Union (`supplier_totals.supplier_totals`).
- Every library imported at the top goes in the image (`.with_pip_packages("httpx")`) and is
  installed locally (`uv add httpx`).
- Steps are `async def` and are called with `await`. Do not return `None` inside a `dict` or `list`.
- Project and domain come from the person's Flyte configuration (`.flyte/config.yaml`). Never
  hard-code them. If there is no configuration, ask for the organization's address and run
  `flyte create config --endpoint <address> --project <project> --domain development`.
- `flyte run` alone does not switch a schedule on; only `flyte deploy` does.
- On this computer, keys must be exported as environment variables, an approval asks in the
  terminal, and time limits, alerts and schedules do nothing. They work on Union.
- Say it works only after the run on Union succeeded. Three or four checks are enough; then report
  and stop. If the upload times out at "Uploading code bundle", run the command again.
- Beyond these patterns, use the Flyte skills when installed (possibly with a `flyte:` prefix):
  `flyte-sdk-author`, `-ship`, `-run`, `-data`, `-app`; for something that decides as it goes,
  `flyte.ai.agents.Agent` and `flyte-sdk-agent`.

## Every part in one automation

`invoice_run.py`:

```python
"""Invoice run

When:  every weekday at 7:00 Chicago time
Does:  fetch the open invoices from the supplier portal, check each one, add up the good ones;
       ask a person before posting a total over 50,000 (no answer in 60 minutes: do not post)
Tells: the AP channel, after every run; the same channel when a run fails
"""

import os
from dataclasses import dataclass
from datetime import timedelta

import flyte
import flyte.errors
import httpx
from flyte import notify
from flyte.models import ActionPhase

PORTAL_URL = "https://portal.example.com/api/open-invoices"
ALERT_URL = "https://alerts.example.com/teams-webhook"

env = flyte.TaskEnvironment(
    name="invoice_run",
    image=flyte.Image.from_debian_base().with_pip_packages("httpx"),
    resources=flyte.Resources(cpu=1, memory="500Mi"),
    # KEYS: stored on Union under these names. The code only ever uses the name.
    secrets=[
        flyte.Secret(key="SUPPLIER_PORTAL_KEY", as_env_var="SUPPLIER_PORTAL_KEY"),
        flyte.Secret(key="AP_CHANNEL_WEBHOOK", as_env_var="AP_CHANNEL_WEBHOOK"),
    ],
)

# WHEN: the schedule. TELLS (failure): who hears about a scheduled run that fails or runs too long.
weekdays_7am = flyte.Trigger(
    name="weekdays_7am",
    automation=flyte.Cron("0 7 * * 1-5", timezone="America/Chicago"),
    notifications=notify.Teams(
        on_phase=(ActionPhase.FAILED, ActionPhase.TIMED_OUT),
        webhook_url=ALERT_URL,
        title="Invoice run {{.Run.Name}} did not finish",
        message="{{.Phase}}: {{.Error}}",
    ),
)


@dataclass
class Invoice:
    invoice_id: str
    supplier: str
    amount: float


# DOES, with a login: try again up to 3 times if the portal does not answer.
@env.task(retries=3)
async def fetch_open_invoices() -> list[Invoice]:
    """Step 1: fetch the open invoices from the supplier portal."""
    key = os.environ["SUPPLIER_PORTAL_KEY"]  # never print this
    async with httpx.AsyncClient(timeout=30) as client:
        response = await client.get(PORTAL_URL, headers={"Authorization": f"Bearer {key}"})
    response.raise_for_status()
    # SAMPLE DATA until the portal's real answer is mapped.
    return [
        Invoice("INV-001", "Acme Roofing", 1250.0),
        Invoice("INV-002", "Bell Supply", 18400.0),
        Invoice("INV-003", "Cedar Homes", -40.0),
        Invoice("INV-004", "Acme Roofing", 760.5),
    ]


# DOES: stop a single check that takes longer than 5 minutes.
@env.task(timeout=timedelta(minutes=5))
async def check_invoice(invoice: Invoice) -> float:
    """Step 2, once per invoice: return the amount if the invoice is good."""
    if invoice.amount <= 0:
        raise ValueError(f"{invoice.invoice_id}: amount must be above zero")
    return invoice.amount


# TELLS: send the result somewhere.
@env.task(retries=3)
async def tell_channel(message: str) -> None:
    """Last step: post the result to the channel."""
    async with httpx.AsyncClient(timeout=30) as client:
        response = await client.post(os.environ["AP_CHANNEL_WEBHOOK"], json={"text": message})
    response.raise_for_status()


@env.task(triggers=weekdays_7am)
async def invoice_run(ask_above: float = 50000.0, wait_minutes: int = 60) -> str:
    """The automation: the steps in order. Prints and returns the result."""
    invoices = await fetch_open_invoices()

    # DOES, for all of them: at most 10 at once, and one bad invoice does not stop the rest.
    total, failed = 0.0, []
    checks = flyte.map.aio(check_invoice, invoices, concurrency=10, return_exceptions=True)
    position = 0
    async for amount in checks:
        if isinstance(amount, Exception):
            failed.append(invoices[position].invoice_id)
        else:
            total += amount
        position += 1
    summary = f"{len(invoices) - len(failed)} invoices, total {total:,.2f}, failed: {', '.join(failed) or 'none'}"

    # DOES, with a person in charge: pause and ask. No answer in time means no.
    decision = "posted"
    if total > ask_above:
        approval = await flyte.new_condition.aio(
            "approve_posting",
            prompt=f"### Post this invoice run?\n{summary}",
            prompt_type="markdown",
            data_type=bool,
            timeout=timedelta(minutes=wait_minutes),
        )
        try:
            if not await approval.wait.aio():
                decision = "NOT posted (rejected)"
        except flyte.errors.ConditionTimedoutError:
            decision = "NOT posted (nobody answered in time)"

    result = f"Invoice run {decision}: {summary}"
    await tell_channel(result)
    print(result)
    return result
```

Parts are marked in the comments: `WHEN`, `DOES`, `TELLS`, `KEYS`. Take the parts the sketch
needs; leave the rest out.

## "It needs a login" · keys

The person stores the value once, themselves. The command asks for the value, so it never appears
in the chat or the code:

```bash
flyte create secret SUPPLIER_PORTAL_KEY
flyte get secret                          # what exists, without values
```

Name the key in `secrets=[...]` on the environment and read it with `os.environ[...]` inside the
step. A login with a user name and a password is two keys. To try the automation on this computer,
the person exports the value in their own shell first; do not put it on a command line you run.
`retries=3` on the step makes it try again when the system does not answer.

## "Send it to…" · the result

A last step (`tell_channel`) posts the message. A Teams or Slack incoming-webhook address is
private, so it is stored as a key like any other. Keep the message short: the outcome, the
numbers, and what failed. Ask before sending to a real channel for the first time.

## "Tell me when it fails" · alerts

On a schedule, the alert is part of the schedule (`notifications=` on the `flyte.Trigger`). It
needs the address written in the file; it cannot read a key. `notify.Slack(on_phase=..., webhook_url=...)`
and `notify.Email(on_phase=..., recipients=("ap@example.com",))` take the place of `notify.Teams`.
Runs started by hand with `flyte run` send no alert. Alerts are sent from Union only.

## "For all of them" · many items at once

`flyte.map.aio(step, items, concurrency=10, return_exceptions=True)` runs the step once per item,
at most 10 at a time, and hands back either the result or the error for each item, in the order of
the items. Collect the failed ones and report them; do not let one stop the rest. The person sees
one box per item on the run page.

## "Ask me before…" · approvals

`flyte.new_condition.aio(...)` pauses the run and shows the question on the run page. The answer is
one value: yes/no (`bool`), text (`str`) or a number. Always set `timeout=` and decide with the
person what happens when nobody answers; the safe default is "do not do it".

```bash
flyte get run --paused-only                              # runs waiting for a person
flyte get condition <run>                                # the open question and its action name
flyte signal condition <run> <action-name> true          # yes (false for no)
```

Answer an approval yourself only when the person tells you to, for that run. There is no inbox and
nobody is assigned: tell the approver where to look by sending the link to the run.

## "Keep doing it" · the schedule

The schedule is the `flyte.Trigger` next to the automation. Cron has five fields: minute, hour, day
of month, month, day of week. `0 7 * * 1-5` is 7:00 Monday to Friday; `0 6 1 * *` is 6:00 on the
first of the month; `*/15 * * * *` is every 15 minutes. Always pass `timezone=`.

```bash
flyte deploy invoice_run.py env                                           # switches the schedule on
flyte get trigger invoice_run.invoice_run                                 # is it on?
flyte update trigger weekdays_7am invoice_run.invoice_run --deactivate    # pause (--activate to resume)
flyte delete trigger weekdays_7am invoice_run.invoice_run                 # remove the schedule
flyte run deployed-task invoice_run.invoice_run                           # run it now
```

After switching it on, tell the person in words when it runs ("every weekday at 7:00 Chicago time,
next on Monday") and that saying "pause it" stops it. To build with a schedule in the file but not
switched on, do not deploy: `flyte run` never switches a schedule on.

Nothing watches a mailbox, a folder or a table. "When an email arrives" becomes "check every few
minutes for new ones"; say so in one sentence.

## "What ran? What failed? What needs me?"

Answer with three short lists: waiting for an approval, failed (which step, why), ran fine. Each
line: what it is, when, and the link. Lead with what needs the person. Run this as it is; do not
parse the `flyte get` tables, and do not use `-of json` (its output is not valid JSON).

```python
"""What ran in the last 24 hours: waiting for an approval, failed (with the step and the reason), ran fine."""

from datetime import datetime, timedelta, timezone

import flyte
import flyte.remote
from flyte.models import ActionPhase

flyte.init_from_config()
since = datetime.now(timezone.utc) - timedelta(hours=24)
waiting, failed, fine = [], [], []
for run in flyte.remote.Run.listall(sort_by=("created_at", "desc"), limit=200):
    started = run.action.start_time
    if started is None or started < since:
        continue
    line = f"{run.action.task_name}  {started:%Y-%m-%d %H:%M} UTC  {run.url}"
    if run.phase == ActionPhase.PAUSED:
        waiting.append(line)
    elif run.phase in (ActionPhase.FAILED, ActionPhase.TIMED_OUT):
        step = run.first_failure()
        why = f"{step.task_name}: {(step.error_message or '').splitlines()[0][:200]}" if step else run.phase.value
        failed.append(f"{line}\n    {why}")
    elif run.phase == ActionPhase.SUCCEEDED:
        fine.append(line)

for title, lines in (("WAITING FOR AN APPROVAL", waiting), ("FAILED", failed), ("RAN FINE", fine)):
    print(f"\n{title} ({len(lines)})")
    print("\n".join(lines[:20]) or "  none")
```

```bash
flyte get run --paused-only --limit 20     # the authority on what is waiting for a person
flyte get trigger                          # which schedules exist and whether they are on
```

Give times in the person's time zone, group repeats of the same automation into one line, and
leave out runs that failed but ran fine on a later try unless they ask.

## "Why did it fail?" and "fix it and carry on"

```bash
flyte get action <run>                # the steps and which one failed
flyte get logs <run> <action-name>    # that step's output and error
```

Say which step broke and why, in two sentences, with the link. Then:

- The cause was outside the code (a system was down, a key was wrong, a file was late): once it is
  fixed, `flyte rerun <run> --recover` starts a new run that reuses every finished step and runs
  only the failed one and what follows.
- The cause was in the code: fix the file and run it again with `flyte run`. `--recover` reuses the
  old code, so it does not pick up the fix; the finished steps run again.

## "Make it live"

Building and trying out happen in `development`. Going live is the same file deployed to
`production`: `flyte deploy --domain production invoice_run.py env`. Always ask before doing it,
say exactly what will start running and when, and check that the keys exist there too
(`flyte get secret --domain production`); keys are stored per project and domain.
