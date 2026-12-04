# Shared words: one word, three tools

These words are used in more than one tool and mean something different in each. Work out which
tool the person is speaking before translating any of them. If the sentence holds no word that
only one tool uses, ask: "Which tool is that built in today?"

Each cell says what the person means and, after the arrow, what it is on Union. The detail is in
that tool's `reference/concept-map.md`; where a cell says "no counterpart", read that tool's
`reference/no-equivalent.md` before answering.

| Word | Automation Anywhere | Power Automate | Copilot Studio |
|---|---|---|---|
| **bot** | A Task Bot: a fixed list of actions run by a Bot Runner → a workflow, one step per action group | Rare. A licence unit for a machine that runs desktop flows → not needed | A chatbot, the older name for an agent → an agent with tools |
| **agent** | An AI Agent from AI Agent Studio (a model that picks tools). Not the Bot Agent, which is software on a device → an agent; the Bot Agent is not needed | Usually a Copilot Studio agent that calls the flow → the flow becomes a fixed workflow used as a tool | The thing they build: instructions, topics, tools, knowledge → an agent, or a fixed workflow if it never decides anything |
| **queue** | A Workload Management queue holding work items → a list of items worked through many at once, inside one run. No standing queue | A work queue (Dataverse) handing items between flows → the same: a list worked through in one run. No stored queue with statuses | Not a Copilot Studio word; ask what they mean |
| **trigger** | What starts a bot: a schedule, or an event trigger (email, file and folder, hot key) → a schedule or a webhook. Nothing watches a mailbox, folder or key | What starts a flow: Recurrence, manual, HTTP request, or a connector trigger ("When a new email arrives") → a schedule, a run by hand, a webhook. Connector triggers become a scheduled check | Two things: trigger phrases that start a topic → the tool's description; an event trigger that starts an autonomous agent → a schedule or a webhook |
| **action** | One building block from a package (Open workbook, Get method) → a line or a few lines of code inside a step | One step of a flow after the trigger → one step | A tool the agent can call (older name) → a tool |
| **flow** | Not an Automation Anywhere word, except Flow view in the Bot editor; ask what they mean | A cloud flow or a desktop flow. Ask which: a cloud flow → a workflow; a desktop flow has no counterpart | An agent flow: fixed steps the agent can call → a fixed workflow, usable as a tool |
| **task** | A Task Bot, an API Task, or a human task in a process (Form task, Approval task) → a workflow; a workflow; a pause that waits for one answer | Rare (task mining) → no counterpart | Not a Copilot Studio word |
| **process** | A Process Composer process: bots, forms and approvals in order → a workflow with pauses for a person | A Process licence, or process mining → not applicable; no counterpart | Not a Copilot Studio word |
| **package** | A versioned set of actions (Excel advanced, REST Web Services) → a code library, chosen for them | A solution exported as a file → the folder of files, kept in Git | The same: an exported solution |
| **connector** | Rare (Connector Builder) → the API call is written in code | Prebuilt triggers and actions for one service → no catalogue; a step that calls the service directly | The same, used as a tool → a tool that calls the service directly |
| **connection, credential** | A credential in a locker in the Credential Vault → a key stored under a name. No lockers | A connection or connection reference → a key stored under a name | A connection; "end user credentials" have no counterpart → one shared key stored under a name |
| **environment** | Rare; dev, test and prod are separate Control Rooms → try-out, staging, live | A Power Platform environment (Default, Sandbox, Production) → try-out, staging, live | The same as Power Automate |
| **environment variable** | Not used; they say Global values → a setting in the file or an input | A per-environment setting in a solution → a setting per try-out / live, or a stored key for the Secret type | The same as Power Automate |
| **variable** | A named value in a bot; "Use as input / output" → an input or the result of a step | Initialize variable, dynamic content → ordinary values passed between steps | Topic or global variable → values inside a tool; the conversation itself; memory across conversations |
| **approval** | An Approval task in Automation Co-Pilot → the run pauses for a yes or no. No task inbox | "Start and wait for an approval", answered in Teams or Outlook → the run pauses; answered on the run page. No Teams or Outlook card | "Ask the end user before running" a tool → the run pauses until a person answers on Union |
| **attended / unattended** | Bot Runner types → everything is unattended; attended has no counterpart | Desktop flow run modes → the same | Not used |
| **Copilot / Co-Pilot** | Automation Co-Pilot (formerly AARI): where business users start requests and do human tasks → no single counterpart | Copilot in the designer: builds a flow from a description → what this conversation does | Copilot Studio itself, or Microsoft 365 Copilot as a channel → the channel has no counterpart |
| **prompt, AI skill** | An AI Skill, or a Prompt AI action: one model call in a bot → one step that calls a model | AI Builder "Run a prompt" → one step that calls a model. Prebuilt AI Builder models have no counterpart | A prompt tool → one step that calls a model, usable as a tool |
| **run, run history, activity** | Activity (In progress, Historical) in the Control Room → the list of runs | Run history (28 days) → the list of runs | Activity page, activity map → the list of runs; the run page |
| **publish, deploy** | Deploy a bot to a Bot Runner; check in to the public workspace → run it; make it available to others | Turn on a flow; import a solution → switch it on | Publish to channels → put the chat page live. One channel: a web page |
| **dashboard, analytics** | Bot Insight → a report on each run. No dashboard across runs | Analytics per flow → no counterpart; runs can be listed and counted | Analytics, transcripts → each conversation is a run; no charts across runs |
| **desktop, recorder, screen** | Universal Recorder, AISense, desktop applications → no counterpart; reach the system through its API, a database, a file or a web page | Desktop flows, machines → no counterpart; the same replacement | Computer use → no counterpart |
| **solution** | Not used; they say Bot Lifecycle Management, export and import → the same file, deployed to try-out, staging or live | A solution that moves flows between environments → the folder of files, kept in Git | The same as Power Automate |

## People who mix tools

The three tools are often used side by side, and the person may not separate them.

- **Power Automate and Copilot Studio together.** "The agent calls a flow", "an agent flow", "the
  flow asks Copilot". The agent side is Copilot Studio; the flow side is Power Automate. On Union
  it is one agent whose tool is a fixed workflow. Decide agent or workflow from what the thing
  does, not from which product it was built in.
- **Automation Anywhere and Power Automate together.** Typical split: bots for the desktop and
  back-office systems, flows for Microsoft 365 and approvals. On Union both become workflows, and
  a bot that hands over to a flow becomes one workflow calling another. Translate "queue",
  "trigger" and "action" by the tool the sentence is about.
- **One word, two tools in one sentence.** "The bot puts it in the queue and the flow's trigger
  picks it up." Say back what you understood, with each word tied to its tool, before translating:
  "the Task Bot adds a work item; the cloud flow starts when it appears".
- **No tool at all.** A person who never built in any of them and describes the work itself
  ("every morning someone downloads the export") gets everyday words: step, key, schedule,
  approval, alert, run. The companion builds for them from its own `reference/patterns.md`.

## Saying the Union side

When translating, prefer the everyday word and add the Union term only if they will see it on
screen: automation (deployed tasks), run, step (task), key (secret), schedule (trigger), approval
(condition), alert (notification), try-out / live (the `development` / `production` domain).
