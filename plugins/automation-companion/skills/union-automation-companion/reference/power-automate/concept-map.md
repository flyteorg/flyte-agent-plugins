# Power Automate to Union: full concept map

Grouped the way the Power Automate documentation groups its features. Terms are spelled as
Microsoft spells them (checked against learn.microsoft.com in December 2026). "No equivalent"
links to [no-equivalent.md](no-equivalent.md); worked code for the common cases is in
[patterns.md](patterns.md).

Reading the Union column: a *task* is a Python function marked `@env.task`; a *workflow* is a
task that calls other tasks; an *environment* (`flyte.TaskEnvironment`) is the shared setup
(packages, CPU and memory, credentials) for a group of tasks. Do not confuse it with a Power
Platform environment, which maps to a Union project and domain.

## Flow types

| Power Automate term | What it does there | Union equivalent | Notes / differences |
|---|---|---|---|
| Cloud flow | A trigger followed by actions that call services through connectors | A workflow: one Python file, one task per action, and a top task that calls them in order | There is no designer canvas. The file is the flow; the run page shows the steps as they execute. |
| Automated cloud flow | Starts when an event happens (new email, new item, changed row) | A scheduled workflow that asks the system "what is new since last time", a webhook the system calls, or a flow that starts when a new file is published (`flyte.OnArtifact`) | No event triggers per connector. See patterns 3 and 4, and [no-equivalent.md](no-equivalent.md). |
| Instant cloud flow | Started by a person, with optional inputs | A workflow run on demand: `flyte run`, or the Run button on the task's page in Union | Trigger inputs become the function's parameters. Pattern 2. |
| Scheduled cloud flow | Starts on a Recurrence schedule | A workflow with `flyte.Trigger` and `flyte.Cron` or `flyte.FixedRate` | The schedule goes live when the file is deployed. Pattern 1. |
| Desktop flow | RPA: drives a Windows desktop, browser or terminal | [No equivalent](no-equivalent.md) | Replace the clicks with the system's API; for web pages only, a headless browser (pattern 12). |
| Generative actions (preview) | A step where AI decides which actions to call | An agent (`flyte.ai.agents.Agent`) called from a task | See "Workflow or agent?" in SKILL.md. |
| Agent flows (Copilot Studio) | Flows run and billed inside Copilot Studio | A workflow, as for cloud flows | See `reference/copilot-studio/`. |
| Business process flows | Guided stages on model-driven app forms | [No equivalent](no-equivalent.md) | It is a user interface feature of Dataverse apps, not an automation. |
| Templates | Gallery of prebuilt flows | The patterns in [patterns.md](patterns.md) | No gallery. Ask Claude Code for the flow in words. |
| Describe it to design it, Copilot in the designer | Created or edited a flow from a description (both retired November 30, 2026) | Prompting Claude Code with this skill | This is the normal way to build on Union. |

## Triggers

| Power Automate term | What it does there | Union equivalent | Notes / differences |
|---|---|---|---|
| Trigger | The event that starts a flow; every flow has exactly one | `flyte.Trigger` on the top task, or a manual run, or a web service that starts the run | A workflow can have several triggers, or none (run on demand only). |
| Recurrence | Interval, Frequency, Time zone, Start time, At these hours / minutes, On these days | `flyte.Cron("0 7 * * 1-5", timezone="America/New_York")` or `flyte.FixedRate(15)` (minutes) | Cron covers "At these hours" and "On these days". Shortcuts: `flyte.Trigger.hourly()`, `.daily()`, `.weekly()`, `.monthly()`, `.minutely()`. |
| Trigger time (`utcNow()` in a scheduled flow) | When the run was scheduled | An input bound to `flyte.TriggerTime` | Arrives as a `datetime` without a time zone, in UTC. |
| Polling trigger | Checks a service every few minutes for new items | `flyte.FixedRate(n)` trigger plus a step that lists items created in the last window | You write the "what is new" query. Pattern 3. |
| Webhook trigger | The service pushes events to the flow | A web service on Union the service calls (`FlyteWebhookAppEnvironment`) | Pattern 4. Built-in receivers exist only for GitHub, GitLab, Slack, Linear, ClickUp and Jira; none for Microsoft products. |
| When a new email arrives (V3), When an item is created, When a file is created, When a row is added, modified or deleted, When a new response is submitted | Connector triggers for Outlook, SharePoint, OneDrive, Dataverse, Forms | No built-in trigger. Polling on a schedule (pattern 3) through the system's own API; for a file that another flow publishes, `flyte.OnArtifact` (pattern 3) | See [no-equivalent.md](no-equivalent.md). For Microsoft 365 the API is Microsoft Graph. |
| When an HTTP request is received | Starts the flow from an HTTP POST with a JSON body | `FlyteWebhookAppEnvironment`: `POST /run-task/{domain}/{project}/{task}` with the inputs as JSON | Callers must authenticate to Union. The reply is the run name and link, not the flow's result. Pattern 4. |
| Manually trigger a flow | Instant trigger with inputs: Text, Yes/No, File, Email, Number, Date | Function parameters: `str`, `bool`, `flyte.io.File`, `str`, `float` or `int`, `datetime` | Defaults in the signature are the optional inputs. |
| For a selected item / For a selected file / When a row is selected | Run a flow on the thing selected in SharePoint, OneDrive or a model-driven app | A manual run with the item's ID as input | No menu entry inside SharePoint or the app. See [no-equivalent.md](no-equivalent.md). |
| Power Apps (V2) trigger | A canvas app starts the flow | The app calls the web address from pattern 4 | The flow no longer appears inside Power Apps. |
| Trigger conditions | Expressions that must be true for a run to start | An `if` at the top of the workflow that returns early | The run is still created and visible, it just ends at once. |
| Split On | One run per item of the trigger's array | One run that loops over the items (`flyte.map`), or the caller starts one run per item | Pattern 7. |
| Concurrency Control (trigger), Degree of Parallelism, waiting runs | Limits how many runs of the flow are in progress | [No equivalent](no-equivalent.md) for "one run at a time" | Inside one run, steps can be capped: `flyte.map(..., concurrency=n)` or `flyte.Trigger(max_action_concurrency=n)`. |
| Turn on / Turn off | Stops or resumes the trigger | `flyte update trigger <trigger> <env.task> --deactivate` or `--activate` | `flyte delete trigger <trigger> <env.task>` removes it. |

## Actions and the designer

| Power Automate term | What it does there | Union equivalent | Notes / differences |
|---|---|---|---|
| Action | A step after the trigger | A task: a Python function marked `@env.task` | One task per action keeps the run page shaped like the flow. |
| New designer / classic designer | Canvas for building flows | The Python file, written by Claude Code | No canvas; the run page draws the steps of each run. |
| Dynamic content | Outputs of earlier steps offered as tokens | The value a function returns, held in a Python variable | `order = await get_order(id)` then `order["amount"]`. |
| Action Timeout | Maximum duration of an action | `@env.task(timeout=timedelta(minutes=5))` | The calling workflow can catch `flyte.errors.TaskTimeoutError`. |
| Retry Policy (Default, None, Exponential Interval, Fixed Interval) | Retries a failed action | `@env.task(retries=3)` or `retries=flyte.RetryStrategy(count=4, backoff=flyte.Backoff(base=..., factor=2.0, cap=...))` | Default is no retry. Without a backoff the retries follow each other at once. A step raises `flyte.errors.NonRecoverableError` to skip its retries. Patterns 5 and 7. |
| Run After | Run an action depending on the previous action's status | `try` / `except` / `finally` | See "Control and error handling" and pattern 8. |
| Secure inputs / Secure outputs | Hides an action's inputs or outputs in run history | [No equivalent](no-equivalent.md) | Keep sensitive values out of inputs and outputs: read the secret inside the step. |
| Tracked properties | Custom values logged per action | `print(...)` in the task; the output appears in the step's logs | |
| Pagination | Pages through large result sets | A loop in the task that follows the API's next-page link | |
| Asynchronous Pattern | Polls a 202 response until done | A Do until loop (pattern 9) | |
| Static result | Returns mocked output for an action while testing | Sample data returned by the task, labelled as sample | Local runs (`flyte run --local`) are the test pane. |
| Code View (formerly Peek code) | The JSON behind an action | The Python source | |
| Flow checker | Lists errors and warnings before a run | Running locally first: `flyte run --local` | Python reports a wrong name or type when the file loads or the step runs. |
| Test (Manually / Automatically) | Runs the flow from the designer | `flyte run --local file.py flow --input value`, then the same without `--local` | |
| Save draft / Publish / Version history | Drafts and versions of solution flows | Every deploy creates a new version; the file's history lives in Git | |
| Notes on actions | Comments attached to an action | Python comments and docstrings | |
| Copy / paste an action | Duplicates an action | Call the same task again, or import it from another file | |

## Connectors and connections

| Power Automate term | What it does there | Union equivalent | Notes / differences |
|---|---|---|---|
| Connector | Prebuilt triggers and actions for one service | [No connector catalogue](no-equivalent.md). A task that calls the service's API with its Python library or with `httpx` | Any service with an API or Python library is reachable. Nothing is prebuilt for Outlook, SharePoint, Teams, Excel, Dataverse or SAP. |
| Standard / Premium connector | Licensing tier of a connector | Not applicable | No connector tiers; cost is the compute the steps use. |
| Custom connector | Your own connector around a REST API | A Python module with one function per API call, imported by the flows that need it | |
| Connection | Stored sign-in for a connector | A secret: `flyte create secret NAME`, attached with `flyte.Secret(key="NAME", as_env_var="NAME")` | The step reads it from `os.environ["NAME"]`. The value never appears in code. Pattern 5. |
| Connection reference | Solution component pointing at a connection, remapped per environment | The secret's name. The same name holds a different value in each project and domain | `flyte create secret NAME --project p --domain production`. |
| "Provided by run-only user" | Each user runs the flow with their own connection | [No equivalent](no-equivalent.md) | A workflow runs with the secrets of its project, not with the caller's identity. |
| HTTP action | Calls any REST endpoint | `httpx` in a task | Pattern 5. |
| HTTP with Microsoft Entra ID (preauthorized) | HTTP call signed in with Entra ID | `httpx` plus a token obtained with the `msal` library, using an app registration whose client secret is a Union secret | The flow needs its own app registration; it cannot borrow a person's sign-in. |
| Office 365 Outlook, SharePoint, OneDrive for Business, Excel Online (Business), Microsoft Teams, Planner, Microsoft Forms | Microsoft 365 connectors | Microsoft Graph called from a task (`httpx` or the `msgraph-sdk` library) with an app registration | Send an email (V2) is Graph `sendMail`; Get items is Graph list items; List rows present in a table is Graph workbook table rows. |
| Microsoft Dataverse | Rows in Dataverse tables | The Dataverse Web API called from a task | If Dataverse itself is being retired, the task talks to whatever database replaces it. |
| SQL Server | Queries and stored procedures | A database library in a task (`pyodbc`, `sqlalchemy`) with the password as a secret | |
| Approvals | Approval requests | `flyte.new_condition` | See "Approvals". |
| Notifications (Send me an email notification, Send me a mobile notification) | Simple notifications to the maker | `flyte.notify.Email`, `.Teams`, `.Slack`, `.Webhook` for run status; a task for anything else | The mobile notification action stopped delivering after August 31, 2026. |
| Run script (Office Scripts) | Runs an Office Script on a workbook | Python in a task: read the workbook with `openpyxl` or `pandas` | |
| On-premises data gateway | See "On-premises data gateway" below | | |
| Throttling limits, Power Platform requests | Per-connector and per-licence call limits | Not applicable | The only limits are those of the system being called. Cap parallel calls with `concurrency=`. |

## Data: dynamic content, expressions, variables, data operations

| Power Automate term | What it does there | Union equivalent | Notes / differences |
|---|---|---|---|
| Expression | Workflow Definition Language formula | A Python expression | Pattern 6. |
| `triggerBody()`, `triggerOutputs()` | The trigger's data | The workflow's input parameters | |
| `body('X')`, `outputs('X')` | Output of action X | The variable holding X's return value | |
| `variables('x')` | Reads a variable | `x` | |
| `item()`, `items('Loop')` | Current element in a loop | The loop variable (`for row in rows`) | |
| `concat`, `substring`, `replace`, `toLower`, `toUpper`, `trim`, `split`, `join` | String functions | f-strings, slicing, `.replace()`, `.lower()`, `.upper()`, `.strip()`, `.split()`, `", ".join()` | |
| `utcNow`, `formatDateTime`, `addDays`, `addHours`, `convertTimeZone`, `startOfDay` | Date and time functions | `datetime.now(timezone.utc)`, `f"{d:%Y-%m-%d}"`, `d + timedelta(days=1)`, `d.astimezone(ZoneInfo("America/Chicago"))` | |
| `if`, `equals`, `and`, `or`, `not`, `empty`, `contains`, `coalesce` | Logic functions | `a if cond else b`, `==`, `and`, `or`, `not`, `not x`, `in`, `x or default` | |
| `length`, `first`, `last`, `take`, `skip`, `union`, `intersection` | Collection functions | `len(x)`, `x[0]`, `x[-1]`, `x[:n]`, `x[n:]`, set operations | |
| `json`, `string`, `int`, `float`, `bool` | Conversions | `json.loads`, `str`, `int`, `float`, `bool` | |
| `result('Scope')` | Results of the actions in a scope, for error handling | The exception caught by `except Exception as error` | `str(error)` holds the failing step's message. |
| `workflow()` | Run metadata, used to build a link to the run | `flyte.ctx().action` (run name, project, domain) | |
| Initialize variable, Set variable, Increment variable, Decrement variable, Append to array variable, Append to string variable | Flow-wide variables, initialised at top level | Ordinary Python variables: `total = 0`, `total += 1`, `rows.append(x)` | No top-level rule, no 250 limit. A variable lives inside one function; pass values between steps as arguments and return values. |
| Compose | Builds a value from inputs | An assignment: `note = f"{vendor}: {amount}"` | |
| Parse JSON | Validates JSON and exposes fields | `response.json()`; for a fixed shape, a `dataclass` | |
| Select | Reshapes each item of an array | A list comprehension: `[{"id": r["ID"]} for r in rows]` | |
| Filter array | Keeps items matching a condition | `[r for r in rows if r["status"] == "Open"]` | |
| Join | Joins an array into a string | `", ".join(values)` | |
| Create CSV table, Create HTML table | Renders an array as CSV or HTML | The `csv` module, or an HTML string; a task with `report=True` can show HTML on the run page | |
| File content | A file passed between actions | `flyte.io.File` passed between tasks | `await File.from_local(path)` to hand a file on, `await f.download()` to open it. |

## Control and error handling

| Power Automate term | What it does there | Union equivalent | Notes / differences |
|---|---|---|---|
| Condition (True / False, formerly If yes / If no) | Branches on a comparison | `if` / `else` | Pattern 6. |
| Switch (cases, Default) | Runs the matching case | `match` / `case`, with `case _` as Default | No 25-case limit. |
| Apply to each (For each in Logic Apps) | Loops over an array, sequentially by default | `for item in items:` calling a task for each | One step per item appears on the run page. |
| Concurrency Control on Apply to each, Degree of Parallelism (1 to 50) | Runs iterations in parallel | `flyte.map.aio(task, items, concurrency=10)` | No ceiling of 50. Results come back in input order; a failed item comes back as an exception object. Pattern 7. |
| Do until (Count, Timeout) | Repeats until a condition is true | A `for` loop over a maximum count that returns when the condition holds | Pattern 9. |
| Scope | Groups actions, reports one status | `with flyte.group("name"):` for the grouping on the run page; a `try` block for the single status | A group is display only. Pattern 8. |
| Parallel branch | Runs branches side by side | `await asyncio.gather(step_a(), step_b())` | |
| Configure run after: Is successful, Has failed, Is skipped, Has timed out | Runs an action depending on the previous action's status | Code after the call (is successful), `except Exception` (has failed), `except flyte.errors.TaskTimeoutError` (has timed out), `finally` (all four) | A failed step arrives as `flyte.errors.RuntimeUserError`, not as the original error type; `except Exception` catches it. Pattern 8. |
| Try / Catch scopes | Catch scope set to run after the Try scope has failed | `try:` / `except:` / `finally:` | |
| Terminate (Failed, Cancelled, Succeeded) | Ends the run with a status | `raise` an error (Failed); `return` (Succeeded); `flyte abort run <run>` from outside (Cancelled) | Usable inside loops, unlike Terminate. |
| Delay | Waits a number of seconds, minutes, hours or days | `await flyte.durable.sleep.aio(seconds)` | A pause that survives a restart of the flow. |
| Delay until | Waits until a timestamp | The same, with the seconds computed from the timestamp | [No free-of-charge long timer](no-equivalent.md). |
| Flow failure notification emails, weekly digest | Email to the owner when runs fail | `flyte.notify.Email(on_phase=ActionPhase.FAILED, recipients=(...))` attached to the run or the trigger | Nothing is sent unless you attach one. Pattern 8. |

## Approvals

| Power Automate term | What it does there | Union equivalent | Notes / differences |
|---|---|---|---|
| Start and wait for an approval | Creates an approval and pauses the flow | `approval = await flyte.new_condition.aio(...)` then `await approval.wait.aio()` | The run shows as paused with the question; the answer is given on the run page or with `flyte signal condition`. Pattern 10. |
| Create an approval + Wait for an approval | Same, in two actions | The same two calls, with other steps between them | |
| Approve/Reject - First to respond | First response decides | `data_type=bool` | Anyone with access to the project can answer; the first answer decides. |
| Approve/Reject - Everyone must approve | All assignees must approve | [No equivalent](no-equivalent.md) | Closest: one condition per approver, combined in code. |
| Custom Responses - Wait for one response | Your own response options | `data_type=str`, with the options listed in the prompt | The answer is free text; check it in code. |
| Custom Responses - Wait for all responses | Everyone picks a custom response | [No equivalent](no-equivalent.md) | As above, one condition per person. |
| Assigned to | Who must approve | [No equivalent](no-equivalent.md) | A condition is not addressed to a person. Tell approvers with a step that emails or messages them the run link. |
| Details (Markdown) | Body of the request | `prompt=` with `prompt_type="markdown"` | |
| Outcome, Responses, Approver response, Comments | Result fields | The value returned by `wait()` (`bool`, `int`, `float` or `str`) | No comments field, no record of who answered in the returned value. |
| Approvals center, Approvals app in Microsoft Teams, actionable email in Outlook | Where approvers respond | [No equivalent](no-equivalent.md) | Paused runs are listed with `flyte get run --paused-only`; each is answered on its run page. |
| Reassign, Cancel | Hand the request to someone else, or withdraw it | [No equivalent](no-equivalent.md) | To withdraw, abort the run. |
| 30-day limit on waiting approvals | Pending steps time out after 30 days | `timeout=` on the condition; `flyte.errors.ConditionTimedoutError` when nobody answers | Choose the timeout yourself. |
| Send email with options, Send approval email | Lightweight approval by email | [No equivalent](no-equivalent.md) | Same as "Assigned to". |

## Child flows

| Power Automate term | What it does there | Union equivalent | Notes / differences |
|---|---|---|---|
| Child flow | A flow called from another flow; must be in a solution | A workflow called from another workflow | Any task can be called by any other; no solution needed. Pattern 11. |
| Run a Child Flow | Calls the child and waits | `result = await child_flow(...)` | |
| Respond to a Power App or flow | Returns outputs to the parent | `return` | |
| Response (HTTP) | Replies to the HTTP caller with the flow's result | [No equivalent](no-equivalent.md) in the webhook service: it replies with the run name at once | The caller asks for the result later (`GET /run/{name}`), or you build your own small web service. |
| Flow group | Flows sharing one Process licence | Not applicable | |

## Running and monitoring

| Power Automate term | What it does there | Union equivalent | Notes / differences |
|---|---|---|---|
| Run | One execution of a flow | A run | Every run has a name and a link. |
| Run history (28-day), All runs | List of past runs with inputs and outputs per action | The Runs page in the Union UI; `flyte get run`; `flyte.remote.Run.listall(...)` | Inputs, outputs, logs and timing are kept per step. |
| Run statuses: Running, Waiting, Succeeded, Failed, Cancelled | State of a run | queued, running, paused, succeeded, failed, aborted, timed out | Filter with `flyte get run --in-phase failed`. |
| Show raw inputs / outputs | Raw JSON of an action in a run | `flyte get io <run> [<step>]`, or the step's panel on the run page | |
| Resubmit | Re-runs with the same trigger data | `flyte rerun <run>` | `flyte rerun <run> --recover` keeps the steps that succeeded and runs only the rest. |
| Cancel run | Stops a run in progress | `flyte abort run <run>` | |
| Analytics | Usage and error charts per flow | [No equivalent](no-equivalent.md) | Lists of runs can be pulled with `flyte.remote.Run.listall` and counted in Python. |
| Flows turned off after 14 days of failures or 90 days of inactivity | Automatic suspension | Not applicable | A schedule stays active until you deactivate it. |
| Limits: 30-day run duration, 500 actions per flow, 5,000 / 100,000 items in Apply to each, nesting depth 8, 100 MB message size | Service limits | Not applicable | No fixed action or nesting limits. Pass large data as `flyte.io.File` or `flyte.io.DataFrame` rather than as plain values. |

## Desktop flows (Power Automate for desktop)

| Power Automate term | What it does there | Union equivalent | Notes / differences |
|---|---|---|---|
| Power Automate for desktop, desktop flow, flow designer, console | Windows app for building and running RPA | [No equivalent](no-equivalent.md) | Union runs code in Linux containers. Nothing drives a Windows screen. |
| Attended / unattended run mode, Picture-in-picture | Runs beside a signed-in user, or signs in on its own | [No equivalent](no-equivalent.md) | Every Union run is unattended, in a container. |
| Run a flow built with Power Automate for desktop | Cloud flow action that starts a desktop flow | [No equivalent](no-equivalent.md) | Replace the desktop flow with API calls in a task. |
| Recorder, UI elements, selectors, UI automation, Mouse and keyboard, images, OCR on screen | Finding and operating controls on screen | [No equivalent](no-equivalent.md) | |
| Browser automation, browser extensions | Operating web pages in Edge, Chrome or Firefox | A headless browser (Playwright) in a task, for web pages only | Pattern 12. No visible browser, no signed-in Windows user, no browser extension. |
| SAP automation (SAP GUI), Terminal emulation | Scripting SAP GUI and mainframe screens | [No equivalent](no-equivalent.md) | Use the system's API: SAP OData or BAPI through `pyrfc`, the mainframe's API or database. |
| Excel, Word, Outlook (desktop app actions) | Driving the Office desktop apps | Python libraries on the file itself: `openpyxl`, `pandas`, `python-docx`; mail through Microsoft Graph | The Office apps are not installed and are not opened. |
| File, Folder, Compression, PDF, Text, Date time, XML, FTP, Database, HTTP, Email actions | Non-UI actions | Python: `pathlib`, `zipfile`, `pypdf`, `re`, `datetime`, `xml`, `ftplib`, a database library, `httpx`, `smtplib` | These carry over directly. Files live in object storage, passed as `flyte.io.File`. |
| Scripting (Run PowerShell script, Run Python script, Run VBScript, Run DOS command) | Runs a script on the machine | Python in a task | PowerShell, VBScript and DOS commands are Windows-only and need rewriting. |
| Subflows, Run desktop flow | Reusable parts of a desktop flow | Functions and tasks | |
| Input / output variables, sensitive variables | Data in and out of a desktop flow | Task parameters and return values; secrets for credentials | |
| On error, On block error, Get last error | Error handling in desktop flows | `retries=`, `try` / `except` | |
| Self-healing, Repair with Copilot | AI repair of a selector that no longer matches | [No equivalent](no-equivalent.md) | Not needed for API calls. A headless-browser step that breaks is fixed in the code. |
| Work queues, work queue items (Queued, Processing, Processed, exceptions), priority, expiry | Dataverse queue handing items between automations | A list of items fanned out with `flyte.map`; each item is a step with its own status and retries | No stored queue with statuses and priorities. See [no-equivalent.md](no-equivalent.md). |
| Desktop flow runs, action logs, video logs | Monitoring of desktop runs | The run page and step logs | No screen recording; a headless-browser step can save screenshots. |

## Machines

| Power Automate term | What it does there | Union equivalent | Notes / differences |
|---|---|---|---|
| Machine, Power Automate machine runtime, direct connectivity | A registered Windows device that runs desktop flows | Not needed | Union starts a container for each step and removes it afterwards. |
| Machine group | Pool of machines sharing the workload | Not needed | Capacity is added automatically. |
| Hosted machine, hosted machine group, bots (attended, unattended, hosted) | Microsoft-hosted Windows machines and their licence units | Not needed | `flyte.Resources(cpu=, memory=)` says how big each step's container is. |
| Run queue, priority, maintenance mode | Order of desktop runs waiting for a machine | Not needed | |
| Credentials (Azure Key Vault, CyberArk), Windows sign-in for unattended runs | Secrets for signing in to machines | Union secrets | No Windows session to sign in to. |
| Display resolution for unattended runs | Screen size for unattended sessions | Not applicable | A headless browser sets its own page size. |

## Solutions, environments and ALM

| Power Automate term | What it does there | Union equivalent | Notes / differences |
|---|---|---|---|
| Environment (Default, Sandbox, Production, Developer, Trial) | Container for flows, connections and data | A project and a domain. Domains are fixed: `development`, `staging`, `production` | Runs, secrets and stored data are separate per project and domain. |
| Solution, solution-aware flow, publisher | Package that moves flows between environments | A folder of Python files in a Git repository | |
| Managed / unmanaged solution | Locked versus editable package | Not applicable | What runs in production is whatever was deployed there from Git. |
| Export solution / Import solution, Export package (.zip), Send a copy | Moving a flow | `flyte deploy --project p --domain production file.py env` | The same file is deployed to each domain. |
| Pipelines in Power Platform | Deployment stages | A CI job (for example GitHub Actions) that runs `flyte deploy` | |
| Environment variables (Text, Decimal number, JSON, Two options, Data source, Secret) | Per-environment settings | Per-domain settings in the code, read with `flyte.current_domain()`; or inputs with defaults; secrets for the Secret type | Pattern 11. |
| Connection references | See "Connectors and connections" | | |
| Drafts, version history, Restore | Flow versions | Git history; every deploy is a version | |
| Solution checker | Static analysis of a solution | [No equivalent](no-equivalent.md) | Ordinary Python tools apply: tests, a linter. |
| Power Platform CLI (`pac`) | Command line for solutions | The `flyte` command | |
| Managed Environments | Admin feature set for environments | [No equivalent](no-equivalent.md) | |

## Sharing and security

| Power Automate term | What it does there | Union equivalent | Notes / differences |
|---|---|---|---|
| Owner, co-owner | People who can edit a flow and see its runs | People with the Contributor role on the project, plus write access to the Git repository | Access is per project and domain, not per flow. |
| Run-only users | Can run an instant flow, cannot edit it | [No equivalent](no-equivalent.md) per flow | Viewer is read-only, Contributor can run and deploy. Custom roles are an administrator's job. |
| Share with a Microsoft 365 group or SharePoint list | Group ownership | Role assignments, managed by a Union administrator | |
| Service principal owned flows | Flows owned by an application user | A Union API key used by the CI job that deploys | |
| Orphaned flows | Flows whose owner left | Not applicable | A deployed workflow belongs to the project, not to a person. |
| Security roles (Environment Maker, Environment Admin) | Power Platform roles | Union roles: Admin, Contributor, Viewer | |
| Sharing desktop flows and machines | Access to RPA assets | Not applicable | |

## Governance and administration

| Power Automate term | What it does there | Union equivalent | Notes / differences |
|---|---|---|---|
| Data loss prevention (DLP) policies, data policies (Business, Non-business, Blocked), connector action control, endpoint filtering | Restrict which connectors a flow may combine or call | [No equivalent](no-equivalent.md) | What a step may reach is decided by network rules on the cluster and by which secrets a project holds. |
| Power Platform admin center | Admin portal | The Union UI, and the `flyte` command | |
| Tenant isolation | Blocks cross-tenant connections | [No equivalent](no-equivalent.md) | |
| Customer-managed keys, Customer Lockbox | Encryption and support-access controls | Not a workflow feature | Workflows and their data run in the organisation's own cloud account; ask the platform team. |
| Audit logs (Microsoft Purview) | Who created, edited or deleted flows | Git history for code; Union records who started each run and who changed a trigger | [No general audit log documented](no-equivalent.md). |
| Automation center | Central monitoring for flows and desktop runs | The Runs page | |
| CoE Starter Kit, Automation Kit | Governance toolkits | [No equivalent](no-equivalent.md) | |

## On-premises data gateway

| Power Automate term | What it does there | Union equivalent | Notes / differences |
|---|---|---|---|
| On-premises data gateway, gateway cluster | Bridge from the cloud service to on-premises SQL Server, File System, SAP ERP, Oracle and others | [No gateway product](no-equivalent.md), and often none needed | Steps run on the organisation's Union cluster. Whether that cluster can reach an on-premises system is a network question for the platform team. |
| File System connector | Reads and writes a network share through the gateway | A task using an SMB or SFTP library, if the share is reachable from the cluster | |
| Virtual Network support | Sends connector traffic through your Azure network | Not applicable | |

## Process mining

| Power Automate term | What it does there | Union equivalent | Notes / differences |
|---|---|---|---|
| Process mining, task mining, Power Automate Process Mining desktop app, process map, variants, KPIs | Analyses event logs and recorded activity to find bottlenecks | [No equivalent](no-equivalent.md) | A workflow can prepare the event data; the analysis needs a process mining tool. |

## AI

| Power Automate term | What it does there | Union equivalent | Notes / differences |
|---|---|---|---|
| AI Builder prebuilt models (Invoice processing, Receipt processing, Text recognition, ID reader, Sentiment analysis, Entity extraction, Key phrase extraction, Language detection, Category classification) | Ready-made AI actions | [No prebuilt models](no-equivalent.md). A task that sends the document or text to a language model or document AI service | The model's API key is a Union secret. Extraction prompts are written per document type. |
| Document processing (custom model) | Trained extraction for your own layouts | The same task with a prompt and a few examples | No training screen. |
| Run a prompt (formerly Create text with GPT using a prompt) | Runs a saved prompt in a flow | A task that calls a language model with the prompt | |
| AI Builder credits, Copilot Credits | Units that pay for AI use | Not applicable | You pay the model provider directly. |
| Generative actions | AI step that decides its own tool calls | `flyte.ai.agents.Agent` with tasks as tools | See "Workflow or agent?" in SKILL.md. |
| Human in the loop connector (Request for information, multistage approval; preview) | Asks a person for input mid-flow | `flyte.new_condition` with `data_type=str` | One question, one answer, no form. |
| Computer use (Copilot Studio) | An agent operates a user interface | [No equivalent](no-equivalent.md) | |
| Copilot in Power Automate, Power Automate plugin for AI assistants | Build and edit flows by chatting | Claude Code with this skill | |

## Licensing terms users mention

| Power Automate term | What it does there | Union equivalent | Notes / differences |
|---|---|---|---|
| Power Automate Premium (per user) | User licence for premium connectors and attended RPA | Not applicable | No per-user licence for builders or for connectors. |
| Power Automate Process (formerly per flow), Hosted Process | Capacity licence for one flow or one unattended bot | Not applicable | No per-flow or per-bot licence. |
| "Premium" on a connector | The connector needs a paid licence | Not applicable | Calling any API costs only the compute time of the step. |
| Power Platform request limits (40,000 / 250,000 per day) | Daily action quota per licence | Not applicable | No action quota. |
| Pay-as-you-go | Per-run billing | Compute-based billing | Ask the platform team for the rates. |

## Other surfaces

| Power Automate term | What it does there | Union equivalent | Notes / differences |
|---|---|---|---|
| Power Automate mobile app, buttons, widgets (deprecated August 31, 2026) | Run instant flows from a phone | [No equivalent](no-equivalent.md) | The Union UI works in a mobile browser. |
| Workflows app in Microsoft Teams, When a Teams webhook request is received | Flows built and run inside Teams, including incoming webhooks | [No equivalent](no-equivalent.md) inside Teams | Teams webhook addresses are themselves Power Automate flows. To post to Teams without Power Automate, call Microsoft Graph from a task; Graph posts channel messages only on behalf of a signed-in account, so this needs a service account, not just an app registration. |
| Automate menu in SharePoint and OneDrive, Automate tab in Excel | Start a flow from inside the app | [No equivalent](no-equivalent.md) | Start the workflow from Union, on a schedule, or from the web address in pattern 4. |
| Power Apps calling a flow | App button runs a flow | The app calls the web address in pattern 4 | |
| Classic Dataverse workflows, SharePoint workflows | Older workflow engines | A workflow, as for cloud flows | |
| Export to Logic Apps | Moves a flow to Azure Logic Apps | Not applicable | |
