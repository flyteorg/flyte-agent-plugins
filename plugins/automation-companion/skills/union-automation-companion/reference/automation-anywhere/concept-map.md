# Automation Anywhere to Union: full concept map

Grouped the way the Automation 360 documentation groups its features (overview and licences, Build
automations, Automation Co-Pilot, Manage, Configure, Monitor, Automation and generative AI, Document
Automation, Automation Anywhere Cloud Service and APIs, and the surrounding products). Terms are
spelled as the vendor spells them. "No equivalent" links to [no-equivalent.md](no-equivalent.md),
which says what to tell the user and what to build instead. Pattern numbers refer to
[patterns.md](patterns.md).

Union words used below, once: a **task** is a Python function marked `@env.task`; a **workflow** is
a task that calls other tasks; an **environment** (`flyte.TaskEnvironment`) names the container
image, size and secrets its tasks use; a **run** is one execution; a **project** and **domain**
(`development`, `staging`, `production`) are where things are deployed.

## 1. Platform and Control Room

| Automation Anywhere term | What it does there | Union equivalent | Notes / differences |
|---|---|---|---|
| Automation 360 | The automation platform (cloud or On-Premises). | Union | Bots become Python workflows run on a cluster. |
| Control Room | Web application to manage, run, schedule and monitor bots. | Union UI plus the `flyte` command line | Runs, tasks, schedules (triggers), secrets and apps are visible there. No bot editor in it. |
| Automation Workspace | Web workspace for building and deploying automations. | The user's own folder of Python files, with Claude Code | Building happens in files, not in a browser editor. |
| Automation (left pane), Files and folders, `\Bots\` folder | The repository of bots. | A Git repository of `.py` files | Union stores deployed task versions, not the source tree. |
| Home, My Automations, Recently visited | Landing page. | Runs list in the Union UI | No personal home page concept. |
| Manage (left pane) | Devices, Device pools, Packages, Credentials, Global values, Queues, Event triggers. | Mostly not needed | Credentials map to secrets; the rest have no counterpart (see sections 5 and 6). |
| Administration (left pane) | Users, Roles, Licenses, Settings, Audit log. | Union user management, done by a Union admin | See section 7. |
| Automation 360 Pure Cloud / On-Premises | Where the Control Room is hosted. | Not a builder concern | The Union admin owns the deployment. |
| Bot Creator, Citizen Developer, Attended Bot Runner, Unattended Bot Runner licences | Per-user and per-runner licences. | No equivalent | [no-equivalent.md](no-equivalent.md): no per-bot or per-runner licences. |
| Agentic App Store (formerly Bot Store) | Marketplace of bots, templates, packages. | No equivalent | Python libraries from PyPI go in the image. |
| Automation templates | Prebuilt bot structures. | The patterns in [patterns.md](patterns.md) | Copy and adapt. |

## 2. Build automations: Task Bots, Bot editor, actions and packages

| Automation Anywhere term | What it does there | Union equivalent | Notes / differences |
|---|---|---|---|
| bot, automation | A software robot that performs a task. | A workflow: a task that calls other tasks | The vendor uses both words; treat them as the same thing. |
| Task Bot | The standard bot type, built from actions. | A workflow in one Python file | One task per step (pattern 1). |
| Bot editor (Flow / List / Dual view) | Browser editor for bots. | The Python file; the run page shows the steps as they ran | No drag-and-drop editor. |
| action | One building block (Open workbook, Get method). | A line or a few lines of Python | |
| package, package version, Manage > Packages | Versioned set of actions. | A Python library named in the image: `.with_pip_packages("openpyxl")` | Versions are pinned in the file (`"openpyxl==3.1.5"`), not in a console. |
| Step package | Groups actions under a name. | A task (one function per step), or `with flyte.group("name"):` around several calls | The step name is the function name. |
| Comment package | Notes in the bot. | Python comments and docstrings | |
| If package (If / Else if / Else) | Branching. | `if` / `elif` / `else` | |
| Loop package (For n times, For each row in worksheet, For each item in the list, While), Continue, Break | Loops and iterators. | `for` / `while`, `continue`, `break` | Run iterations in parallel with `flyte.map.aio` (pattern 5). |
| Task Bot package: Run (parent bot, child bot) | Calls another bot with input values and gets outputs back. | A task awaiting another task | Pattern 1. A child in another file is imported like any Python function; if it uses a different environment, list it in `depends_on=[...]`. |
| Task Bot package: Pause, Stop | Pause or stop from within a bot. | Pause: `flyte.new_condition` (pattern 8). Stop: `raise` or `return` | `flyte abort run <name>` stops a run from outside. |
| Delay package, Wait package | Wait a fixed time or for a screen or window. | `await asyncio.sleep(seconds)` | Waiting for a window has no equivalent (no screen). |
| Error handler package (Try, Catch, Finally, Throw) | Structured error handling. | `try` / `except` / `finally` / `raise` | Pattern 6. Catch `flyte.errors.RuntimeUserError`; `.code` holds the original error type. |
| "On error, continue with next action" | Keep going after an error. | `except` that records the error and carries on; `return_exceptions=True` in `flyte.map.aio` | |
| Auto-retry settings (deployment level) | Re-deploy a failed run up to 3 times. | `@env.task(retries=3)` on the step | Per step, not per bot. A wait between tries: `flyte.RetryStrategy(count=3, backoff=flyte.Backoff(...))`. |
| Time out (Advanced settings) | Per-bot time limit. | `@env.task(timeout=timedelta(minutes=10))` per step | Caught as `flyte.errors.TaskTimeoutError`. Not enforced in local runs. |
| REST Web Services package, SOAP Web Service package | Call web APIs. | `httpx` (or `requests`) in a task | Pattern 3. |
| Excel basic / Excel advanced package, Microsoft 365 Excel | Read and write workbooks. | `openpyxl` or `pandas` in a task | Pattern 4. No Excel application is involved; macros cannot be run. |
| CSV/TXT package, Data Table package | Read delimited files, table operations. | Python `csv` module or `pandas` | |
| Database package | Connect and run SQL. | The database's Python driver (`pyodbc`, `psycopg`, `oracledb`...) in a task | Connection password is a secret. |
| Email package, Microsoft 365 Outlook package | Send and read mail. | The mail system's API (Microsoft Graph, SMTP/IMAP libraries) in a task | No built-in mail action. For failure alerts use notifications (pattern 7). |
| File package, Folder package, FTP / SFTP package | Local files and transfers. | `flyte.io.File` / `flyte.io.Dir` between steps; storage or SFTP libraries to reach outside systems | A step's local disk disappears when the step ends; pass files on as `File`. |
| PDF package | Text, merge, split. | `pypdf` in a task | Pattern 9. |
| String, Number, Boolean, Datetime, List, Dictionary, JSON utilities, XML packages | Data handling. | Built-in Python | |
| Python Script, JavaScript, VBScript, DLL packages | Run scripts or libraries. | Python is the bot itself | Existing Python scripts can be pasted into a task. VBScript and DLLs do not run (Linux containers). |
| Logging package (formerly Log To File) | Write log lines. | `print(...)` or `logging` in a task | Shown under the step on the run page and by `flyte get logs`. |
| Message box package, Prompt package | Show or ask on the user's screen. | No equivalent | Ask before the run (inputs) or pause for an answer (pattern 8). |
| Salesforce, ServiceNow, SAP BAPI, Workday, Microsoft Teams, SharePoint, Google packages | SaaS connectors. | The system's Python client or REST API in a task | No built-in connectors; credentials as secrets. |
| SAP package (SAP GUI), Terminal Emulator package | Desktop SAP and mainframe screens. | No equivalent | [no-equivalent.md](no-equivalent.md). |
| Simulate keystrokes, Mouse, Clipboard, Window, Application, Screen, Image Recognition, OCR packages | Desktop interaction. | No equivalent | [no-equivalent.md](no-equivalent.md). |
| Analyze package (Open, Close) | Tags variables for Bot Insight. | A report step (pattern 11) | Per run only. |
| Workload package (Insert work item, Update work item) | Queue operations from a bot. | Not needed | See section 5. |
| Generative AI packages (Prompt AI, Chat AI), AI Skills package: Execute | Call a model from a bot. | A task that calls the model through its library | See section 9. |
| Package SDK, Connector Builder | Build custom packages or API connectors. | No equivalent | Write the API call in Python. |
| Debug, Breakpoints, Watched variables | Debugger in the editor. | `flyte run --local ...` and prints; every step's inputs and outputs on the run page | |
| Code analysis | Policy checks on bots. | No equivalent | Linters in Git. |

## 3. Variables

| Automation Anywhere term | What it does there | Union equivalent | Notes / differences |
|---|---|---|---|
| Variable ("Your variables") | Named value in a bot. | Python variable | |
| Use as input | Value passed into the bot. | Function parameter | Given on the command line as `--name value`. |
| Use as output | Value passed back to the parent. | Return value | Several outputs: return a tuple or a small record type. |
| Default value | Starting value. | Parameter default: `region: str = "Northeast"` | |
| Constant (read-only) | Cannot be overwritten. | Upper-case constant at the top of the file | By convention only. |
| String, Number, Boolean, DateTime | Basic types. | `str`, `int` / `float`, `bool`, `datetime` | Inputs and outputs of tasks need a type hint. |
| List, Dictionary | Collections. | `list[str]`, `dict[str, str]` | Say what is inside; avoid `Any`, and avoid empty (`None`) values inside them. |
| Record, Table / Data Table | A row, a table. | A `@dataclass`, a `list` of them, or a pandas DataFrame | |
| File | A file reference. | `flyte.io.File` | `await File.from_local(path)`, `await f.download()`. |
| Credential variable | Secret value from the Credential Vault. | A secret read from an environment variable | Pattern 3. |
| Work Item variables (`workItem`, `workItemResult`) | The current queue item and its result. | The item passed to the per-item task and what it returns | Pattern 5. |
| Form, Window, Session variables | Form data, a window, an Excel/terminal session. | No equivalent | No forms, windows or shared application sessions. |
| Predefined variables (AATaskName, AAControlRoom, Machine...) | System values. | `flyte.ctx()` inside a task (run name, action) | Machine and desktop values do not exist. |
| Global values | Admin-set values shared across bots. | No equivalent | Constants or inputs; see [no-equivalent.md](no-equivalent.md). |
| Type conversion | Convert between types. | `str(x)`, `int(x)`, `float(x)` | |

## 4. Recorders, triggers and schedules

| Automation Anywhere term | What it does there | Union equivalent | Notes / differences |
|---|---|---|---|
| Universal Recorder, Capture action | Record clicks and typing on objects. | No equivalent | Web pages: headless browser written in code (pattern 10). |
| AISense Recorder | Computer-vision recording for Citrix and legacy screens. | No equivalent | [no-equivalent.md](no-equivalent.md). |
| Generative Recorder | AI fallback when recorded objects are not found. | No equivalent | Nothing is recorded, so nothing drifts in that way. |
| Run > Schedule, Run once / Run repeatedly, Time zone | Time-based start. | `flyte.Trigger` with `flyte.Cron("0 7 * * 1-5", timezone="America/New_York")` | Pattern 2. Installed with `flyte deploy`. Run once: start it by hand, or deploy and remove the trigger afterwards. |
| Scheduled activities page | List and manage schedules. | Triggers in the Union UI; `flyte get trigger` | `flyte update trigger NAME TASK --deactivate`, `flyte delete trigger NAME TASK`. |
| Triggers: Email, File and Folder, Microsoft 365 Outlook, ServiceNow, web triggers | Start on an event. | No watcher for these systems | A schedule that checks for new items, a webhook the system calls, or `flyte.OnArtifact` when the file is published by another bot (pattern 2); [no-equivalent.md](no-equivalent.md). |
| Triggers: Hot key, Interface, Window, Process, Service | Start on a desktop event. | No equivalent | No desktop. |
| Incoming webhook trigger | A URL another system calls to start a bot. | A webhook: `FlyteWebhookAppEnvironment` (pattern 2) | Deployed next to the bot; the caller POSTs the inputs as JSON and gets the run link back. |
| Run with event triggers, Event triggers page | Attach triggers to Bot Runner users. | No equivalent | |
| Run > Run now, Run bot now | Start a bot immediately. | `flyte run file.py task` or `flyte run deployed-task env.task` | |

## 5. Manage: devices, Workload Management, credentials, workspaces and lifecycle

| Automation Anywhere term | What it does there | Union equivalent | Notes / differences |
|---|---|---|---|
| Bot Agent, device, default device | Software and machine a bot runs on. | No equivalent needed | Union starts a container for each step. |
| Bot Runner (attended, unattended) | The licensed identity and machine that runs bots. | No equivalent needed | All runs are unattended. Attended has no equivalent. |
| Device pools | Groups of runners sharing work. | No equivalent needed | Parallelism is `concurrency=` in `flyte.map.aio`. |
| Run-as users, device credentials, Auto-login | The Windows login a bot uses. | No equivalent | Access to systems is through secrets, not a logged-in session. |
| Multi-user device, RDP-based deployment, Concurrent sessions | Several bot sessions on one server. | No equivalent needed | |
| Automation priority | Order when runners are busy. | No equivalent | Runs start when submitted; capacity is the Union admin's concern. |
| Preload packages | Cache packages on a device. | Image built once and reused; `reusable=flyte.ReusePolicy(...)` keeps containers warm | Pattern 5. |
| Workload Management (WLM) | Split work into items processed in parallel. | `flyte.map.aio(step, items, concurrency=N, return_exceptions=True)` | Pattern 5. |
| queue (Standard queue, Express queue) | Holds work items. | A Python list returned by a "load items" task | No standing queue: [no-equivalent.md](no-equivalent.md). Do not use Union's `queue=` setting for this; it is a capacity lane. |
| work item, Work Item Structure, work item template | One record and its columns. | A `@dataclass` | |
| Insert Work Items (CSV), Workload package: Insert work item | Add items. | The loading task reads them from the source (file, table, API) | |
| Work item statuses: New, Ready to run, Active, Completed, Failed, On hold, Data error | Item lifecycle. | Status of each per-item step in the run (running, succeeded, failed) | No On hold or Data error; validate items in the loading step. |
| Max auto retry attempt | Retries for failed items. | `retries=` on the per-item task | |
| Re-process, Mark complete | Bulk actions on items. | `flyte rerun <run> --recover` re-runs only failed steps | Pattern 7. |
| Run with queue (Run bot with queue), Add running time | Deploy a bot against a queue, in time windows. | Run or schedule the workflow | Time windows: a schedule. |
| Queue owners / participants / consumers | Who may edit, add to, or run a queue. | Project access | No per-queue roles. |
| Credential Vault | Encrypted store for credentials. | Union secrets | `flyte create secret NAME --project P --domain D` (asks for the value). |
| Credential, Attribute (Standard, User-provided, Masked) | A credential and its fields. | One secret per field | User-provided (per-person) values have no equivalent. |
| Locker; Owners / Managers / Participants / Consumers | Who can use which credentials. | No equivalent | Scope secrets by project and domain; [no-equivalent.md](no-equivalent.md). |
| Credential package: Assign; "Insecure string" | Put a vault value into a variable. | `secrets=[flyte.Secret(key="NAME", as_env_var="VAR")]` then `os.environ["VAR"]` | Never print it. |
| External key vault (CyberArk, AWS Secrets Manager, Azure Key Vault, HashiCorp Vault...) | Keep credentials in another vault. | No builder-facing equivalent | Platform set-up question for the Union admin. |
| Private workspace | The builder's own area for building and testing. | The laptop: `flyte run --local`, then runs in the `development` domain | |
| Public workspace | Shared area bots are deployed from. | Deployed tasks: `flyte deploy file.py env` | Deployed tasks can be run by name and scheduled. |
| Check in, Check out, Clone, Copy | Move bots between workspaces. | Git commit, pull, branch | No check-out lock. |
| View history, Compare bot versions | Version history and diff. | Git history and diff | Union also keeps each deployed version of a task. |
| Production label | Marks the version to run. | The version deployed to the `production` domain; `flyte deploy --version v1.0.0` names one | A trigger can pin `task_version=`. |
| Bot dependencies, dependency map | Child bots and files a bot needs. | Python imports; `depends_on=[other_env]` between environments | |
| Bot Lifecycle Management (Export bots, Import bots, promote) | Move bots between dev, test and prod Control Rooms. | `flyte deploy -d staging file.py env`, then `-d production` | Same file, three domains in one project. Secrets are created per domain. |
| Remote Git repository integration | Mirror check-ins to Git. | Git is the source of truth | |
| Folders, folder permissions | Organise and protect bots. | Projects | Access is granted per project and domain. |

## 6. Automation Co-Pilot, Process Composer and forms

| Automation Anywhere term | What it does there | Union equivalent | Notes / differences |
|---|---|---|---|
| Automation Co-Pilot (formerly AARI) | Where business users start requests and complete tasks. | No single equivalent | Runs are started from the Union UI, a command, a schedule or a custom web app. |
| Mozart Orchestrator, Process Composer, process automation | Designer for end-to-end processes mixing bots, people and agents. | A workflow: one task calling the steps | A run can wait for a person for hours or days; set a time limit on the pause. |
| Bot task, API Task (in a process), Process Task | Run a bot, an API Task or a sub-process. | Task calls | |
| Form task, Approval task, "Human task" | A person fills a form or approves. | `flyte.new_condition(...)`: one question, one typed answer | Pattern 8. Types: `bool`, `str`, `int`, `float`. |
| Document Validation task | A person checks extracted data. | A pause asking for the missing value | Pattern 9. No validator screen. |
| AI Agent task | An agent as a process step. | A task that runs an agent | Pattern 12. |
| Filter Task | Filter table data. | Python list filtering | |
| If/Else, Split and Merge, Go to, End Point | Branch, run in parallel, jump, end. | `if`/`else`; `asyncio.gather(...)` for parallel branches; loops and functions; `return` or `raise` | |
| Task expiration time | Time limit on a human task. | `timeout=` on the condition; catch `flyte.errors.ConditionTimedoutError` | |
| Interactive Forms, form builder, form elements | Multi-field forms. | No equivalent | [no-equivalent.md](no-equivalent.md). |
| Request, Requests page (Open, Completed, Failed, Cancelled) | One started process and its status. | A run and the Runs list | |
| Tasks page, Assign to me, Unassigned, Teams, Request Visibility | Task inbox and assignment. | No equivalent | `flyte get run --paused-only` lists waiting runs. |
| Automation Co-Pilot Desktop Assistant, attended automation | Start bots from the desktop. | No equivalent | |
| Embedded Co-Pilot in Salesforce, ServiceNow, Microsoft Teams | Start and work on requests inside other apps. | No equivalent | Those apps can start a run through an HTTP endpoint you build. |
| Schedule a process automation | Time-based start of a process. | `flyte.Trigger` (pattern 2) | |

## 7. Configure and administer: users, roles, settings

| Automation Anywhere term | What it does there | Union equivalent | Notes / differences |
|---|---|---|---|
| Users, Create user | People with access. | Union users, signed in through the company's single sign-on | Managed by the Union admin. |
| Roles (AAE_Admin, AAE_Basic, AAE_Bot Developer, AAE_Locker Admin, AAE_Queue Admin, AAE_Pool Admin), custom roles | Bundles of permissions. | Union roles and policies per project and domain (Admin, Contributor and Viewer are built in, per the Union docs) | Granted by a Union admin. No locker, queue or pool roles. |
| Folder permissions (Run and schedule, Check in, Check out, View content...) | Per-folder rights. | Per-project, per-domain rights | Typical set-up: builders can deploy to `development`, fewer people to `production`. |
| SAML single sign-on, Active Directory role mapping, two-factor authentication | Sign-in. | Handled by the company's identity provider in front of Union | Not something a builder configures. |
| Generate API-Key | Personal key for Control Room APIs. | An API key for calling Union from another system | Created by the Union admin or with the Union command-line plugin; ask the admin. |
| Administration > Settings (Email, Devices, Policies, Security...) | Platform configuration. | Platform configuration by the Union admin | |
| Licenses | Licence allocation. | No equivalent | |
| OAuth connections | Stored OAuth connections for packages. | Client ID and secret as secrets; token exchange in code | |

## 8. Monitor: activity, audit, notifications, analytics

| Automation Anywhere term | What it does there | Union equivalent | Notes / differences |
|---|---|---|---|
| Activity > In progress (Pause, Resume, Stop) | Live runs. | Runs list; `flyte get run --in-phase running` | Stop: `flyte abort run <name>`. No pause/resume of a run from outside. |
| Activity > Historical (Completed, Failed, Stopped, Timed out) | Past runs. | Runs list; `flyte get run`, `flyte.remote.Run.listall(...)` | Pattern 7. Statuses: succeeded, failed, aborted, timed out. |
| Operations Center, Automation Command Center, Monitoring dashboard | Combined monitoring views. | The Union UI's Runs list and each run page | No fleet dashboard. |
| Bot run clip, Record automation execution | Video of a run. | No equivalent | Inputs, outputs and logs of every step are kept. |
| Bot Agent logs, Preprocessing error messages | Why a deployment failed. | The failed step's error and logs on the run page; `flyte get logs <run> <action>` | |
| Audit log | Record of every user and system action. | No equivalent screen | [no-equivalent.md](no-equivalent.md). |
| Notifications, "Send email notifications", "Bot execution unsuccessful" | Alerts when a bot fails. | `flyte.notify.Email / Teams / Slack / Webhook` attached to the run or the trigger | Pattern 7. |
| Bot Insight: Operations dashboard, Business dashboard | Analytics on runs and business data. | A report on the run (`report=True`, `flyte.report`) | Pattern 11. No cross-run dashboards. |
| CoE Manager, CoE dashboard | Automation programme pipeline and ROI. | No equivalent | |
| Automation resiliency, pop-up handling, Interrupt handler package | Survive unexpected pop-ups. | Not needed | No screens, so no pop-ups. Resilience is `retries=`. |

## 9. Automation and generative AI

| Automation Anywhere term | What it does there | Union equivalent | Notes / differences |
|---|---|---|---|
| AI Agent Studio | Suite for building and governing AI agents. | Agents written in Python on Union | No studio screen. |
| AI Agent (Role, Goal, Action plan) | Model-driven agent that picks tools. | `flyte.ai.agents.Agent(instructions=..., model=..., tools=[...])` | Pattern 12. |
| Tools of an AI Agent (Task Bots, API Tasks, Processes, AI Skills) | What the agent may call. | Tasks passed in `tools=[...]` | The task's docstring tells the model when to use it. |
| Human in the Loop (tool) | Agent hands off to a person. | A tool that pauses with `flyte.new_condition` | |
| AI Skills (formerly Prompt Template), System prompt, User prompt | Reusable prompt plus model. | A task containing the prompt and the model call | Reuse by importing the function. |
| AI Skills package: Execute; Generative AI packages: Prompt AI, Chat AI | Call a model from a bot. | One task that calls the model library (`litellm`, `anthropic`, `openai`) | A step in a workflow, not an agent. |
| Model connections (Amazon Bedrock, Azure OpenAI, Google Vertex AI, OpenAI, Automation Anywhere provided models) | Central list of model access. | A secret holding the provider key, plus the provider's library in the image | No connections page. |
| Grounded by knowledge base / data store / Enterprise Knowledge | Answers grounded in documents (RAG). | Built in tasks: retrieve from your document store, pass the text to the model | Nothing built in. |
| AI Guardrails (Data masking, Toxicity) | Checks on prompts and responses. | No equivalent | A masking step you write. |
| AI Governance (AI prompt log, Event log, AI Agent Governance Logs) | Audit of model interactions. | The run page records each tool call with inputs and outputs | No dedicated log screens or dashboard. |
| AI Evaluations, Runtime monitoring for AI Agents | Score agent and skill output. | No equivalent | Write checks as tasks. |
| Agent Interoperability, Agent connections, MCP servers | Expose automations as MCP tools; call external MCP servers. | Union can serve MCP (`flyte.ai.mcp`) and agents can use MCP servers (`mcp_servers=`) | Exists in the SDK; not tested for this skill. Verify before promising. |
| UI Agents package, Computer Use model connections, AI Agent (Local) | Agents that operate a browser or desktop. | No equivalent | |
| Process Reasoning Engine (PRE), Goal-Based Agents | Vendor reasoning layer and conversational agents in Co-Pilot. | No equivalent | An agent's reasoning is the model you choose. |
| Automator AI: Co-Pilot for Automators, Autopilot, Suggest next actions, AA Code | AI help for building automations. | Claude Code with this skill | |

## 10. Document Automation

| Automation Anywhere term | What it does there | Union equivalent | Notes / differences |
|---|---|---|---|
| Document Automation (successor to IQ Bot) | Extract data from documents. | No built-in product | Pattern 9 builds it from parts. |
| learning instance, document types (Invoices, Receipts, User-defined...) | A configured extractor per document type. | An extraction task you write (rules or a model call) | Nothing pre-trained. |
| Form fields, Table fields | What to extract. | Keys of the dictionary the extraction task returns | |
| confidence threshold, Validation rules | When to send a document to a person. | An `if` on your own checks (field missing, wrong format) | A model's own confidence is not a calibrated score. |
| validation queue, Automation Co-Pilot validator, Validation feedback | Human correction screen that also improves extraction. | A pause asking for the value (pattern 9) | No validator screen, no learning from corrections. |
| Document Extraction package, Document Classifier package | Bot actions for extraction and classification. | Tasks | |
| Generative AI-driven data extraction | Extraction by prompt. | A task that sends the document text to a model | |
| Output folders Success / Invalid / Failed | Where results land. | Return values; files as `flyte.io.File` | |

## 11. Automation Anywhere Cloud Service and Control Room APIs

| Automation Anywhere term | What it does there | Union equivalent | Notes / differences |
|---|---|---|---|
| API Task | Cloud-run automation without a desktop. | A task | This is the normal case on Union. |
| Invoke API Tasks in form (Real-time), as endpoints | Immediate response from a pre-warmed cloud device. | A web app on Union (FastAPI) for request/response work | Tasks start in seconds, not instantly; use an app when a caller waits for the answer. |
| Invoke API Tasks in process (On-demand) | Background run. | A task call inside a workflow | |
| API Task allocation, concurrency limit, apitaskrunner | Capacity and identity for API Tasks. | No equivalent needed | |
| Control Room APIs, Authentication API | REST APIs to operate the Control Room. | The `flyte` Python package and command line | `flyte.init_from_config()` or an API key. |
| Bot Deploy API | Start a bot from outside. | A webhook: `FlyteWebhookAppEnvironment` | Pattern 2. The caller POSTs the inputs as JSON. |
| Callback URL | Called when the bot finishes. | A webhook notification on success or failure (pattern 7) | |
| Workload Management API | Add work items over the API. | Start a run with the items as input | |
| Credential Vault API | Manage credentials over the API. | `flyte create secret`, `flyte get secret`, `flyte delete secret` | |
| Automations Scheduler API, Trigger API | Manage schedules and triggers. | `flyte deploy`, `flyte get/update/delete trigger` | |
| Bot Execution Orchestrator API, Audit API, BotInsight API | Run status, audit, analytics. | `flyte.remote.Run.get/listall`, `flyte get run` | No audit or analytics API. |
| BLM API, Repository Management API | Export, import, file management. | Git and `flyte deploy` | |

## 12. Surrounding products

| Automation Anywhere term | What it does there | Union equivalent | Notes / differences |
|---|---|---|---|
| Process Discovery, PDD | Capture how people work and document it. | No equivalent | |
| CoE Manager | Track the automation pipeline and ROI. | No equivalent | |
| IQ Bot (end of life) | Older document product. | See section 10 | |
| MetaBot (Enterprise 11) | Legacy reusable bot logic. | Shared Python functions and tasks | |
| Bot migration package | Convert Enterprise 11 bots. | No converter | Bots are rebuilt from a description of their steps, not converted. |
