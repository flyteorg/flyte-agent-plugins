# Automation Anywhere patterns on Union

Twelve automations Automation Anywhere builders make most, each rebuilt on Union. Every code block
was run on flyte 2.13.6, locally and on a Union cluster unless a note says otherwise. Copy the
closest pattern and adapt names, steps and sample data to the user's automation.

How to run any of them (replace the file and function name):

```bash
flyte run --local order_check.py order_check --region Southeast     # on the laptop
flyte run order_check.py order_check --region Southeast             # on Union; prints the run link
flyte get run <run-name>                                            # status
flyte get logs <run-name>                                           # output of the main function
flyte get action <run-name>                                         # every step and its status
```

Contents: 1 Task Bot with inputs, outputs and child bots · 2 Schedule, or start from another system ·
3 Credential Vault in a REST call · 4 Loop through an Excel file · 5 Queue of work items ·
6 Error handler · 7 Failure: get told, look at history, rerun · 8 Approval by a person ·
9 Read a document, send unsure fields to a person · 10 Website without the Recorder ·
11 Dashboard for a run · 12 AI Agent with tools

---

## 1. A Task Bot with input and output variables that calls child bots

**In Automation Anywhere.** A parent Task Bot has variables marked "Use as input", runs child bots
with the Task Bot package's Run action, and receives their "Use as output" variables back. It is
checked in to the public workspace and run from the Control Room.

**On Union.** Each child bot is a function marked `@env.task`. The parent is one more such
function that calls them with `await`. Inputs are parameters (with defaults, like default variable
values); outputs are return values. A small record type (`Order`) replaces a Record variable.
Each call appears as its own step on the run page.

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

```bash
flyte run --local order_check.py order_check --region Southeast --credit_limit 5000
flyte run order_check.py order_check --region Southeast
```

---

## 2. Run the bot on a schedule, or start it from another system

**In Automation Anywhere.** Run > Schedule in the Control Room: Run once or Run repeatedly, with a
start time, frequency and Time zone. Other systems start a bot through the Bot Deploy API.

**On Union.** The schedule is written next to the bot as a `flyte.Trigger` with a `flyte.Cron`
expression and a time zone. `flyte.TriggerTime` passes the scheduled time into the bot (it arrives
in UTC). The schedule goes live when the file is deployed, and can be paused or removed from the
command line.

```python
from datetime import datetime, timezone

import flyte

env = flyte.TaskEnvironment(
    name="morning_report",
    image=flyte.Image.from_debian_base(),
    resources=flyte.Resources(cpu=1, memory="500Mi"),
)

weekdays_7am = flyte.Trigger(
    name="weekdays_7am",
    automation=flyte.Cron("0 7 * * 1-5", timezone="America/New_York"),
    inputs={"run_time": flyte.TriggerTime, "region": "Northeast"},
)


@env.task(triggers=weekdays_7am)
async def morning_report(run_time: datetime, region: str = "Northeast") -> str:
    """Runs every weekday at 7:00 New York time. run_time is the scheduled time, in UTC."""
    line = f"Morning report for {region}, scheduled for {run_time:%Y-%m-%d %H:%M}"
    print(line)
    return line


@env.task
async def morning_report_on_request(region: str = "Northeast") -> str:
    """The same bot, started on request (by hand or from a webhook) instead of by the schedule."""
    return await morning_report(datetime.now(timezone.utc), region)
```

```bash
flyte deploy morning_report.py env                                             # installs bot and schedule
flyte get trigger morning_report.morning_report                             # is it active, when did it last fire
flyte update trigger weekdays_7am morning_report.morning_report --deactivate   # pause (or --activate)
flyte delete trigger weekdays_7am morning_report.morning_report             # remove
flyte run deployed-task morning_report.morning_report --run_time 2026-12-04T07:00:00   # run it now
```

Cron in five fields: minute, hour, day of month, month, day of week. `0 7 * * 1-5` is 07:00 Monday
to Friday; `0 6 1 * *` is 06:00 on the first of each month; `*/15 * * * *` is every 15 minutes.

To start the deployed bot from another system (the Bot Deploy API or incoming webhook case), give
it a web address: a webhook. `FlyteWebhookAppEnvironment` is a ready-made small web service that may
start only the bots on its allow-list. Deploy the bot first (`flyte deploy morning_report.py env`),
then start the webhook (`python morning_report_webhook.py`, needs `uv add fastapi` locally), which
prints the address.

`morning_report_webhook.py`:

```python
import flyte
import flyte.app
from flyte.app.extras import FlyteWebhookAppEnvironment

# The web address another system calls. It can start only the bots on the allow-list.
webhook = FlyteWebhookAppEnvironment(
    name="morning-report-webhook",
    description="Starts the morning report bot from an HTTP request",
    endpoints=["health", "run_task", "get_run"],
    task_allowlist=["morning_report.morning_report_on_request"],
    resources=flyte.Resources(cpu=1, memory="512Mi"),
    scaling=flyte.app.Scaling(replicas=1),
    requires_auth=True,  # callers must be signed in to Union or send a Union API key
)

if __name__ == "__main__":
    flyte.init_from_config()
    app = flyte.serve(webhook)
    path = f"/run-task/{flyte.current_domain()}/{flyte.current_project()}/morning_report.morning_report_on_request"
    print(f"POST to {app.endpoint}{path}")
```

The caller POSTs the bot's inputs as JSON, for example `{"region": "Southeast"}`, and gets back the
run's name and link at once, not the bot's result. Inputs sent this way must be text, numbers or
true/false (a number for a `float` input is written `250.0`, not `250`); a date cannot be sent as
a date, which is why the webhook starts `morning_report_on_request` and not the scheduled bot. `GET /run/{name}` on the same address returns the status later. The
caller must authenticate: a signed-in Union user, or a Union API key sent as a bearer token (ask
the Union administrator for one). To try it from your own computer without a key:
`flyte proxy app morning-report-webhook --port 8765` (needs `uv add aiohttp`), then POST to
`localhost:8765/run-task/<domain>/<project>/morning_report.morning_report_on_request`. The webhook stays on
until stopped: `flyte update app morning-report-webhook --deactivate`, then
`flyte delete app morning-report-webhook`.

**Start when a new file is published.** Nothing watches a mailbox or a folder, but a bot can start
by itself whenever a new file is published on Union under a name. One step fetches or receives the
file and publishes it; the bot with the `flyte.OnArtifact` trigger starts once for every new
version, whoever published it (another bot, a scheduled check, or by hand with
`flyte create artifact supplier_price_file --from-file prices.csv`). Use it for "File and Folder
trigger" cases where the file is produced or collected by another bot.

```python
import tempfile

import flyte
import flyte.artifacts as artifacts
from flyte.io import File

env = flyte.TaskEnvironment(
    name="supplier_price_files",
    image=flyte.Image.from_debian_base(),
    resources=flyte.Resources(cpu=1, memory="500Mi"),
)


# The step that receives or fetches the file and publishes it under a name.
@env.task(produces_artifacts=True)
async def receive_price_file(supplier: str = "Acme Roofing") -> File:
    # SAMPLE DATA: replace with the real download from the supplier, mailbox or folder.
    with tempfile.NamedTemporaryFile("w", suffix=".csv", delete=False) as f:
        f.write(f"supplier,item,price\n{supplier},shingles,42.50\n")
    file = await File.from_local(f.name)
    return artifacts.new(file, artifacts.Metadata(name="supplier_price_file"))


# Starts by itself for every new version of "supplier_price_file".
@env.task(
    triggers=flyte.Trigger(
        name="on_new_price_file",
        automation=flyte.OnArtifact(name="supplier_price_file"),
        inputs={"price_file": flyte.TriggeredArtifact},
    )
)
async def load_price_file(price_file: File) -> str:
    async with price_file.open("rb") as fh:
        rows = bytes(await fh.read()).decode().strip().splitlines()
    result = f"loaded {len(rows) - 1} price rows"
    print(result)
    return result
```

`flyte deploy price_files.py env` switches the trigger on; `flyte run price_files.py receive_price_file`
publishes a file and `load_price_file` starts on its own. For "an email arrived", see
`no-equivalent.md`: a schedule that checks for new items every few minutes.

---

## 3. Use a credential from the Credential Vault in a REST Web Services call

**In Automation Anywhere.** A credential with attributes sits in a locker. The bot uses it through
a credential variable in a REST Web Services action (Get method, Post method) and can never print it.

**On Union.** The value is stored once as a secret. The user creates it themselves:

```bash
flyte create secret ORDERS_API_TOKEN
```

The command asks for the value, so it never appears in the chat or in the code. The file names the
secret and the step reads it from an environment variable. `retries=3` makes the call try again if
the API is briefly unavailable.

```python
import os

import flyte
import httpx

env = flyte.TaskEnvironment(
    name="credential_api",
    image=flyte.Image.from_debian_base().with_pip_packages("httpx"),
    resources=flyte.Resources(cpu=1, memory="500Mi"),
    secrets=[flyte.Secret(key="ORDERS_API_TOKEN", as_env_var="ORDERS_API_TOKEN")],
)


@env.task(retries=3)
async def call_api() -> bool:
    """REST call with the stored credential. Retried up to 3 times if the API is flaky."""
    token = os.environ["ORDERS_API_TOKEN"]  # never print this
    async with httpx.AsyncClient(timeout=30) as client:
        response = await client.get(
            "https://orders.example.com/api/status",  # ask the user for the real address
            headers={"Authorization": f"Bearer {token}"},
        )
    response.raise_for_status()  # an error status fails the step, which starts the retries
    return response.status_code == 200


@env.task
async def credential_check() -> str:
    ok = await call_api()
    return "API accepted the credential" if ok else "API rejected the credential"
```

This needs the cluster to use the real secret (`flyte run credential_api.py credential_check`). To
try it locally, export the value in the shell first: `ORDERS_API_TOKEN=... flyte run --local credential_api.py credential_check`.
A credential with several attributes (username and password) becomes one secret per attribute.
`flyte get secret` lists what exists, without values. Addresses ending in `example.com` and secret names such as `ORDERS_API_TOKEN` are placeholders. Ask the user for the real system's address and for the name of its secret (or ask them to create one with `flyte create secret <NAME>`); until then keep SAMPLE DATA in the step and say so. The project and domain come from the user's Flyte configuration (`.flyte/config.yaml`); never hard-code them.

---

## 4. Loop through the rows of an Excel file

**In Automation Anywhere.** Excel advanced: Open, Loop "For each row in worksheet", work on the
row, write a result cell, Save, Close. Needs Excel on the Bot Runner (or Excel basic without it).

**On Union.** The workbook is passed in as a file. One step reads the rows with the `openpyxl`
library (no Excel installed anywhere), one step does the work for a row, one step writes a new
workbook with a Result column. Without a file the example makes its own sample workbook.

```python
import flyte
from flyte.io import File
from openpyxl import Workbook, load_workbook

env = flyte.TaskEnvironment(
    name="excel_loop",
    image=flyte.Image.from_debian_base().with_pip_packages("openpyxl"),
    resources=flyte.Resources(cpu=1, memory="1Gi"),
)


@env.task
async def make_sample_workbook() -> File:
    """SAMPLE DATA: builds a small workbook so the example runs without a real file."""
    wb = Workbook()
    ws = wb.active
    ws.append(["Invoice", "Customer", "Amount"])
    for row in [("INV-001", "Acme Roofing", 1250.0), ("INV-002", "Bell Supply", 18400.0), ("INV-003", "Cedar Homes", 760.5)]:
        ws.append(row)
    wb.save("invoices.xlsx")
    return await File.from_local("invoices.xlsx")


@env.task
async def read_rows(workbook: File) -> list[dict[str, str]]:
    """Open the workbook and return one record per row, keyed by the header row."""
    path = await workbook.download()
    ws = load_workbook(path, read_only=True).active
    header, *rows = ws.iter_rows(values_only=True)
    return [{str(h): str(v) for h, v in zip(header, row)} for row in rows]


@env.task
async def check_row(row: dict[str, str], limit: float) -> str:
    """The work done for each row."""
    return "Needs approval" if float(row["Amount"]) > limit else "OK"


@env.task
async def write_results(rows: list[dict[str, str]], results: list[str]) -> File:
    """Write a new workbook with a Result column added."""
    wb = Workbook()
    ws = wb.active
    ws.append([*rows[0].keys(), "Result"])
    for row, result in zip(rows, results):
        ws.append([*row.values(), result])
    wb.save("invoices_checked.xlsx")
    return await File.from_local("invoices_checked.xlsx")


@env.task
async def excel_bot(workbook: File | None = None, limit: float = 10000.0) -> File:
    if workbook is None:
        workbook = await make_sample_workbook()
    rows = await read_rows(workbook)
    results = [await check_row(row, limit) for row in rows]   # Loop: for each row
    return await write_results(rows, results)
```

```bash
flyte run --local excel_bot.py excel_bot                                   # uses the sample workbook
flyte run excel_bot.py excel_bot --workbook ./invoices.xlsx --limit 1000   # uploads your file and runs on Union
```

The result workbook is the run's output and is listed on the run page. For a file people need to
receive, add a last step that delivers it (mail it, upload it to SharePoint or a shared drive
through that system's API). For hundreds of rows, process them in parallel as in pattern 5 instead
of one after another.

---

## 5. A queue of work items processed by several Bot Runners

**In Automation Anywhere.** Workload Management: a queue with a work item structure, items inserted
from a CSV or the API, "Run with queue" on a device pool, items moving through New, Active,
Completed and Failed, with Max auto retry attempt for failed ones.

**On Union.** There is no queue to set up. One step loads the items as a list; `flyte.map.aio`
runs the per-item step for up to `workers` items at once; `return_exceptions=True` keeps one bad
item from stopping the rest; `retries=1` on the item step is the auto retry. The result lists
Completed and Failed items with the error text. The `reusable=` line keeps a few containers warm so
items do not each wait for a new one (it needs the `unionai-reuse` library in the image).

```python
from dataclasses import dataclass

import flyte

env = flyte.TaskEnvironment(
    name="invoice_queue",
    image=flyte.Image.from_debian_base().with_pip_packages("unionai-reuse>=0.1.9"),
    resources=flyte.Resources(cpu=1, memory="1Gi"),
    reusable=flyte.ReusePolicy(replicas=(1, 2), idle_ttl=60, concurrency=10, scaledown_ttl=60),
)


@dataclass
class WorkItem:
    invoice_id: str
    amount: float


@env.task
async def load_work_items() -> list[WorkItem]:
    """Load the work items. SAMPLE DATA: two of them are broken on purpose."""
    items = [WorkItem(f"INV-{n:03d}", 100.0 * n) for n in range(1, 13)]
    items[3].amount = -1.0
    items[8].amount = -1.0
    return items


@env.task(retries=1)
async def process_item(item: WorkItem) -> str:
    """Process one work item. Retried once before it counts as failed."""
    if item.amount < 0:
        raise ValueError("amount is negative")
    return f"{item.invoice_id} posted"


@env.task
async def process_queue(workers: int = 4) -> dict[str, list[str]]:
    """Work through the queue, up to `workers` items at a time."""
    items = await load_work_items()
    completed, failed = [], []
    index = 0
    async for result in flyte.map.aio(process_item, items, concurrency=workers, return_exceptions=True):
        item = items[index]  # results come back in the same order as the items
        index += 1
        if isinstance(result, Exception):
            failed.append(f"{item.invoice_id}: {result}")
        else:
            completed.append(item.invoice_id)
    print(f"Completed {len(completed)}, Failed {len(failed)}")
    return {"Completed": completed, "Failed": failed}
```

```bash
flyte run invoice_queue.py process_queue --workers 4
```

Each item is a step on the run page with its own status, input and error, which is the Union view
of the queue. Items live in the run, not in a standing queue: to "add items" the loading step reads
them from where they are kept (a database table, a folder, an API). To re-process only the failed
items, see pattern 7.

---

## 6. Error handler: Try, Catch, Finally, Throw, with retry and time out

**In Automation Anywhere.** The Error handler package: Try around actions, Catch (optionally
"On error, continue with next action"), Finally, Throw. Retrying is a deployment setting
(Auto-retry), and Time out is a per-bot advanced setting.

**On Union.** The same four words exist in Python: `try`, `except`, `finally`, `raise`. Retry and
time out are set per step, on the step itself. A step that fails reaches the parent as
`flyte.errors.RuntimeUserError` (its `.code` is the original error type); a step that runs out of
time arrives as `flyte.errors.TaskTimeoutError`.

```python
import asyncio
import random
from datetime import timedelta

import flyte
import flyte.errors

env = flyte.TaskEnvironment(
    name="error_handler",
    image=flyte.Image.from_debian_base(),
    resources=flyte.Resources(cpu=1, memory="500Mi"),
)


@env.task(retries=3)
async def flaky_lookup(customer: str) -> float:
    """Fails now and then; retried up to 3 times before the error reaches the caller."""
    if random.random() < 0.3:
        raise ConnectionError("pricing service did not answer")
    return 250.0


@env.task
async def post_invoice(customer: str, amount: float) -> str:
    if amount > 1000:
        raise ValueError(f"amount {amount} is over the posting limit")
    return f"invoice posted for {customer}: {amount}"


@env.task(timeout=timedelta(seconds=20))
async def slow_export(seconds: int) -> str:
    """Stopped if it takes longer than 20 seconds."""
    await asyncio.sleep(seconds)
    return "export finished"


@env.task
async def close_session(note: str) -> str:
    print(f"closing session: {note}")
    return note


@env.task
async def invoice_bot(customer: str = "Acme Roofing", amount: float = 5000.0, export_seconds: int = 1) -> str:
    status = "ok"
    try:                                              # Try
        price = await flaky_lookup(customer)
        await post_invoice(customer, amount + price)
        await slow_export(export_seconds)
    except flyte.errors.TaskTimeoutError:             # Catch: a step ran out of time
        status = "export timed out"
    except flyte.errors.RuntimeUserError as e:        # Catch: a step raised an error
        status = f"step failed ({e.code}): {e}"
    finally:                                          # Finally: always runs
        await close_session(status)
    if status != "ok":
        raise RuntimeError(status)                    # Throw: mark the whole run as failed
    return status
```

```bash
flyte run error_handler.py invoice_bot --amount 100                        # succeeds
flyte run error_handler.py invoice_bot                                     # post_invoice fails, Finally runs, run fails
flyte run error_handler.py invoice_bot --amount 100 --export_seconds 60    # slow_export is stopped at 20 s
```

Local runs honour retries but do not enforce `timeout=`; test time outs on Union.

---

## 7. When a bot fails: get told, look at the history, rerun from the failed step

**In Automation Anywhere.** Email notification settings ("A Task Bot stops running because it is
unsuccessful"), Activity > Historical for the list of runs, and running the bot again from the top.

**On Union: get told.** A notification is attached when the bot is started. It can post to a web
address, send mail, or post to Teams or Slack. Notifications are sent for cluster runs only.

```python
import flyte
from flyte import notify
from flyte.models import ActionPhase

env = flyte.TaskEnvironment(
    name="notify_on_failure",
    image=flyte.Image.from_debian_base(),
    resources=flyte.Resources(cpu=1, memory="500Mi"),
)


@env.task
async def nightly_load(fail: bool = False) -> str:
    if fail:
        raise RuntimeError("source file was not delivered")
    return "load finished"


on_failure = notify.Webhook(
    on_phase=(ActionPhase.FAILED, ActionPhase.TIMED_OUT),
    url="https://ops.example.com/automation-alerts",  # ask the user where alerts should go
    body={"bot": "nightly_load", "run": "{{.Run.Name}}", "status": "{{.Phase}}", "error": "{{.Error}}"},
)
# Same idea for mail or Teams:
# notify.Email(on_phase=ActionPhase.FAILED, recipients=("ops@example.com",))
# notify.Teams(on_phase=ActionPhase.FAILED, webhook_url="https://...")

if __name__ == "__main__":
    import sys

    flyte.init_from_config()
    run = flyte.with_runcontext(notifications=[on_failure]).run(nightly_load, fail="fail" in sys.argv)
    print(run.url)
```

```bash
python notify_on_failure.py          # succeeds: nothing is sent
python notify_on_failure.py fail     # fails: the web address receives run name, status and error
```

A scheduled bot takes the same notification on its schedule: `flyte.Trigger(..., notifications=on_failure)`.

**On Union: rerun from the failed step.** The run page shows which step failed and why. Once the
cause is fixed, rerun with `--recover`: steps that already finished are reused, only the failed
step and what follows run again. This bot's last step fails while the ledger is "down":

```python
import os

import flyte

env = flyte.TaskEnvironment(
    name="month_end",
    image=flyte.Image.from_debian_base(),
    resources=flyte.Resources(cpu=1, memory="500Mi"),
)


@env.task
async def collect_entries(period: str) -> list[float]:
    """Step 1 (slow in real life). SAMPLE DATA."""
    print("collecting entries")
    return [1250.0, 18400.0, 760.5]


@env.task
async def reconcile(entries: list[float]) -> float:
    """Step 2."""
    print("reconciling")
    return sum(entries)


@env.task
async def post_to_ledger(period: str, total: float) -> str:
    """Step 3. SAMPLE: the ledger counts as 'down' unless LEDGER_UP=1 is set for the run."""
    if os.environ.get("LEDGER_UP") != "1":
        raise ConnectionError("ledger system is not reachable")
    return f"{period}: posted {total:,.2f}"


@env.task
async def month_end(period: str = "2026-11") -> str:
    entries = await collect_entries(period)
    total = await reconcile(entries)
    return await post_to_ledger(period, total)
```

```bash
flyte run month_end.py month_end                       # fails at post_to_ledger; note the run name
flyte rerun <run-name> --recover -e LEDGER_UP=1        # steps 1 and 2 show as RECOVERED, step 3 runs
```

`-e LEDGER_UP=1` only stands in for "the ledger is back"; with a real system you just rerun.
`flyte rerun` uses the code and inputs of the original run, so it does not pick up edited code;
after a code fix, start a new run.

**On Union: look at the history.** The Runs list in the Union UI is the Historical page. From
Python:

```python
import flyte
import flyte.remote

flyte.init_from_config()
for run in flyte.remote.Run.listall(task_name="month_end.month_end", limit=10):
    line = f"{run.name}  {run.phase.name}"
    if run.phase.name == "FAILED":
        failed_step = run.first_failure()
        line += f"  <- {failed_step.task_name}: {failed_step.error_message}"
    print(line)
```

`flyte get run --in-phase failed` gives the same list on the command line.

---

## 8. Pause for a person to approve

**In Automation Anywhere.** A process in Process Composer with an Approval task or Form task; the
request waits in Automation Co-Pilot until someone opens the task and submits.

**On Union.** The bot pauses at `flyte.new_condition` and shows a question on the run page. A
person answers there, or from the command line. The answer is one value: yes/no (`bool`), text
(`str`) or a number (`int`, `float`). If nobody answers within the time limit the bot continues
down the "nobody answered" path.

```python
from datetime import timedelta

import flyte
import flyte.errors

env = flyte.TaskEnvironment(
    name="payment_approval",
    image=flyte.Image.from_debian_base(),
    resources=flyte.Resources(cpu=1, memory="500Mi"),
)


@env.task
async def prepare_payment(vendor: str, amount: float) -> str:
    """Step 1: put the proposal together. SAMPLE DATA."""
    return f"Pay **{vendor}** USD {amount:,.2f} for invoice INV-2041"


@env.task
async def post_payment(proposal: str) -> str:
    return f"POSTED: {proposal}"


@env.task
async def record_rejection(proposal: str, reason: str) -> str:
    return f"NOT POSTED ({reason}): {proposal}"


@env.task
async def payment_approval(vendor: str = "Bell Supply", amount: float = 18400.0, wait_minutes: int = 60) -> str:
    proposal = await prepare_payment(vendor, amount)
    approval = await flyte.new_condition.aio(
        "manager_approval",
        prompt=f"### Payment approval\n{proposal}\n\nApprove this payment?",
        prompt_type="markdown",
        data_type=bool,
        timeout=timedelta(minutes=wait_minutes),
    )
    try:
        approved = await approval.wait.aio()   # the run pauses here until someone answers
    except flyte.errors.ConditionTimedoutError:
        return await record_rejection(proposal, "nobody answered in time")
    if approved:
        return await post_payment(proposal)
    return await record_rejection(proposal, "rejected by approver")
```

```bash
flyte run payment_approval.py payment_approval            # runs step 1, then waits
flyte get run --paused-only                               # which runs are waiting for someone
flyte get condition <run-name>                            # the open question and its action name
flyte signal condition <run-name> <action-name> true      # approve (false to reject)
```

Run locally, the question is asked in the terminal. There is no task inbox, no assignment to a
person or team and no multi-field form; tell the approver where to look by sending the run link in
a step before the pause (mail or Teams), and see `no-equivalent.md` for forms.

---

## 9. Read fields from a document and send unsure ones to a person

**In Automation Anywhere.** Document Automation: a learning instance extracts fields from invoices;
documents below the confidence threshold go to the validation queue and a person corrects them in
the Automation Co-Pilot validator.

**On Union.** There is no document product, so it is built from parts: a step that gets the text
out of the PDF (`pypdf`), a step that pulls the fields out with rules, and a pause (as in pattern
8) that asks a person to type any field the rules could not read. The rule step is the part to
swap for a model call when layouts vary.

```python
import re

import flyte
from flyte.io import File
from fpdf import FPDF
from pypdf import PdfReader

env = flyte.TaskEnvironment(
    name="invoice_documents",
    image=flyte.Image.from_debian_base().with_pip_packages("pypdf", "fpdf2"),
    resources=flyte.Resources(cpu=1, memory="1Gi"),
)

FIELDS = {
    "invoice_number": r"Invoice\s*(?:No\.?|Number)[:\s]+([A-Z0-9-]+)",
    "invoice_date": r"Date[:\s]+(\d{4}-\d{2}-\d{2})",
    "total": r"Total[:\s]+\$?([\d,]+\.\d{2})",
}


@env.task
async def make_sample_invoice(include_total: bool = True) -> File:
    """SAMPLE DATA: a one-page invoice PDF so the example runs without a real document."""
    pdf = FPDF()
    pdf.add_page()
    pdf.set_font("Helvetica", size=12)
    lines = ["Bell Supply Co.", "Invoice No: INV-2041", "Date: 2026-11-28"]
    if include_total:
        lines.append("Total: $18,400.00")
    for line in lines:
        pdf.cell(0, 10, line, new_x="LMARGIN", new_y="NEXT")
    pdf.output("invoice.pdf")
    return await File.from_local("invoice.pdf")


@env.task
async def read_document(document: File) -> str:
    """Get the text out of the PDF."""
    path = await document.download()
    return "\n".join(page.extract_text() for page in PdfReader(path).pages)


@env.task
async def extract_fields(text: str) -> dict[str, str]:
    """Pull the fields out with rules. A field that is not found comes back empty."""
    found = {}
    for name, pattern in FIELDS.items():
        match = re.search(pattern, text)
        found[name] = match.group(1) if match else ""
    return found


@env.task
async def post_invoice(fields: dict[str, str]) -> str:
    return f"posted {fields['invoice_number']} dated {fields['invoice_date']} for {fields['total']}"


@env.task
async def invoice_intake(include_total: bool = True) -> str:
    document = await make_sample_invoice(include_total)
    text = await read_document(document)
    fields = await extract_fields(text)
    for name, value in fields.items():
        if not value:   # validation: a person fills in what the rules could not read
            question = await flyte.new_condition.aio(
                f"validate_{name}",
                prompt=f"Could not read **{name}** from the invoice. Text found:\n\n{text}\n\nType the value.",
                prompt_type="markdown",
                data_type=str,
            )
            fields[name] = await question.wait.aio()
    return await post_invoice(fields)
```

```bash
flyte run --local documents.py invoice_intake                 # every field is found, no pause
flyte run documents.py invoice_intake --no-include_total      # total is missing: the run waits for a person
flyte get condition <run-name>
flyte signal condition <run-name> <action-name> "18,400.00"
```

Scanned images need a text-recognition library or service in the reading step; this example reads
PDFs that contain text. Nothing here learns from corrections.

---

## 10. Automate a website without the Recorder

**In Automation Anywhere.** The Universal Recorder captures clicks and typing in a browser; the bot
replays them on a Bot Runner.

**On Union.** There is no recorder. For web pages, a step drives a headless browser (Playwright
with Chromium) inside its container: open the page, fill fields by their names, click, read the
result, keep a screenshot. The fields are addressed in code rather than captured by pointing; ask
the user for the page address and what they type where, then inspect the page to find the field
names. Prefer the system's API when it has one.

```python
import flyte
from flyte.io import File
from playwright.async_api import async_playwright

env = flyte.TaskEnvironment(
    name="web_form",
    image=(
        flyte.Image.from_debian_base()
        .with_pip_packages("playwright")
        .with_env_vars({"PLAYWRIGHT_BROWSERS_PATH": "/opt/browsers"})
        .with_commands(["playwright install --with-deps chromium", "chmod -R a+rx /opt/browsers"])
    ),
    resources=flyte.Resources(cpu=1, memory="2Gi"),
)


@env.task
async def submit_order_form(customer: str, phone: str, comments: str) -> tuple[dict[str, str], File]:
    """Open the web form, type the values, submit, read the confirmation, keep a screenshot."""
    async with async_playwright() as p:
        browser = await p.chromium.launch(args=["--no-sandbox"])
        page = await browser.new_page()
        await page.goto("https://portal.example.com/order-form")  # ask for the real page; the field names below are examples
        await page.fill("input[name=custname]", customer)
        await page.fill("input[name=custtel]", phone)
        await page.check("input[name=size][value=medium]")
        await page.fill("textarea[name=comments]", comments)
        await page.click("button")
        await page.wait_for_load_state("networkidle")
        confirmation = await page.evaluate("() => JSON.parse(document.body.innerText).form")
        await page.screenshot(path="confirmation.png")
        await browser.close()
    return confirmation, await File.from_local("confirmation.png")


@env.task
async def web_order(customer: str = "Acme Roofing", phone: str = "555-0100") -> dict[str, str]:
    confirmation, screenshot = await submit_order_form(customer, phone, "SAMPLE order, please ignore")
    print(confirmation)
    return confirmation
```

```bash
flyte run web_form.py web_order --customer "Acme Roofing"
```

The image line installs the browser; the first run takes a few minutes while the image is built.
Keep `--no-sandbox` and at least 2Gi of memory. This pattern was proven on Union only. It reaches
web pages the cluster can reach; it does not reach desktop applications, Citrix or SAP GUI (see
`no-equivalent.md`).

---

## 11. A dashboard for the run

**In Automation Anywhere.** Bot Insight: variables tagged with the Analyze package's Open and Close
actions feed a business dashboard.

**On Union.** A step marked `report=True` publishes a page of HTML to the run: totals, a table, a
chart. It is one report per run, shown on that step in the run page.

```python
import flyte
import flyte.report

env = flyte.TaskEnvironment(
    name="run_dashboard",
    image=flyte.Image.from_debian_base(),
    resources=flyte.Resources(cpu=1, memory="500Mi"),
)


@env.task
async def process_invoices() -> list[dict[str, str]]:
    """SAMPLE DATA: the outcome of each invoice."""
    return [
        {"invoice": "INV-001", "status": "Completed", "amount": "1250.00"},
        {"invoice": "INV-002", "status": "Failed", "amount": "18400.00"},
        {"invoice": "INV-003", "status": "Completed", "amount": "760.50"},
    ]


@env.task(report=True)
async def publish_dashboard(results: list[dict[str, str]]) -> int:
    """Shows a summary table on the run page."""
    done = [r for r in results if r["status"] == "Completed"]
    total = sum(float(r["amount"]) for r in done)
    rows = "".join(f"<tr><td>{r['invoice']}</td><td>{r['status']}</td><td>{r['amount']}</td></tr>" for r in results)
    await flyte.report.replace.aio(
        f"<h2>Invoice run</h2><p>{len(done)} of {len(results)} completed, USD {total:,.2f} posted</p>"
        f"<table border='1' cellpadding='6'><tr><th>Invoice</th><th>Status</th><th>Amount</th></tr>{rows}</table>"
    )
    await flyte.report.flush.aio()
    return len(done)


@env.task
async def invoice_run() -> int:
    return await publish_dashboard(await process_invoices())
```

```bash
flyte run run_dashboard.py invoice_run
```

There is no dashboard across runs. For that, have a final step write the numbers to a database or
BI tool the business already uses.

---

## 12. An AI Agent that chooses its own tools

**In Automation Anywhere.** AI Agent Studio: an AI Agent with a Role, Goal and Action plan, a Model
connection, and tools (Task Bots, API Tasks, AI Skills) it decides to call.

**On Union.** The tools are ordinary tasks with a clear docstring (the model reads it to decide
when to use the tool). `flyte.ai.agents.Agent` holds the instructions, the model name and the tool
list. The model connection is a secret holding the provider's API key plus the `litellm` library.
Every tool call appears as a step on the run page with its inputs and outputs.

```python
import flyte
from flyte.ai.agents import Agent

env = flyte.TaskEnvironment(
    name="support_agent",
    image=flyte.Image.from_debian_base().with_pip_packages("litellm"),
    resources=flyte.Resources(cpu=1, memory="1Gi"),
    secrets=[flyte.Secret(key="ANTHROPIC_API_KEY", as_env_var="ANTHROPIC_API_KEY")],
)


@env.task
async def look_up_order(order_id: str) -> dict[str, str]:
    """Look up an order by its id. Returns status, carrier and promised date."""
    orders = {"SO-1002": {"status": "delayed", "carrier": "XPO", "promised": "2026-12-01"}}  # SAMPLE DATA
    return orders.get(order_id, {"status": "not found", "carrier": "", "promised": ""})


@env.task
async def open_ticket(order_id: str, reason: str) -> str:
    """Open a follow-up ticket for an order. Returns the ticket number."""
    return f"TCK-{abs(hash(order_id + reason)) % 10000:04d}"  # SAMPLE: no real ticket system


agent = Agent(
    name="order-helper",
    instructions="You answer questions about customer orders. Look the order up first. "
    "If it is delayed, open a ticket and say so. Answer in two sentences.",
    model="claude-haiku-4-5",
    tools=[look_up_order, open_ticket],
    max_turns=6,
)


@env.task
async def answer_question(question: str = "Where is order SO-1002?") -> str:
    result = await agent.run.aio(question)
    if result.error:
        raise RuntimeError(result.error)
    return result.summary
```

```bash
flyte create secret ANTHROPIC_API_KEY   # the user does this once
flyte run support_agent.py answer_question --question "Where is order SO-1002?"
```

Proven on Union only (a local run needs the key exported as `ANTHROPIC_API_KEY`). Use this only
when the model must decide the steps; a fixed sequence with one model call in it is a normal
workflow with one step that calls the model.
