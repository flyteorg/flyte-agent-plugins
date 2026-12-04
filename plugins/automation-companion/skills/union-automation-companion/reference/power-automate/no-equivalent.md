# Power Automate features with no Union equivalent

Say the "What to tell the user" sentence once, plainly, then offer the closest alternative. Do
not present the alternative as if it were the same feature, and do not invent one that is not
listed here.

## Building and triggering

| Power Automate feature | Why there is no equivalent | What to tell the user | Closest alternative |
|---|---|---|---|
| Connector catalogue (prebuilt actions for Outlook, SharePoint, Teams, Excel Online, Dataverse, SAP ERP, SQL Server and about a thousand others) | Union runs Python code; it ships no catalogue of prebuilt actions for business systems | "There is no ready-made action for that system on Union. The step calls the system's API directly, so I will write that call." | A task that uses the system's Python library or `httpx`. For Microsoft 365, Microsoft Graph with an app registration whose client secret is stored as a Union secret. |
| Connector triggers: When a new email arrives (V3), When an item is created, When a file is created, When a row is added, modified or deleted, When a new response is submitted | Union starts a flow on a schedule, from a webhook, or when a new file is published under a name. Nothing watches a mailbox, list, folder or table | "Union cannot be woken up by a new email or a new list item. The flow will check every few minutes for what is new instead." | A `flyte.FixedRate` trigger plus a step that lists items created in the last window (pattern 3). If the source system can send webhooks, the web address from pattern 4. |
| Start a run from a file landing in a storage folder, a queue message or a database change | Nothing watches a storage folder, a queue or a table. A flow can start when a file is published on Union under a name (`flyte.OnArtifact`), which is not the same as a file appearing in a folder | "Nothing built in starts a flow when a file lands in a folder or a row changes." | Polling on a schedule (pattern 3); the webhook (pattern 4) if the source can call a web address; `flyte.OnArtifact` (pattern 3) when another flow on Union produces or collects the file. |
| Trigger Concurrency Control: at most one run at a time, with waiting runs | A trigger starts every scheduled run regardless of runs still in progress | "Union will not hold back a scheduled run because the previous one is still going." | Make the flow safe to overlap (each run handles only its own time window), or lengthen the interval. Parallelism *inside* a run can be capped. |
| Response action: reply to the HTTP caller with the flow's result | The built-in web service replies at once with the run's name and link | "The caller gets a run link straight away, not the result." | The caller asks for the result later (`GET /run/{name}` on the same service), or the last step of the flow posts the result back to the caller. |
| For a selected item / file / row, Automate menu in SharePoint and OneDrive, Automate tab in Excel, flows inside Microsoft Teams (Workflows app), Power Apps flow panel | Union is not embedded in Microsoft 365 or Power Apps | "The flow will not appear in the SharePoint, Excel, Teams or Power Apps menus." | Run it from Union with the item's ID as input, on a schedule, or have the app call the web address from pattern 4. |
| Power Automate mobile app buttons and widgets | No mobile app | "There is no phone button for this." | The Union UI in a mobile browser. |
| Designer canvas (new designer, classic designer), drag-and-drop editing, templates gallery | A Union workflow is a Python file | "There is no canvas to drag steps on. You describe the change and I edit the flow; the run page shows each step of a run as it executes." | Claude Code with this skill. |
| Static result, flow checker, solution checker | No designer-side mocking or checking | "There is no checker panel; I test the flow by running it locally first." | `flyte run --local`, sample data in the step, ordinary Python tests. |
| Secure inputs / Secure outputs | Inputs and outputs of every step are recorded and visible to people with access to the project | "Union cannot hide one step's inputs or outputs on the run page." | Never pass a sensitive value between steps. Read the secret inside the step that needs it and return only non-sensitive results. |

## Approvals and people

| Power Automate feature | Why there is no equivalent | What to tell the user | Closest alternative |
|---|---|---|---|
| Approvals center, Approvals app in Microsoft Teams, actionable email in Outlook | A paused run waits for an answer on its own run page or from the command line; there is no inbox of requests | "The approver will not get an Approve / Reject card in Teams or Outlook. They answer on the run's page in Union." | A step that emails or posts the run link to the approver before the flow pauses. `flyte get run --paused-only` lists runs waiting for someone. |
| Assigned to (named approvers), Reassign | A paused question is not addressed to anyone; whoever has access to the project can answer | "Union does not restrict the answer to a named approver." | Put the approver's name in the question and send them the link. Restrict who has access to the project. |
| Approve/Reject - Everyone must approve; Custom Responses - Wait for all responses; sequential approvals as one action | One question takes one answer | "There is no single step that waits for several people." | One question per approver, asked one after another or side by side, and combined in code. |
| Responses with approver name, comments and response date | The answer is a single value: yes/no, a number or a text | "The approver's comment and identity are not returned to the flow." | Ask for a text answer and have the approver type their decision and comment. |
| "Provided by run-only user" connections, run-only users per flow | A workflow runs with the secrets of its project, and access is granted per project, not per flow | "The flow cannot act as whoever started it, and I cannot share just this one flow as run-only." | A separate project for flows that a wider group may run; an administrator assigns roles there. |

## Desktop automation (RPA)

| Power Automate feature | Why there is no equivalent | What to tell the user | Closest alternative |
|---|---|---|---|
| Desktop flows, Power Automate for desktop, recorder, UI elements and selectors, UI automation, Mouse and keyboard, image-based automation, OCR on screen | Union runs code in Linux containers with no screen and no Windows session | "Union cannot click through a Windows application. We replace the clicks with a direct call to the system behind the screen." | The application's API, database, file export or command-line interface, called from a task. Ask which system the desktop flow operated and what it read or entered. |
| Attended mode, Picture-in-picture, running on the maker's own PC | Runs happen on the cluster, never on a person's desktop | "The automation will not run on your PC or alongside you." | A run on demand with inputs; an approval step where a person must decide. |
| SAP automation (SAP GUI scripting), Terminal emulation (3270 / 5250) | No SAP GUI, no terminal emulator | "Union cannot drive SAP GUI or a green-screen session." | SAP OData services or BAPIs (`pyrfc`); the host system's API or database. If neither exists, the step cannot be moved until one does: say so. |
| Desktop app actions for Excel, Word and Outlook | The Office desktop apps are not installed | "Excel itself will not be opened." | Read and write the workbook file with `openpyxl` or `pandas`; mail through Microsoft Graph. Macros (VBA) do not run and must be rewritten in Python. |
| Run PowerShell script, Run VBScript, Run DOS command | Windows-only scripting | "Windows scripts do not run on Union." | Rewrite the script's logic in Python. |
| Browser automation with a signed-in user's browser and extensions | No interactive browser | "There is no visible browser and nobody is signed in to it." | A headless browser in a task (pattern 12), for web pages only, signing in with credentials from a Union secret. Sites that require interactive multi-factor sign-in cannot be automated this way. |
| Self-healing, Repair with Copilot | Nothing repairs a broken page selector at run time | "If the page changes, the step fails and I fix the code." | Retries for flaky pages; a screenshot saved by the step for diagnosis. |
| Machines, machine groups, hosted machines, hosted machine groups, run queues, bots | No machines to register or license | "There are no machines to manage. Each step gets its own container, sized in the code." | `flyte.Resources(cpu=, memory=)`. |
| Work queues with stored items, statuses (Queued, Processing, Processed, Business exception, IT exception), priority and expiry | No persistent queue between runs | "Union has no work queue you can add items to and watch drain." | Within one run, fan out over the items (pattern 7): each item is a step with its own status and retries. Across runs, keep the items in your own database table and have a scheduled flow pick up the open ones. |
| Video logs, screen recordings of a run | No screen | "There is no recording of the run." | Step logs; screenshots from a headless-browser step. |

## Governance, administration, analysis

| Power Automate feature | Why there is no equivalent | What to tell the user | Closest alternative |
|---|---|---|---|
| Data loss prevention (DLP) / data policies, connector action control, endpoint filtering, tenant isolation | No policy layer decides which systems a workflow may combine | "Union has no DLP policies for flows." | Network rules on the cluster and control over which secrets each project holds: both are the platform team's to set. Code review in Git. |
| Managed Environments, CoE Starter Kit, Automation Kit | No governance toolkit | "There is no admin toolkit of that kind." | Projects, roles and Git. |
| Audit logs in Microsoft Purview | No general audit log is documented | "I cannot point you to an audit log of every change." | Git history for the code; each run records who started it; trigger changes are recorded. Ask the platform team for anything beyond that. |
| On-premises data gateway | No gateway product | "There is no gateway to install." | Steps run on your organisation's cluster. Reaching an on-premises system is a network connection the platform team sets up; then the step connects to it directly. |
| Analytics (usage and error charts per flow) | No built-in charts per workflow | "There is no analytics tab." | List runs with `flyte.remote.Run.listall(...)` and count them in a small script or report. |
| Process mining, task mining, Process Mining desktop app | Not an orchestration feature | "Union does not do process mining." | A workflow can extract and prepare the event log for a process mining tool. |
| Business process flows | A guided-stages user interface in model-driven apps | "That is a screen in the app, not something Union replaces." | None. The automations behind the stages can be workflows. |
| Licensing units: Premium, Process (per flow), Hosted Process, premium connectors, Power Platform request limits, AI Builder credits / Copilot Credits | Union has none of these units | "There is no premium connector or per-flow licence on Union; you pay for the compute the steps use." | None needed. |

## AI

| Power Automate feature | Why there is no equivalent | What to tell the user | Closest alternative |
|---|---|---|---|
| AI Builder prebuilt models (Invoice processing, Receipt processing, Text recognition, ID reader, Business card reader, Sentiment analysis, Entity extraction, Key phrase extraction, Language detection, Category classification), Document processing | Union ships no prebuilt AI models | "There is no ready-made invoice or receipt model. The step sends the document to an AI service and asks for the fields." | A task that calls a language model or document AI service; its API key is a Union secret. Check extracted fields in code before using them. |
| Computer use (an agent operating a screen) | No screen | "An agent on Union cannot operate a desktop." | An agent whose tools are tasks that call APIs. |

