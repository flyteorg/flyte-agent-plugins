# Copilot Studio to Union: full concept map

Grouped the way the Copilot Studio documentation groups its features. Terms are spelled as
Microsoft spells them (docs as of December 2026); older names users still say are in brackets.
"No equivalent" links to [no-equivalent.md](no-equivalent.md). Code for the "Union equivalent"
column is in [patterns.md](patterns.md).

Two things to know about the current Copilot Studio docs:

- Microsoft now splits the product into three "harnesses". Topics, nodes, entities, variables and
  agent flows belong to the **standard harness** (also reached via "classic experience"). The
  **Microsoft Copilot harness** is the reasoning runtime (skills, memory, Workflows) and the
  **Customer Conversation harness** is voice/chat customer service. Users rarely say "harness";
  they say "agent", "topic", "flow". The mapping below works for all three.
- Union has no drag-and-drop canvas. Everything in the right-hand column is Python that Claude
  writes; the user sees the result as a run page with one box per step.

## Agents

| Copilot Studio term | What it does there | Union equivalent | Notes / differences |
|---|---|---|---|
| agent [copilot, bot, chatbot, classic chatbot, Power Virtual Agents bot] | An AI assistant that follows instructions, uses knowledge and calls tools | `flyte.ai.agents.Agent(...)` run inside a task | The agent is an object in a Python file; a task runs it so each conversation turn or autonomous run is a tracked run |
| Microsoft Copilot Studio [Power Virtual Agents, PVA] | The web studio where agents are built | Claude Code plus a Python file; the Union web UI shows runs, apps and schedules | No visual designer. See no-equivalent |
| Create from description / Create blank agent | Start an agent from a sentence or from nothing | Tell Claude what the agent should do; it writes the file | |
| Agent name, description | Display name and what the agent is for | `Agent(name=...)`; on a chat page `title=` and `subtitle=` | |
| Instructions | The central directions the agent follows; `/` references tools | `Agent(instructions="...")` | Refer to tools by their function name in the text. No 8,000-character cap |
| Suggested prompts [starter prompts, conversation starters] | Clickable example prompts on the welcome page | `prompt_nudges=[{"label": ..., "prompt": ...}]` on the chat page | |
| Primary language / secondary languages | Languages the agent speaks | Say it in the instructions ("Answer in the user's language") | No per-language authoring of messages |
| harness (Microsoft Copilot / Customer Conversation / standard) | The runtime behind an agent | No counterpart; there is one way to run an agent | |
| Agent Builder [Copilot Studio lite], declarative agents | Lightweight agents inside Microsoft 365 Copilot | No equivalent | Union agents do not appear inside Microsoft 365 Copilot. See no-equivalent |
| Agent skills (Microsoft Copilot harness) | Markdown instructions the agent loads for a kind of job | `Agent(skills=[...])`: extra text or text files appended to the instructions | Always loaded, not picked on demand |

## Orchestration

| Copilot Studio term | What it does there | Union equivalent | Notes / differences |
|---|---|---|---|
| generative orchestration | The agent picks tools, topics, knowledge and other agents from their names and descriptions, chains them, asks for missing inputs, writes the reply | The `Agent` loop: the model picks tools from function name + docstring, calls them, reads results, repeats until it answers | This is the only way an `Agent` works |
| classic orchestration | Topics fire on trigger phrases; tools only run from topics; replies are authored | A fixed workflow (a task that calls tasks, with plain `if`) | There is no trigger-phrase matcher. A classic topic becomes either a tool or a fixed workflow |
| description (of a tool, topic, agent, knowledge source) | What the orchestrator reads to decide what to use | The docstring of the tool function | Write it the way you wrote the description; fold old trigger phrases in |
| plan / planner | The steps the orchestrator decided to take | The sequence of tool calls in one agent run, visible on the run page | Not stored as a separate object |
| Multi-step chaining | Several tools called in sequence for one request | Same: the loop continues until the model stops calling tools (`max_turns` caps it) | |
| Input filling ("Dynamically fill with AI") | The agent fills tool inputs from the conversation or asks | The model fills the function arguments; if something is missing it answers with a question | In a chat page the user answers in the next message |
| Deep reasoning | Slower, more thorough model for hard steps | Pick a stronger `model=` for that agent | |

## Topics

| Copilot Studio term | What it does there | Union equivalent | Notes / differences |
|---|---|---|---|
| topic | A piece of conversation built from nodes | Under an agent: one tool (function) per topic. Without an agent: one fixed workflow per topic | Choose by whether the agent should decide when it runs |
| trigger phrases ("User says a phrase") | Phrases that start the topic in classic orchestration | No equivalent as a mechanism; put the phrases into the tool's docstring | See no-equivalent |
| "The agent chooses" (by description) | Topic starts when its description matches | Tool docstring | Direct match |
| Topic details: name, display name, Description | Identify and describe the topic | Function name and docstring | |
| Topic inputs and outputs | Values passed into and out of a topic | Function parameters and return value, with type hints | |
| Go to another topic [Redirect] | Call another topic and come back | Call another function / task | |
| End current topic / End all topics / End Conversation | Stop the topic or conversation | `return` | A chat conversation ends when the user stops typing |
| Topic On/Off | Disable a topic | Remove the tool from `tools=[...]` | |
| Topic checker | Lists errors before publishing | Claude runs the code locally first; errors show there | |
| Other topic triggers: A message is received, An activity occurs, A custom client event occurs, The conversation changes, It's invoked, It's redirected to, The user is inactive for a while, A plan completes, An AI-generated response is about to be sent | Start a topic on a conversation event | No equivalent as triggers | For "response is about to be sent" checks, put the rule in the instructions or check `result.summary` in the task before returning |

## System topics

| Copilot Studio term | What it does there | Union equivalent | Notes / differences |
|---|---|---|---|
| Conversation Start [Greeting] | Greets the user | Chat page `subtitle=` and `prompt_nudges=`; greeting behaviour in the instructions | The agent does not speak first |
| Fallback | Reply when nothing matched | The model answers by itself; say in the instructions what to do when it cannot help | |
| Conversational boosting | Generative answers from knowledge when no topic matches | An agent with a search tool (patterns: "Answer from our documents") | |
| Escalate | Tells the user a human is needed, starts handoff | A tool that opens a ticket or emails a team, or a pause for a person | Live transfer has no equivalent. See no-equivalent |
| End of Conversation (satisfaction survey) | Confirms resolution, asks for CSAT | No equivalent | See no-equivalent |
| Multiple Topics Matched ("did you mean") | Asks the user to pick a topic | Not needed; the model asks a clarifying question | |
| On Error | Error message to the user | `result.error` from the agent; `retries=` on tasks; `try/except` in code | Failed steps are red on the run page with the error text |
| Reset Conversation ["start over"] | Clears variables | New chat session / reload the chat page | |
| Sign in | Prompts the user to sign in | The app's own sign-in (`requires_auth=True`) | See Authentication |
| Thank you, Goodbye, Start over, Confirmed Success, Confirmed Failure (classic) | Small scripted replies | Instructions | |

## Nodes on the authoring canvas

| Copilot Studio term | What it does there | Union equivalent | Notes / differences |
|---|---|---|---|
| authoring canvas, Add node | Where nodes are placed | A Python function; one line or one task per node | |
| Trigger node | Defines when the topic runs | Tool docstring (agent) or how the workflow is started (form, schedule, endpoint) | |
| Message node [Send a message] | Sends text to the user | In an agent: the model's reply. In a workflow: the return value, or `print()` to the log | |
| Question node [Ask a question] | Asks and stores the answer in a variable | Agent: a tool parameter (the agent asks for it). Workflow: an input of the workflow. Mid-run question to a person: `flyte.new_condition` | |
| Condition node / All Other Conditions / Condition group | Branching | `if / elif / else` | |
| Set variable value | Assign a variable | `x = ...` | |
| Parse value | Turn JSON into a typed record | `json.loads(...)` or a dataclass | |
| Clear variable values | Reset variables | Not needed; variables live only inside one run | |
| Loop through a list | Iterate a table | `for` loop, or `flyte.map.aio(task, items)` to run items in parallel as tracked steps | |
| Tool node [Action node, Call an action] | Calls a flow, connector or prompt from a topic | Call the task: `await my_task(...)` | |
| Add an agent (agent redirect) | Calls a child or connected agent from a topic | `await specialist.run.aio(...)` inside a task | |
| Create generative answers | Answers from knowledge inside a topic | Search task followed by one model call, or an agent with a search tool | |
| HTTP Request [Send HTTP request] | Calls a REST endpoint | A task using `httpx` | `retries=` and `timeout=` on the task replace "Continue on error" and "Request timeout" |
| Adaptive Card node [Ask with Adaptive Card] | Shows a form card and collects values | No equivalent in the chat page | See no-equivalent |
| Authenticate node | Sign-in card | No equivalent as a node | The whole chat page is behind sign-in or not |
| Transfer conversation | Hands off to a live agent | No equivalent | See no-equivalent |
| Event activity / Invoke activity nodes, client tools | Send events to the hosting client app | No equivalent | |
| Log custom telemetry event | Custom events to Application Insights | `print()` / `flyte.logger.info(...)`; shown in the run's logs | |
| Go to step | Jump to a node | Ordinary control flow | |
| code editor (YAML view) | Topic as YAML | The Python file is the only representation | |

## Entities and slot filling

| Copilot Studio term | What it does there | Union equivalent | Notes / differences |
|---|---|---|---|
| entity | A type of information to extract from what the user says | A type hint on a tool parameter | The model does the extraction |
| Prebuilt entities (Age, Boolean, City, Date and time, Email, Money, Number, Person name, Phone number, ...) | Built-in types | `str`, `int`, `float`, `bool`, `datetime.date` plus a word in the docstring ("customer email address") | No built-in validators; validate in the function if it matters |
| Custom entity: Closed list (+ Synonyms, Smart matching) | Fixed set of values | `typing.Literal["DAMAGED", "WRONG_ITEM", "LATE"]` | Write the values in UPPERCASE (lowercase values fail in flyte 2.13.6). The model maps what the user says to the allowed values |
| Custom entity: Regular expression (regex) | Pattern such as an order number | `str` parameter + `re.fullmatch` check in the function that returns a clear message when it fails | |
| slot filling / Proactive slot filling | Fill several variables from one sentence and skip their questions | Default behaviour: the model fills every argument it can from the conversation | |
| Skip behavior, Reprompt, "No valid entity found", Additional entity validation | Controls on how a question is re-asked | Instructions plus validation in the function | No per-question retry counter |
| Multiple choice options | Buttons with choices | `Literal[...]` for the value; no buttons | Buttons: see no-equivalent (Adaptive Cards) |
| Interruptions (Allow switching to another topic) | User changes topic mid-question | Default behaviour of an agent | |

## Variables

| Copilot Studio term | What it does there | Union equivalent | Notes / differences |
|---|---|---|---|
| Topic variables (`Topic.x`) | Values inside one topic | Local Python variables | |
| Global variables (`Global.x`) [Bot variables] | Values shared across topics in one session | Function arguments / return values; across turns of a chat, the conversation history | The chat page forgets the conversation on reload. To keep it across conversations: `MemoryStore` (patterns, 12) |
| System variables (`System.Activity.Text`, `Conversation.Id`, `LastMessage.Text`, ...) | Built-in context | The `message` argument; `flyte.ctx()` for run details | No `User.*` variables. See Authentication |
| Environment variables (incl. Secret type with Azure Key Vault) | Per-environment settings and secrets | Settings: constants or task inputs. Secrets: `flyte.Secret(key=..., as_env_var=...)` | Secret created once with `flyte create secret NAME` |
| Power Fx formulas | Excel-like expressions in nodes | Python expressions | |
| Variable types (String, Boolean, Number, Table, Record, DateTime, Choice) | Types | `str`, `bool`, `int`/`float`, `list`, `dict`/dataclass, `datetime`, `Literal` | |
| Receive values from other topics / Return values to original topics | Passing variables on redirect | Function parameters / return values | |
| External sources can set values | A website sets a variable when chat starts | No equivalent in the chat page | Pass it as an input when starting a run from your own system |

## Rich responses

| Copilot Studio term | What it does there | Union equivalent | Notes / differences |
|---|---|---|---|
| Message variation | Random alternative wordings | Not needed; the model words replies | |
| Image / Video / Basic card / Adaptive card / Carousel | Rich content in a message | No equivalent in the chat page (text and Markdown replies) | See no-equivalent |
| Quick reply | Suggested reply buttons | `prompt_nudges` before the first message only | |
| File uploads (File processing capabilities) | User attaches a file in chat | No equivalent in the chat page (text box only) | A workflow can take a file as an input (`flyte.io.File`). See no-equivalent |
| Speech / SSML | Voice output | No equivalent | See no-equivalent (voice) |
| Tool Completion: "After running" (Don't respond / Write the response with generative AI / Send specific response / Send an adaptive card) | What the agent says after a tool ran | The tool's return value goes back to the model, which writes the reply; steer with instructions | |

## Tools

| Copilot Studio term | What it does there | Union equivalent | Notes / differences |
|---|---|---|---|
| tools [actions, plugin actions] | Things the agent can do | Python functions listed in `Agent(tools=[...])`; make each an `@env.task` so every call is a tracked step | |
| Tools page / Add a tool | Where tools are added | Ask Claude to add a tool; it writes the function | |
| Prebuilt connector (Standard / Premium) | Ready-made connection to a service (Outlook, SharePoint, Salesforce, ...) | No connector catalog. A task that calls the service's API or Python library | See no-equivalent |
| Custom connector | Your own connector from an OpenAPI definition | A task calling the API with `httpx` | |
| REST API tool [API plugin] | Calls endpoints from an OpenAPI spec | A task calling the API with `httpx` | One function per endpoint the agent needs |
| Agent flow (as a tool) | A deterministic flow the agent can call | A fixed workflow (task that calls tasks) listed in `tools=[...]` | |
| Prompt tool [AI Builder prompt] | A single model prompt with inputs and outputs | A task that makes one model call and returns a typed result | |
| Model Context Protocol (MCP) server | Adds all tools of an MCP server | `Agent(mcp_servers=[MCPServerSpec(name=, url=, headers=)])` | Streamable HTTP or stdio servers; MCP prompts are not used. Version-specific steps in patterns, 7 |
| Computer use | Operates websites and desktop apps through the UI | No equivalent | See no-equivalent |
| Azure Bot Service skills [Bot Framework skills] | Code-built bot used as a skill | No equivalent; rebuild as tools | |
| Client tools | The client app performs the action | No equivalent | |
| Tool Name and Description | What the orchestrator reads | Function name and docstring | |
| "Allow agent to decide dynamically when to use the tool" | Off = only callable from a topic | Leave the function out of `tools=[...]` and call it from code | |
| "Ask the end user before running" | Confirmation before a tool runs | `@tool(requires_approval=True)` above the task: the run pauses until a person approves | Approval happens on the Union run page or by command, not inside the chat. See patterns, 8 |
| Authentication: End user credentials [User authentication] | Tool runs as the signed-in user | No equivalent | See no-equivalent |
| Authentication: Maker-provided credentials [Agent author authentication] | Tool runs with one shared connection | A secret on the task environment | This is how every Union tool authenticates |
| Connection / connection card (Connect, Manage connections) | A stored sign-in to a service | A secret: `flyte create secret NAME` | |
| Inputs "Fill using": Dynamically fill with AI / Custom value | AI fills an input, or it is fixed | A function parameter (AI fills it) / a constant in the function | |
| Enabled toggle | Turn a tool off | Remove it from `tools=[...]` | |
| Tool limit (128, 25-30 recommended) | Cap per agent | No fixed cap; fewer, well-described tools still work better | |
| Code interpreter | The agent writes and runs Python for files and charts | Not covered by this skill (the SDK has a code mode; verify before use) | |

## Agent flows and Workflows

| Copilot Studio term | What it does there | Union equivalent | Notes / differences |
|---|---|---|---|
| Agent flows [Power Automate cloud flows] | Deterministic flows of actions | A fixed workflow: a parent task calling one task per action | |
| Workflows (Microsoft Copilot harness) | The newer flow canvas | Same | |
| Trigger: "When an agent calls the flow" + "Respond to the agent" | Makes a flow callable as a tool | The workflow's parameters and return value; add it to `tools=[...]` | No 100-second limit |
| Trigger: instant (manual) | Run on demand | Run the task from the Union UI, CLI or code | |
| Trigger: scheduled (Recurrence) | Run on a schedule | `flyte.Trigger(..., flyte.Cron(...))` on the task, then deploy | |
| Trigger: "When an app calls a flow" | Another app starts the flow | A webhook that starts a run (patterns: "started by an event") | |
| Action categories: AI capabilities ("Run a prompt"), Built-in tools, Connectors | Steps in a flow | Tasks | |
| Human in the loop: "Run a multistage approval" (Manual stage, AI stage, Condition) | Approval steps | `flyte.new_condition(..., data_type=bool)` per stage, `if` between them; an AI stage is a model-call task | Approvers answer in the Union UI or by command. No Teams/Outlook approval cards |
| Human in the loop: "Request for information" | Pauses and asks a person for values | `flyte.new_condition(..., data_type=str)` | One value per pause |
| Express mode | Faster flow runs | No counterpart needed | |
| Run details / run history | Per-run view | The run page | |

## Prompts

| Copilot Studio term | What it does there | Union equivalent | Notes / differences |
|---|---|---|---|
| Prompt / prompt builder [AI Builder prompt] | Author one reusable prompt | A task with the prompt as a Python string and one model call | |
| Add content (Text, Image or document inputs) | Prompt inputs | Function parameters | |
| Structured (JSON) output | Typed output from a prompt | Ask for JSON, parse into a dataclass, return it | |
| Model (per prompt), Temperature | Model settings per prompt | Arguments of the model call | |
| Knowledge in a prompt (Dataverse) | Ground the prompt in data | Fetch the data in a task first and put it in the prompt | |
| Prompt library / Prompt assistant | Templates and AI help | Claude writes the prompt | |

## Knowledge

| Copilot Studio term | What it does there | Union equivalent | Notes / differences |
|---|---|---|---|
| Knowledge / knowledge sources / Add knowledge | Content the agent may answer from | No built-in knowledge sources. A search tool you give the agent | See no-equivalent and patterns: "Answer from our documents" |
| Public websites, SharePoint, OneDrive, Dataverse, Upload file, Azure AI Search, Real-time connectors (Salesforce, ServiceNow, ...), Copilot connectors [Microsoft Graph connectors] | Kinds of knowledge source | A search tool per source that calls that system's search API, or loads files you exported | Nothing indexes or syncs these for you |
| generative answers / Create generative answers node | Answers composed from knowledge | Agent + search tool + "answer only from search results" in the instructions | |
| Citations | Links to the sources used | Return title/link from the search tool and tell the agent to cite them | Plain text, not clickable chips |
| "Allow ungrounded responses" [Allow the AI to use its own general knowledge] | Let the model answer from its own knowledge | An instruction: "If the search finds nothing, say you do not know" | An instruction, not an enforced switch |
| Web Search / "Use information from the Web" | Bing grounding | No built-in web search; a tool calling a search API you have a key for | |
| Moderation (content moderation level) | Filter harmful content | Whatever the chosen model provider applies | No slider |
| Tenant graph grounding with semantic search | Search over Microsoft 365 content | No equivalent | |
| Official source | Marks trusted sources | No equivalent | |

## Event triggers and autonomous agents

| Copilot Studio term | What it does there | Union equivalent | Notes / differences |
|---|---|---|---|
| Event triggers / autonomous agent | The agent acts on an event with no user | The agent task started by a schedule, by a webhook, or by a newly published file (`flyte.OnArtifact`) | |
| Recurrence | Schedule | `flyte.Trigger("name", flyte.Cron("0 7 * * 1-5", timezone="America/Chicago"), ...)` on the task, then deploy | Runs until deactivated or deleted |
| Connector triggers: "When a new email arrives", "When an item is created" (SharePoint), "When a file is created" (OneDrive), "When a row is added, modified or deleted" (Dataverse) | Start the agent when something happens in a service | No trigger library. The source system calls a webhook, a scheduled task checks for new items, or (for a file published on Union) `flyte.OnArtifact` starts the run | See no-equivalent |
| trigger payload | The event data sent to the agent as a message | The inputs of the agent task, turned into the message | |
| Instructions in the payload vs agent instructions | Per-event directions | Build the message string in the task | |
| Agent author authentication for triggers | Triggered runs use the maker's connection | Secrets on the task environment | |
| Test trigger | Replay an event | Run the task by hand with a sample payload | |
| Activity page (statuses: Failed, Blocked, In progress, Waiting for user, Completed) | History of autonomous runs | Runs list in the Union UI (failed, running, waiting, succeeded) | |

## Multi-agent

| Copilot Studio term | What it does there | Union equivalent | Notes / differences |
|---|---|---|---|
| child agent | A sub-agent inside the parent with its own instructions and tools | A second `Agent` wrapped in a task and listed in the main agent's `tools=[...]` | Task in, summary out, same as the Copilot Studio default |
| connected agent | Another published agent | A separately deployed agent task, fetched by name with `flyte.remote.Task.get(...)` and wrapped in a small function that is listed as a tool | The wrapper's docstring is the description. See patterns, 12 |
| "Pass conversation history to this agent" | Share history with the connected agent | Pass `memory=` when calling the specialist | Off unless you do |
| A2A agent, Microsoft Foundry agent, Microsoft Fabric data agent, Microsoft 365 Agents SDK agent | External agents as sub-agents | No equivalent; if the external agent has an HTTP API, wrap the call in a tool | |

## Models and Generative AI settings

| Copilot Studio term | What it does there | Union equivalent | Notes / differences |
|---|---|---|---|
| Model (primary model) | Model used for orchestration | `Agent(model="claude-haiku-4-5")` | Any model the key in your secret can call |
| External models (Anthropic, ...), bring your own model | Other providers | Change `model=` and the secret | |
| Generative AI settings page | Orchestration, knowledge, moderation, file upload switches | No settings page; these are lines of code or instructions | |

## Publishing and channels

| Copilot Studio term | What it does there | Union equivalent | Notes / differences |
|---|---|---|---|
| Publish | Push the latest version to all channels | Deploy: `flyte deploy file.py <env>` or `flyte.deploy(env)` in the file | Nothing is live until deployed; running a task by hand needs no deploy |
| Draft vs published version | Edit without affecting users | The file on your machine vs what is deployed | |
| Channels | Where users reach the agent | One: a web chat page (and its HTTP endpoint) | |
| Demo Website / Custom Website | Web chat | `AgentChatAppEnvironment`: a hosted chat page with its own link | No embed snippet for other sites; text answers only |
| Teams and Microsoft Copilot channel [Microsoft 365 Copilot] | Chat in Teams / Microsoft 365 Copilot | No equivalent | See no-equivalent |
| SharePoint, WhatsApp, Facebook, Power Pages, Mobile App, Azure Bot Service channels (Slack, Telegram, Twilio, Line, Email, ...) | Other channels | No equivalent | See no-equivalent |
| Direct Line / Microsoft 365 Agents SDK client | Programmatic access | The chat page's `/api/chat` endpoint, or an endpoint that starts the agent task (patterns, 10) | Callers need a Union credential |
| Share (User, Editor, Analytics Viewer) | Who can chat with / edit the agent | Access to the Union project | No per-agent sharing dialog |
| Availability in Teams, Microsoft 365 Agent Store, org catalog | Distribution inside Microsoft 365 | No equivalent | |
| Versioning | Version per publish | Each deploy is a version; keep the file in Git for history | |

## Authentication

| Copilot Studio term | What it does there | Union equivalent | Notes / differences |
|---|---|---|---|
| No authentication | Anyone with the link can chat | No true equivalent | `requires_auth=False` opens the page without login, but sending a message still needs a Union sign-in when each message is a tracked run |
| Authenticate with Microsoft / Authenticate manually (Microsoft Entra ID, Generic OAuth 2) | Users sign in | `requires_auth=True`: users sign in with their Union login (your organization's single sign-on) | Only people with access to the Union project |
| Require users to sign in / Sign in topic / Authenticate node | Force or request sign-in in the conversation | No in-conversation sign-in | |
| `User.DisplayName`, `User.Email`, `User.AccessToken`, `User.IsLoggedIn` | Who the user is, and their token | No equivalent | Runs are recorded under the signed-in person, but the agent is not told who is typing. See no-equivalent |
| SSO | Silent sign-in in Teams etc. | Not applicable | |
| Web channel security (secrets/tokens) | Protect the web chat endpoint | `requires_auth=True` | |
| End-user vs maker credentials on tools | Whose identity tools use | Always a shared secret | See no-equivalent |

## Handoff

| Copilot Studio term | What it does there | Union equivalent | Notes / differences |
|---|---|---|---|
| Hand off to a live agent / Transfer conversation node | Moves the chat to a human in an engagement hub | No equivalent | See no-equivalent |
| Engagement hubs (Dynamics 365 Customer Service [Omnichannel], Genesys, ServiceNow, LivePerson, generic) | Contact-centre systems | No equivalent | A tool can create a case there through that system's API |
| Context variables (`va_LastTopic`, `va_Phrases`, `va_AgentMessage`, ...) | Context handed to the human | Whatever the ticket-creating tool sends | |
| Escalate topic | Start of escalation | A tool, or a pause for a person (`flyte.new_condition`) | |

## Analytics and monitoring

| Copilot Studio term | What it does there | Union equivalent | Notes / differences |
|---|---|---|---|
| Monitor page [Analytics page] | Dashboards over conversations | The runs list: every run with status, duration, inputs, outputs | No dashboards. See no-equivalent |
| Conversation outcomes (Resolved, Escalated, Abandoned, Unengaged), Customer satisfaction (CSAT), Sentiment, Reactions (thumbs up/down), Themes, Savings | Conversation-quality metrics | No equivalent | See no-equivalent |
| Tool use, Knowledge source use | How often tools/sources are used | Visible per run (each tool call is a step); no aggregate chart | |
| Run outcomes, Trigger use | Autonomous run metrics | Runs list filtered by task or schedule | |
| Conversation transcripts (Dataverse ConversationTranscript table, Download Sessions) | Stored transcripts | Inputs and outputs of each run are kept; a `MemoryStore` keeps the full transcript if you use one | No transcript export screen |
| Activity page / activity map / Rationale | What the agent did step by step | The run page: one box per tool call with inputs and outputs, plus an "Agent" report tab with the turn-by-turn timeline | |
| Application Insights | Telemetry export | Run logs (`flyte get logs RUN`) | |
| Microsoft Purview audit | Audit log | No equivalent in this skill | |

## Testing

| Copilot Studio term | What it does there | Union equivalent | Notes / differences |
|---|---|---|---|
| Test your agent panel [Test bot] | Chat with the draft | Run the agent task with a message (`flyte run file.py task --message "..."`), or open the chat page | |
| Show activity map when testing / Track between topics | Watch the path | The run page | |
| Variables panel (Test tab) | Live variable values | Inputs/outputs of each step on the run page; `print()` in logs | |
| Save snapshot / Flag an issue | Diagnostics for Microsoft | Share the run link | |
| Agent evaluation (test sets, test cases, graders: General quality, Compare meaning, Keyword match, Exact match, ...) | Automated test runs | No built-in evaluation. A workflow that runs the agent over a list of questions and checks the answers in code | |
| Copilot Agent Kit [Copilot Studio Kit] | Batch testing toolkit | No equivalent | |

## Solutions and environments (ALM)

| Copilot Studio term | What it does there | Union equivalent | Notes / differences |
|---|---|---|---|
| Environment (developer, sandbox, production) | Container for agents | Project + domain (`development`, `staging`, `production`) | Chosen in `.flyte/config.yaml` or `--project/--domain` |
| Solutions (managed / unmanaged), Export / Import solution | Package and move agents | The Python files in a Git repository; deploy the same file to another domain | |
| Pipelines | Promotion between environments | Deploy from CI, or `flyte deploy --domain production file.py <env>` | |
| Environment variables, connection references | Per-environment settings and connections | Secrets with the same name in each project/domain | |
| Component collections | Reuse topics/tools across agents | Import the Python functions from a shared file | |
| Copilot Studio extension for Visual Studio Code, Git integration | Edit agent definition as files | Already files | |

## Governance and admin

| Copilot Studio term | What it does there | Union equivalent | Notes / differences |
|---|---|---|---|
| Data policies [DLP policies] | Admin rules on which connectors/channels agents may use | No equivalent | See no-equivalent |
| Power Platform admin center, Managed Environments, sharing limits | Tenant administration | Union admin: users, roles, projects | Ask your Union administrator |
| Security roles (Environment Maker, Bot Transcript Viewer, ...) | Who may build/see what | Union roles on projects | |
| Agent runtime protection status, security scan | Security posture view | No equivalent | |
| Customer-managed keys, data locations | Data residency and encryption | Your Union deployment's cloud account and region | |
| Microsoft Entra Agent ID, Microsoft Agent 365, Purview (DSPM, sensitivity labels) | Microsoft identity and compliance | No equivalent | |

## Licensing and capacity

| Copilot Studio term | What it does there | Union equivalent | Notes / differences |
|---|---|---|---|
| Copilot Credits [messages] | Per-message / per-action billing | No per-message unit. Cost is compute time on Union plus model usage billed by the model provider | |
| Quotas (requests per minute), overage enforcement | Throttling | Model-provider rate limits; `retries=` on tasks | |

## Voice

| Copilot Studio term | What it does there | Union equivalent | Notes / differences |
|---|---|---|---|
| Voice-enabled agents, Interactive voice response (IVR), DTMF, Telephony channel | Phone conversations | No equivalent | See no-equivalent |
