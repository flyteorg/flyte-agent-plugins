# Power Automate patterns on Union

Twelve automations Power Automate makers build most, each with the code that replaces it. Every
block was run against `flyte` 2.13.6, locally and on a Union cluster. Copy the nearest pattern,
rename the steps after the user's own actions, and replace the sample data.

How to run any of them, from the folder that holds `.flyte/config.yaml`:

```bash
flyte run --local file.py flow_name --input value   # on this computer, as a test
flyte run file.py flow_name --input value           # on Union; prints the run link
flyte deploy file.py env                            # publish; needed for schedules
```

Steps that use a secret read it from the shell in a local run: put `SECRET_NAME=value` in front
of the `flyte run --local` command. Addresses ending in `example.com` and secret names such as `SUPPLIER_API_TOKEN` are placeholders.
Ask the user for the real system's address and for the name of its secret (or ask them to create one with `flyte create secret <NAME>`); until then keep SAMPLE DATA in the step and say so. The project and domain come from the user's Flyte configuration (`.flyte/config.yaml`); never hard-code them.

Contents: 1 Scheduled cloud flow · 2 Instant cloud flow · 3 Automated cloud flow (new items) ·
4 When an HTTP request is received · 5 Connector action with a connection · 6 Condition, Switch,
variables, expressions · 7 Apply to each with Concurrency Control · 8 Scope and Configure run
after · 9 Do until · 10 Start and wait for an approval · 11 Child flows and environment
variables · 12 Desktop flow that worked on a web page

## 1. Scheduled cloud flow (Recurrence)

**In Power Automate:** a scheduled cloud flow starts with the Recurrence trigger: Interval,
Frequency, Time zone, At these hours, On these days.

**On Union:** the schedule is a `flyte.Trigger` on the flow. `flyte.Cron` takes the usual five
fields (minute, hour, day of month, month, day of week) and a time zone; `flyte.FixedRate(15)`
means "every 15 minutes". `flyte.TriggerTime` hands the scheduled time to the flow. The schedule
goes live with `flyte deploy file.py env`, is paused with
`flyte update trigger weekdays_7am daily_sales_report.daily_sales_report --deactivate` and
removed with `flyte delete trigger weekdays_7am daily_sales_report.daily_sales_report`. To test
without waiting, run the flow by hand and pass `--trigger_time 2026-12-04T07:00:00`. The
scheduled time arrives in UTC with no time zone attached; convert it before comparing it with
local dates.

```python
from datetime import datetime

import flyte

env = flyte.TaskEnvironment(
    name="daily_sales_report",
    image=flyte.Image.from_debian_base(),
    resources=flyte.Resources(cpu=1, memory="500Mi"),
)


@env.task
async def get_yesterdays_orders(run_date: datetime) -> list[float]:
    # SAMPLE DATA: replace with the real query.
    return [1250.0, 310.5, 990.0]


@env.task
async def build_report(run_date: datetime, amounts: list[float]) -> str:
    return f"{run_date:%Y-%m-%d}: {len(amounts)} orders, total {sum(amounts):.2f}"


# Recurrence: every weekday at 07:00 Eastern. trigger_time receives the scheduled time.
@env.task(
    triggers=flyte.Trigger(
        "weekdays_7am",
        flyte.Cron("0 7 * * 1-5", timezone="America/New_York"),
        inputs={"trigger_time": flyte.TriggerTime},
    )
)
async def daily_sales_report(trigger_time: datetime) -> str:
    amounts = await get_yesterdays_orders(trigger_time)
    report = await build_report(trigger_time, amounts)
    print(report)
    return report
```

## 2. Instant cloud flow (Manually trigger a flow, with inputs)

**In Power Automate:** an instant cloud flow starts from a button. "Manually trigger a flow"
asks the person for inputs: Text, Yes/No, Number, Date, File.

**On Union:** the inputs are the parameters of the flow function, with their types; a default
value makes an input optional. Start it with
`flyte run file.py request_credit_memo --customer_number C-100 --amount 250 --due 2026-12-31 --urgent`.
After `flyte deploy file.py env` the flow can also be started from its page in the Union
console, with the same inputs. A File input is a parameter of type `flyte.io.File`.

```python
from datetime import datetime

import flyte

env = flyte.TaskEnvironment(
    name="request_credit_memo",
    image=flyte.Image.from_debian_base(),
    resources=flyte.Resources(cpu=1, memory="500Mi"),
)


@env.task
async def look_up_customer(customer_number: str) -> str:
    # SAMPLE DATA: replace with the real lookup.
    return {"C-100": "Acme Roofing"}.get(customer_number, "unknown customer")


@env.task
async def create_credit_memo(customer: str, amount: float, reason: str, urgent: bool, due: datetime) -> str:
    priority = "URGENT" if urgent else "normal"
    return f"Credit memo for {customer}: {amount:.2f} ({reason}), {priority}, due {due:%Y-%m-%d}"


# The trigger inputs of the instant flow are the parameters of this function.
@env.task
async def request_credit_memo(
    customer_number: str,  # Text input
    amount: float,  # Number input
    due: datetime,  # Date input
    reason: str = "pricing error",  # Text input with a default
    urgent: bool = False,  # Yes/No input
) -> str:
    customer = await look_up_customer(customer_number)
    memo = await create_credit_memo(customer, amount, reason, urgent, due)
    print(memo)
    return memo
```

## 3. Automated cloud flow: "When an item is created", "When a new email arrives"

**In Power Automate:** an automated cloud flow starts when a connector trigger fires: a new
email, a new SharePoint item, a new file, a changed row. Most of these triggers poll the service
every few minutes behind the scenes.

**On Union:** there is no trigger that watches a system (see `no-equivalent.md`). The flow does
the polling itself: it runs every few minutes and asks for everything created since the previous
run. The window is derived from the scheduled time, so runs that overlap or start late neither
miss nor repeat items. One run handles all new items; the flow stays quiet when there
are none. Replace the sample step with the real "list items created between" call (Microsoft
Graph for a mailbox or a SharePoint list, the ERP's API, a SQL query on a created-date column).

```python
from datetime import datetime, timedelta, timezone

import flyte

POLL_MINUTES = 5

env = flyte.TaskEnvironment(
    name="new_orders_watcher",
    image=flyte.Image.from_debian_base(),
    resources=flyte.Resources(cpu=1, memory="500Mi"),
)


@env.task(retries=3)
async def get_items_created_between(start: datetime, end: datetime) -> list[dict[str, str]]:
    # SAMPLE DATA: replace with the real "list items created since" call
    # (Microsoft Graph for a mailbox or a SharePoint list, your ERP's API, a SQL query).
    sample = [
        {"id": "PO-7001", "created": (end - timedelta(minutes=2)).isoformat(), "title": "Shingles, 40 bundles"},
        {"id": "PO-6990", "created": (end - timedelta(hours=3)).isoformat(), "title": "Older item"},
    ]
    return [item for item in sample if start <= datetime.fromisoformat(item["created"]) < end]


@env.task
async def handle_new_item(item: dict[str, str]) -> str:
    print(f"New item {item['id']}: {item['title']}")
    return item["id"]


# "When an item is created": check every 5 minutes for what arrived since the last check.
@env.task(
    triggers=flyte.Trigger(
        "every_5_minutes",
        flyte.FixedRate(POLL_MINUTES),
        inputs={"trigger_time": flyte.TriggerTime},
    )
)
async def when_an_item_is_created(trigger_time: datetime) -> list[str]:
    if trigger_time.tzinfo is None:
        trigger_time = trigger_time.replace(tzinfo=timezone.utc)
    window_start = trigger_time - timedelta(minutes=POLL_MINUTES)
    items = await get_items_created_between(window_start, trigger_time)
    return [await handle_new_item(item) for item in items]  # one run handles every new item
```

**When the new thing is a file ("When a file is created").** Nothing watches a folder, but a flow
can start by itself whenever a new file is published on Union under a name. One step fetches or
receives the file and publishes it; the flow with the `flyte.OnArtifact` trigger starts once for
every new version, whoever published it (another flow, the scheduled check above, or by hand with
`flyte create artifact supplier_price_file --from-file prices.csv`).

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


# The trigger: starts by itself for every new version of "supplier_price_file".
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
publishes a file and `load_price_file` starts on its own.

## 4. "When an HTTP request is received"

**In Power Automate:** the flow gets a URL; another system POSTs JSON to it and the flow starts
with that JSON as trigger outputs. A Response action can send the result back.

**On Union:** two files. The flow is an ordinary flow whose inputs are the JSON fields. The web
address is a webhook, `FlyteWebhookAppEnvironment`: a ready-made web service that may start only the
flows on its allow-list. Deploy the flow (`flyte deploy order_intake.py env`), then start the
service (`python order_webhook.py`), which prints the address. The caller POSTs to
`/run-task/{domain}/{project}/{env.task}` and gets back the run's name and link at once, not the
flow's result; `GET /run/{name}` on the same service returns the status later.

Differences to tell the user: the caller must authenticate (a signed-in Union user, or a Union
API key sent as a bearer token; ask the Union administrator for one), JSON numbers must match
the input types exactly (`250.0` for a `float`, not `250`), and the webhook stays on until
stopped. Stop it with `flyte update app order-intake-webhook --deactivate`, remove it
with `flyte delete app order-intake-webhook`. To try it from your own computer without an API
key: `flyte proxy app order-intake-webhook --port 8765` (needs `uv add aiohttp`), then
`curl -X POST localhost:8765/run-task/<domain>/<project>/order_intake.order_intake -H 'Content-Type: application/json' -d '{"order_id": "SO-1002", "amount": 99.5}'`.

`order_intake.py`:

```python
import flyte

env = flyte.TaskEnvironment(
    name="order_intake",
    image=flyte.Image.from_debian_base(),
    resources=flyte.Resources(cpu=1, memory="500Mi"),
)


@env.task
async def validate_order(order_id: str, amount: float) -> bool:
    return amount > 0


# The flow: the JSON body of the request becomes its inputs.
@env.task
async def order_intake(order_id: str, amount: float) -> str:
    valid = await validate_order(order_id, amount)
    return f"{order_id}: accepted" if valid else f"{order_id}: rejected"
```

`order_webhook.py` (needs `fastapi` installed locally: `uv add fastapi`):

```python
import flyte
import flyte.app
from flyte.app.extras import FlyteWebhookAppEnvironment

# "When an HTTP request is received": a small always-on web service with an address to POST to.
# It can start only the flows on the allow-list.
webhook = FlyteWebhookAppEnvironment(
    name="order-intake-webhook",
    description="Starts the order intake flow from an HTTP request",
    endpoints=["health", "run_task", "get_run"],
    task_allowlist=["order_intake.order_intake"],
    resources=flyte.Resources(cpu=1, memory="512Mi"),
    scaling=flyte.app.Scaling(replicas=1),
    requires_auth=True,  # callers must be signed in to Union or send a Union API key
)

if __name__ == "__main__":
    flyte.init_from_config()
    app = flyte.serve(webhook)
    path = f"/run-task/{flyte.current_domain()}/{flyte.current_project()}/order_intake.order_intake"
    print(f"POST to {app.endpoint}{path}")
```

## 5. Connector action with a connection (HTTP, retry policy, timeout)

**In Power Automate:** an action from a connector, or the HTTP action, signs in through a
connection. Its Settings hold the Retry Policy (Default, None, Exponential Interval, Fixed
Interval) and the Action Timeout.

**On Union:** the action is a step that calls the system's API. The connection is a secret the
user creates once with `flyte create secret SUPPLIER_API_TOKEN` (add `--project` and
`--domain` to scope it); the step reads it from an environment variable. The retry policy and
timeout are on the step. A response with an error status fails the step, which is what starts
the retries. The address is a placeholder: ask the user for the real system's.

```python
import os
from datetime import timedelta

import flyte
import httpx

env = flyte.TaskEnvironment(
    name="supplier_api",
    image=flyte.Image.from_debian_base().with_pip_packages("httpx"),
    resources=flyte.Resources(cpu=1, memory="500Mi"),
    # The connection: created once with `flyte create secret SUPPLIER_API_TOKEN`.
    secrets=[flyte.Secret(key="SUPPLIER_API_TOKEN", as_env_var="SUPPLIER_API_TOKEN")],
)


# Retry policy: 4 retries, exponential interval 5s, 10s, 20s, 40s. Timeout: 2 minutes per attempt.
@env.task(
    retries=flyte.RetryStrategy(count=4, backoff=flyte.Backoff(base=timedelta(seconds=5), factor=2.0, cap=timedelta(minutes=1))),
    timeout=timedelta(minutes=2),
)
async def get_supplier_status(supplier_id: str) -> dict[str, str]:
    token = os.environ["SUPPLIER_API_TOKEN"]
    async with httpx.AsyncClient(timeout=30) as client:
        response = await client.get(
            "https://supplier.example.com/api/status",  # ask the user for the real address
            headers={"Authorization": f"Bearer {token}"},
            params={"supplier": supplier_id},
        )
    response.raise_for_status()  # a 4xx or 5xx fails the step, which triggers the retry policy
    body = response.json()  # "Parse JSON"
    return {"supplier": supplier_id, "status": str(body.get("status", ""))}


@env.task
async def check_supplier(supplier_id: str = "S-204") -> str:
    status = await get_supplier_status(supplier_id)
    return f"{status['supplier']}: status={status['status']}"
```

## 6. Condition, Switch, variables, Compose and expressions

**In Power Automate:** Initialize variable and Set variable hold values, Compose builds one,
expressions such as `concat()`, `formatDateTime()`, `addDays()` and `coalesce()` transform
dynamic content, Condition branches into True and False, Switch picks a case.

**On Union:** all of it is plain Python inside the flow function. Keep steps for the actions
that touch a system; do the arithmetic and text handling in between as ordinary lines.

```python
from datetime import datetime, timedelta

import flyte

env = flyte.TaskEnvironment(
    name="route_invoice",
    image=flyte.Image.from_debian_base(),
    resources=flyte.Resources(cpu=1, memory="500Mi"),
)


@env.task
async def get_invoice(invoice_id: str) -> dict[str, str]:
    # SAMPLE DATA: replace with the real lookup.
    return {"id": invoice_id, "vendor": "  acme roofing ", "amount": "12500.00", "region": "west", "po": ""}


@env.task
async def send_to_queue(invoice_id: str, queue: str, note: str) -> str:
    print(f"{invoice_id} -> {queue}: {note}")
    return queue


@env.task
async def route_invoice(invoice_id: str = "INV-881") -> str:
    invoice = await get_invoice(invoice_id)

    # Initialize variable / Compose / expressions: ordinary Python values.
    amount = float(invoice["amount"])  # float(...)
    vendor = invoice["vendor"].strip().title()  # trim(...) and formatting
    due = datetime(2026, 1, 15) + timedelta(days=30)  # addDays(...)
    note = f"{vendor}, {amount:,.2f}, due {due:%Y-%m-%d}"  # concat(...) and formatDateTime(...)
    po = invoice["po"] or "no PO"  # coalesce(...)

    # Condition
    if amount > 10000 and po == "no PO":
        return await send_to_queue(invoice_id, "manual-review", note)

    # Switch
    match invoice["region"]:
        case "west":
            queue = "ap-west"
        case "east":
            queue = "ap-east"
        case _:  # Default
            queue = "ap-central"
    return await send_to_queue(invoice_id, queue, note)
```

## 7. Apply to each with Concurrency Control

**In Power Automate:** Apply to each loops over the rows from "List rows present in a table" or
"Get items". It is sequential unless Concurrency Control is turned on, with a Degree of
Parallelism of up to 50. One failing iteration fails the loop.

**On Union:** for a handful of items a plain loop is enough:
`results = [await post_row(row) for row in rows]`. To run rows in parallel use `flyte.map.aio`
with `concurrency=`: each row becomes its own step on the run page, with its own retries.
Results arrive in the order of the rows, and a row that failed arrives as an error object
instead of stopping the others, so the flow can report which rows need attention. The row steps
run on reusable workers so that 30 rows do not each wait for a container to start; that needs
the `unionai-reuse` package in the image and `depends_on` on the flow's environment. The retry
policy applies to every failure; a step that knows a retry cannot help (bad data, a 4xx reply)
raises `flyte.errors.NonRecoverableError` and is reported at once. Run locally, the rows go one
at a time.

```python
import asyncio

import flyte
import flyte.errors

image = flyte.Image.from_debian_base().with_pip_packages("unionai-reuse>=0.1.9")

# Workers that stay warm between rows, so 30 rows do not start 30 containers.
row_env = flyte.TaskEnvironment(
    name="invoice_rows",
    image=image,
    resources=flyte.Resources(cpu=1, memory="1Gi"),
    reusable=flyte.ReusePolicy(replicas=(1, 2), idle_ttl=60, concurrency=10, scaledown_ttl=60),
)

env = flyte.TaskEnvironment(
    name="post_invoices",
    image=image,
    resources=flyte.Resources(cpu=1, memory="500Mi"),
    depends_on=[row_env],  # this flow calls steps that live in row_env
)


@env.task
async def list_rows(count: int) -> list[dict[str, str]]:
    # SAMPLE DATA: replace with "List rows present in a table".
    rows = [{"invoice": f"INV-{n:03d}", "amount": str(100 * n)} for n in range(1, count + 1)]
    rows[12]["amount"] = ""  # one bad row
    return rows


@row_env.task(retries=2)
async def post_row(row: dict[str, str]) -> float:
    if not row["amount"]:
        # Bad data: retrying cannot fix it, so skip the retries.
        raise flyte.errors.NonRecoverableError(f"{row['invoice']} has no amount")
    await asyncio.sleep(1)  # stands in for the real posting call
    return float(row["amount"])


@env.task
async def post_invoices(count: int = 30) -> str:
    rows = await list_rows(count)
    posted: list[float] = []
    failed: list[str] = []
    index = 0
    # Apply to each with Concurrency Control on, Degree of Parallelism 10.
    async for result in flyte.map.aio(post_row, rows, concurrency=10, return_exceptions=True):
        if isinstance(result, Exception):
            failed.append(rows[index]["invoice"])  # the other rows carry on
        else:
            posted.append(result)
        index += 1
    summary = f"posted {len(posted)} rows, total {sum(posted):.2f}, failed: {failed or 'none'}"
    print(summary)
    return summary
```

## 8. Scope with Configure run after (Try, Catch, Finally), and failure emails

**In Power Automate:** actions are grouped in a Try scope; a Catch scope is set to run after the
Try scope "has failed" or "has timed out"; a last scope runs after all four statuses. Terminate
ends the run as Failed. The owner gets an email when a run fails.

**On Union:** `try` / `except` / `finally`. A step that still fails after its retries raises an
error in the flow, where `except` catches it; `str(error)` holds the step's message. The error
arrives as `flyte.errors.RuntimeUserError` whatever the step raised, so catch `Exception`, and
catch `flyte.errors.TaskTimeoutError` first when a timeout needs different handling.
`with flyte.group("Try"):` only groups the steps on the run page. To end the run as Failed after
the clean-up (Terminate), add `raise` at the end of the `except` block.

```python
from datetime import timedelta

import flyte
import flyte.errors

env = flyte.TaskEnvironment(
    name="month_end_close",
    image=flyte.Image.from_debian_base(),
    resources=flyte.Resources(cpu=1, memory="500Mi"),
)


@env.task
async def lock_period(period: str) -> str:
    return f"{period} locked"


@env.task(retries=2, timeout=timedelta(seconds=30))
async def post_accruals(period: str, fail: bool) -> int:
    if fail:
        raise ValueError(f"accruals for {period} do not balance")
    return 42


@env.task
async def send_alert(message: str) -> str:
    print(f"ALERT: {message}")  # replace with the real Teams or email call
    return message


@env.task
async def unlock_period(period: str) -> str:
    return f"{period} unlocked"


@env.task
async def month_end_close(period: str = "2026-11", fail: bool = True) -> str:
    outcome = "unknown"
    try:
        with flyte.group("Try"):  # Scope: groups these steps on the run page
            await lock_period(period)
            posted = await post_accruals(period, fail)
            outcome = f"posted {posted} accruals"
    except flyte.errors.TaskTimeoutError:  # run after: has timed out
        with flyte.group("Catch"):
            await send_alert(f"{period}: posting timed out")
        outcome = "timed out"
    except Exception as error:  # run after: has failed
        with flyte.group("Catch"):
            await send_alert(f"{period}: {error}")
        outcome = "failed, alert sent"
        # Terminate with status Failed: add `raise` here and the run ends as failed.
    finally:  # run after: is successful, has failed, is skipped, has timed out
        with flyte.group("Finally"):
            await unlock_period(period)
    return outcome
```

Nobody is emailed about a failed run unless a notification is attached. For a run started from
Python, as below; for a scheduled flow, pass the same object as
`flyte.Trigger(..., notifications=alert)`. `notify.Teams`, `notify.Slack` and `notify.Webhook`
work the same way and take a webhook address. This launcher sits in the same folder as the flow
above, saved as `p08_scope_run_after.py`; run it with `python run_with_alert.py`.

```python
import flyte
from flyte import notify
from flyte.models import ActionPhase

from p08_scope_run_after import month_end_close

if __name__ == "__main__":
    flyte.init_from_config()
    # "Flow run failed" email: sent by the platform when the run ends as failed or timed out.
    alert = notify.Email(
        on_phase=(ActionPhase.FAILED, ActionPhase.TIMED_OUT),
        recipients=("ap-team@example.com",),
        subject="Month-end close {{.Run.Name}} {{.Phase}}",
    )
    run = flyte.with_runcontext(notifications=alert).run(month_end_close, period="2026-11")
    print(run.url)
```

## 9. Do until

**In Power Automate:** Do until repeats its actions until a condition is true, limited by Count
(default 60) and Timeout (default one hour), usually with a Delay inside: "check the export
status every minute until it is Completed".

**On Union:** a loop over the maximum count that returns as soon as the condition holds, with a
pause between checks. `flyte.durable.sleep` is a pause that survives a restart of the flow.
Reaching the limit raises an error, so the run ends as Failed instead of carrying on silently.

```python
import flyte
import flyte.durable

env = flyte.TaskEnvironment(
    name="wait_for_export",
    image=flyte.Image.from_debian_base(),
    resources=flyte.Resources(cpu=1, memory="500Mi"),
)


@env.task
async def start_export() -> str:
    return "EXP-42"


@env.task(retries=3)
async def get_export_status(export_id: str, attempt: int) -> str:
    # SAMPLE DATA: the export is "Completed" on the third check. Replace with the real status call.
    return "Completed" if attempt >= 3 else "Running"


@env.task
async def wait_for_export(max_checks: int = 10, seconds_between_checks: float = 5) -> str:
    export_id = await start_export()
    # Do until status is equal to Completed. Limits: Count = max_checks.
    for attempt in range(1, max_checks + 1):
        status = await get_export_status(export_id, attempt)
        print(f"check {attempt}: {status}")
        if status == "Completed":
            return f"{export_id} finished after {attempt} checks"
        await flyte.durable.sleep.aio(seconds_between_checks)  # Delay
    raise TimeoutError(f"{export_id} still not completed after {max_checks} checks")
```

## 10. Start and wait for an approval

**In Power Automate:** "Start and wait for an approval" sends a request to the approvers, who
answer in Teams, Outlook or the approvals center; the flow waits and then branches on Outcome.

**On Union:** the flow asks a question and pauses. The run shows as paused, with the question,
on its run page, where anyone with access to the project can answer; the answer comes back as a
value the flow branches on. `timeout=` decides how long to wait; when nobody answers, the flow
gets `ConditionTimedoutError` and should take the safe path. For Custom Responses use
`data_type=str` and list the choices in the prompt.

What is different, and must be said: approvers get no card in Teams or Outlook and there is no
approvals center; the question is not assigned to a named person; one question takes one answer
(see `no-equivalent.md`). So the flow first sends the approver the link to its own run, built
from `flyte.ctx().action` and the address of the Union UI. Take that address from the endpoint in
the user's Flyte configuration (`flyte get config`), or ask the user; pass it as the
`union_ui_url` input. From a terminal: `flyte get condition <run>` shows the waiting question and its
action name, `flyte signal condition <run> <action-name> true` answers it, and
`flyte get run --paused-only` lists runs that are waiting for someone. In a local run the
question is asked in the terminal.

```python
from datetime import timedelta

import flyte
import flyte.errors

env = flyte.TaskEnvironment(
    name="approve_credit_memo",
    image=flyte.Image.from_debian_base(),
    resources=flyte.Resources(cpu=1, memory="500Mi"),
)


@env.task
async def prepare_credit_memo(customer: str, amount: float) -> str:
    return f"Credit memo for {customer}: {amount:,.2f}"


@env.task
async def notify_approver(approver: str, memo: str, run_link: str) -> str:
    message = f"{approver}: please approve or reject '{memo}' at {run_link}"
    print(message)  # replace with the real email or Teams call
    return message


@env.task
async def post_credit_memo(memo: str) -> str:
    print(f"POSTED: {memo}")
    return "posted"


@env.task
async def approve_credit_memo(
    union_ui_url: str,  # address of the Union UI, e.g. https://<your-org>.hosted.unionai.cloud
    customer: str = "Acme Roofing",
    amount: float = 4200.0,
    wait_minutes: int = 60,
) -> str:
    memo = await prepare_credit_memo(customer, amount)

    # Approvers get no card in Teams or Outlook, so send them the link to this run first.
    run = flyte.ctx().action
    run_link = f"{union_ui_url}/v2/domain/{run.domain}/project/{run.project}/runs/{run.run_name}"
    await notify_approver("AR manager", memo, run_link)

    # Start and wait for an approval: the run pauses here until someone answers.
    approval = await flyte.new_condition.aio(
        "approve_credit_memo",
        prompt=f"## Approve this credit memo?\n\n| | |\n|---|---|\n| Customer | {customer} |\n| Amount | {amount:,.2f} |",
        prompt_type="markdown",
        data_type=bool,  # Approve / Reject
        timeout=timedelta(minutes=wait_minutes),
    )
    try:
        approved = await approval.wait.aio()
    except flyte.errors.ConditionTimedoutError:
        return "not posted: nobody answered in time"

    if approved:
        return await post_credit_memo(memo)
    return "not posted: rejected"
```

## 11. Child flows and environment variables

**In Power Automate:** "Run a Child Flow" calls another flow in the same solution and waits for
"Respond to a Power App or flow". Environment variables hold the values that differ between the
Dev, Test and Prod environments.

**On Union:** a child flow is a flow called like a function; its return value is the response.
It can still be run on its own. To share a child flow between files, put it in its own file and
import it; if it has its own `TaskEnvironment`, list that in the parent's
`depends_on=[child_env]`. Values that differ between development, staging and production are
kept in one table in the code and picked with `flyte.current_domain()`; deploy the same file to
each with `flyte deploy --domain production file.py env`. Passwords and keys do not go in this
table: they are secrets, created once per domain under the same name.

```python
import flyte

env = flyte.TaskEnvironment(
    name="onboard_customer",
    image=flyte.Image.from_debian_base(),
    resources=flyte.Resources(cpu=1, memory="500Mi"),
)

# Environment variables of the solution: one value per place the flow is deployed to.
SETTINGS = {
    "development": {"erp_url": "https://erp-test.example.com", "notify": "dev-team@example.com"},
    "production": {"erp_url": "https://erp.example.com", "notify": "ar-team@example.com"},
}


@env.task
async def validate_address(address: str) -> str:
    return address.strip().upper()


@env.task
async def create_account(name: str, address: str, erp_url: str) -> str:
    print(f"creating {name} at {address} in {erp_url}")
    return "ACC-1001"


# The child flow: a flow like any other. It can be run on its own or called by a parent.
@env.task
async def create_customer_account(name: str, address: str, erp_url: str) -> str:
    clean_address = await validate_address(address)
    return await create_account(name, clean_address, erp_url)


# The parent flow: "Run a Child Flow" is a function call, the return value is its response.
@env.task
async def onboard_customer(name: str = "Acme Roofing", address: str = " 12 Main St, Denver ") -> str:
    settings = SETTINGS.get(flyte.current_domain(), SETTINGS["development"])
    account = await create_customer_account(name, address, settings["erp_url"])
    return f"{account} created, notified {settings['notify']}"
```

## 12. Desktop flow that worked on a web page

**In Power Automate:** a desktop flow built with Power Automate for desktop opens a browser,
fills in a form on a portal, presses a button and reads the result, on a machine, attended or
unattended.

**On Union:** first ask whether the portal has an API or a file export; that is the sturdier
replacement. If it has not, a web page (and only a web page) can be operated by a headless
browser inside the step: no screen, no machine, no signed-in Windows user. The browser is
installed into the step's image, so the first run waits several minutes while that image is
built. The step saves a screenshot and returns it as a file, which is the way to see what the
page looked like when something goes wrong. Desktop applications (SAP GUI, Excel, terminal
screens) cannot be operated at all: see `no-equivalent.md`. To run this locally, install the
browser once: `uv add playwright` and `playwright install chromium`.

```python
import flyte
from flyte.io import File
from playwright.async_api import async_playwright

env = flyte.TaskEnvironment(
    name="supplier_portal",
    # The browser is installed into the image; there is no machine to register.
    image=flyte.Image.from_debian_base()
    .with_pip_packages("playwright")
    .with_env_vars({"PLAYWRIGHT_BROWSERS_PATH": "/opt/ms-playwright"})
    .with_commands(["playwright install --with-deps chromium", "chmod -R a+rx /opt/ms-playwright"]),
    resources=flyte.Resources(cpu=2, memory="2Gi"),
)


@env.task(retries=2)
async def submit_order_form(customer: str, phone: str) -> tuple[str, File]:
    async with async_playwright() as p:
        browser = await p.chromium.launch(args=["--no-sandbox"])  # headless: no screen, no signed-in user
        page = await browser.new_page()
        await page.goto("https://portal.example.com/order-form")  # ask for the real page; the field names below are examples
        await page.fill("input[name=custname]", customer)  # "Populate text field on web page"
        await page.fill("input[name=custtel]", phone)
        await page.click("text=Submit order")  # "Press button on web page"
        await page.wait_for_load_state()
        confirmation = await page.inner_text("body")  # "Extract data from web page"
        await page.screenshot(path="confirmation.png")
        await browser.close()
    return confirmation, await File.from_local("confirmation.png")


@env.task
async def order_from_portal(customer: str = "Acme Roofing", phone: str = "555-0100") -> str:
    confirmation, screenshot = await submit_order_form(customer, phone)
    print(confirmation)
    print(f"screenshot stored at {screenshot.path}")
    return "submitted" if customer in confirmation else "not confirmed"
```
