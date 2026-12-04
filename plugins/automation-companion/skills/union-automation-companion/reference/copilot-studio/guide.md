# Copilot Studio to Union

> Part of the `union-automation-companion` skill: the guide for people who speak Copilot Studio.
> `SKILL.md` decides whether to talk or to build. While the person is only describing or
> asking, use this guide to understand and answer; the rules below about building and
> running apply once they have asked for it to be built.

Microsoft Copilot Studio is a low-code studio for building agents: you write instructions, add
topics, tools and knowledge, wire up triggers, and publish to channels such as Teams. On Union
the same work is a short Python file that Claude writes and runs: an agent is a model loop
whose tool calls show up as tracked steps on a run page, a published agent is a deployed app
with a chat page, and anything that always follows the same steps is a plain workflow. Nothing
stays in Copilot Studio; every agent, topic and flow is rebuilt on Union.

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

Copilot Studio additions:

- Decide "workflow or agent" first (section below) and tell the user which you are building, in
  their words: "this is a fixed set of steps, like a classic topic or an agent flow" or "this
  needs the agent to choose, like generative orchestration".
- For an agent, "one task per step" means one task per tool (and per topic).
- Check `reference/copilot-studio/no-equivalent.md` before promising anything about channels (Teams, Microsoft
  365 Copilot, voice), live-agent handoff, knowledge sources, connectors, cards or user sign-in.
  Say the limitation up front. Never propose keeping Copilot Studio in front of Union.
- An agent needs a model key: check `flyte get secret` for `ANTHROPIC_API_KEY` and ask the user
  to create it if missing. The laptop usually has no key: locally run each tool on its own (and
  the loop with the stand-in model, `reference/copilot-studio/patterns.md` pattern 1), the real agent on Union.
- Deploy a chat page, a webhook or a schedule only when the user asked for people to chat
  with it, for an event or for a schedule; otherwise finish with a successful run and offer it.
  Anything deployed stays on until stopped: say so and give the command to stop it.
- Check the tool-call steps of the run before reporting success: a model can say "done" after a tool failed.

## Mental shifts

**1. Described in a studio becomes written in a file.** There is no authoring canvas. An agent
is an object in a Python file, "Publish" is a deploy command, the test pane is a run. What the
user looks at afterwards is the run page: one box per tool call, with inputs and outputs.

**2. Descriptions decide everything; trigger phrases do not exist.** It works like generative
orchestration only. The agent picks a tool from its function name and docstring, exactly as
Copilot Studio picks from name and description. Old trigger phrases go into the docstring.

```python
@env.task
async def check_store_hours(branch: str) -> str:
    """Opening hours of a branch. Use for: 'when are you open', 'opening hours', 'are you open Saturday'."""
```

**3. A topic is either a tool or a workflow.** A topic the agent may choose becomes a tool: its
Question nodes become the tool's inputs (the agent asks for missing ones), its Condition nodes
become `if`, its last Message node becomes the return value. A topic that always runs the same
way and needs no judgment becomes a fixed workflow with no model at all.

**4. Tools are code with one shared credential.** There is no connector catalog and no "end
user credentials". A tool is a Python function that calls the service's API with a secret.
Each tool is an `@env.task`, so every call is a tracked, visible step that can be retried.

**5. One channel: a web chat page.** A published agent is a hosted chat page with a link (or an
webhook, or a schedule). Answers are text, and every message
is a full tracked run. There is no Teams, Microsoft 365 Copilot, WhatsApp or voice channel, and
no live-agent handoff. See `reference/copilot-studio/no-equivalent.md`.

## Core vocabulary

| Copilot Studio term | Union equivalent | One-line note |
|---|---|---|
| agent (copilot, bot) | `flyte.ai.agents.Agent` run inside a task | One run per message or event |
| Instructions | `Agent(instructions=...)` | Same text, moved into the file |
| generative orchestration | The agent's model loop | Picks tools by name and docstring |
| classic orchestration | A fixed workflow | A task that calls tasks, plain `if` |
| topic | A tool (under an agent) or a workflow | See "Workflow or agent?" |
| trigger phrases | The tool's docstring | No phrase matcher exists |
| Question node | Tool input / workflow input | The agent asks for missing inputs |
| Condition node | `if / elif / else` | |
| Message node | The agent's reply / return value | |
| entity, slot filling | Type hints: `str`, `int`, `Literal[...]` | Closed list = `Literal` with UPPERCASE values |
| topic / global variable | Python variables / conversation history | Across conversations: `MemoryStore` |
| tool (action) | An `@env.task` function in `tools=[...]` | Tracked step per call |
| connector, REST API tool, HTTP Request node | A task that calls the API with `httpx` | No connector catalog |
| connection / maker credentials | `flyte.Secret(key=..., as_env_var=...)` | `flyte create secret NAME` |
| agent flow, Workflows | A fixed workflow, usable as a tool | |
| prompt (AI Builder prompt) | A task that makes one model call | Typed inputs and outputs |
| MCP server | `MCPServerSpec(name=, url=)` in `mcp_servers=[...]` | |
| knowledge source, generative answers | A search tool + "answer only from results" | Nothing is indexed for you |
| event trigger: Recurrence | `flyte.Trigger(..., flyte.Cron(...))` | Needs a deploy |
| event trigger from a service | A webhook that starts a run; `flyte.OnArtifact` for a newly published file | No connector triggers |
| child agent / connected agent | An agent wrapped in a task, used as a tool | Picked by docstring |
| "Ask the end user before running", approvals | `@tool(requires_approval=True)`, `flyte.new_condition` | Run pauses until a person answers in Union |
| Publish + Demo website | Deploy an `AgentChatAppEnvironment` | Chat page with a link, sign-in required |
| Teams channel, live-agent handoff, voice | No equivalent | Say so; offer the alternative |
| activity map, test pane | The run page | |
| environment, solution | Project + domain; files in Git | |

The full map is in `reference/copilot-studio/concept-map.md`.

## Workflow or agent?

Copilot Studio is an agent builder, so users call everything an "agent". Decide from what the
thing does, not from what they call it. Build a **fixed workflow** (no model deciding the path) when:

- they describe a classic-orchestration topic: ask these questions, check this condition, do
  this action, send this message;
- it is an agent flow, a Workflow, or a flow "the agent calls";
- it runs on a Recurrence and does the same steps every time;
- the instructions read like a numbered procedure, or the result must be the same every time
  for the same input (approvals, postings, payments).

A workflow may still contain a model step (a prompt that classifies or summarises). One model
call at a fixed place does not make it an agent.

Build an **agent** when:

- the user types free text and the system must work out what they want (several topics, "the
  agent chooses", generative orchestration), or answers questions from documents (knowledge);
- the steps and their order depend on what it finds (look something up, then decide what next);
- an autonomous agent gets an event and its instructions call for judgment ("triage", "decide
  whether", "draft a reply").

Mixed cases map cleanly: the agent chooses, and each thing it can choose is a fixed workflow
used as a tool ("agent with an agent flow as a tool"). Put anything that must happen the same
way every time inside a tool, not in the instructions.

Quick test: "Could this be drawn completely as nodes on a canvas?" Then workflow. "Does it only
work because a model reads the request and picks?" Then agent. When a user asks for an "agent"
but describes fixed steps, build the workflow and say why in one sentence. When in doubt, ask:
"Is it always the same steps, or does it decide as it goes?"

How it is started is a separate choice: someone chats with it (chat page), a schedule, another
system sends an event (webhook), or someone runs it by hand with a form (Union UI or CLI). A
fixed workflow started by hand needs no chat page.

## Building it

The most common request, an agent with instructions and a few tools, as a complete file:

```python
import flyte
from flyte.ai.agents import Agent

env = flyte.TaskEnvironment(
    name="order_helper",
    image=flyte.Image.from_debian_base().with_pip_packages("litellm"),
    resources=flyte.Resources(cpu=1, memory="1Gi"),
    secrets=[flyte.Secret(key="ANTHROPIC_API_KEY", as_env_var="ANTHROPIC_API_KEY")],
)

# SAMPLE DATA: replace with a call to the real order system.
ORDERS = {
    "SO-1001": {"status": "shipped", "carrier": "UPS", "eta": "2026-12-08"},
    "SO-1002": {"status": "on hold", "carrier": "", "eta": ""},
}


# Tool: the agent decides when to call it from the name and the description below.
@env.task
async def look_up_order(order_id: str) -> dict[str, str]:
    """Look up the status, carrier and expected delivery date of a sales order by its order number."""
    return ORDERS.get(order_id, {"status": "not found", "carrier": "", "eta": ""})


@env.task
async def open_support_ticket(order_id: str, problem: str) -> str:
    """Open a support ticket for an order when the customer reports a problem. Returns the ticket number."""
    print(f"SAMPLE: would open a ticket for {order_id}: {problem}")
    return "TCK-0042"


agent = Agent(
    name="order-helper",
    instructions=(
        "You help branch staff with sales orders. Look up the order before answering. "
        "Open a support ticket only when the user reports a problem. Answer in two sentences at most."
    ),
    model="claude-haiku-4-5",
    tools=[look_up_order, open_support_ticket],
    max_turns=8,
)


# One run of the agent = one tracked run; every tool call shows up as a step under it.
@env.task(report=True)
async def ask_order_helper(message: str) -> str:
    result = await agent.run.aio(message)
    if result.error:
        raise RuntimeError(result.error)
    return result.summary


if __name__ == "__main__":
    flyte.init_from_config()
    run = flyte.run(ask_order_helper, message="Where is order SO-1001?")
    print(run.url)
    run.wait()
    print(run.outputs())
```

Run it:

```bash
flyte run --local order_helper.py look_up_order --order_id SO-1001   # locally: each tool on its own
python order_helper.py              # on Union with the real model; prints the run link and the answer
flyte get logs <run-name>           # if something fails, read the logs yourself
```

Rules that keep this working:

- Packages used inside tasks go in `with_pip_packages(...)` and must also be installed locally
  (`uv add litellm`). The agent needs `litellm`.
- Tool inputs and outputs need type hints. Return `str`, numbers, `dict[str, str]`, lists or
  dataclasses; avoid `None` values and `Any`. `Literal` choices in UPPERCASE.
- Raise on `result.error` so a failed agent run shows as failed, not as an answer.
- Keep the agent and its tools in an ordinary (not reusable) environment.
- For a fixed workflow, drop the `Agent`: a parent `@env.task` that awaits one task per step
  (`reference/copilot-studio/patterns.md`, pattern 3).

## When to open the reference files

- `reference/copilot-studio/concept-map.md`: when the user uses a Copilot Studio term not in the table above,
  or you need the exact difference for one (every node, system topic, tool type, setting).
- `reference/copilot-studio/patterns.md`: before building anything beyond the skeleton above. Twelve patterns:
  agent + stand-in model, topics, fixed topic workflow, API tool, prompt, knowledge, MCP,
  approvals and asking a person, schedule, event from another system, chat page, child agents
  and memory. Copy the matching one; every block there has been run on flyte 2.13.6.
- `reference/copilot-studio/no-equivalent.md`: as soon as the request mentions a channel, handoff, voice,
  knowledge sources, connectors, cards, sign-in, analytics or governance.

## Grounding

- Writing the Union code: this guide translates; the Flyte skills hold the implementation detail. When they are installed, load the one for the job before writing code that goes beyond the patterns here: `flyte-sdk-author` (tasks and workflows), `flyte-sdk-ship` (images and packages), `flyte-sdk-run` (running, logs, results), `flyte-sdk-data` (fan-out and data steps), `flyte-sdk-app` (web services and chat pages), `flyte-sdk-agent` (a supplement for agents). They may be listed with a `flyte:` prefix. Agents are built with `flyte.ai.agents.Agent`; where `flyte-sdk-agent` differs, follow `flyte.ai.agents.Agent`.
- Copilot Studio docs: https://learn.microsoft.com/en-us/microsoft-copilot-studio/
- Union docs: https://www.union.ai/docs/v2/union/user-guide/ (index: https://www.union.ai/docs/v2/union/llms.txt)
- Check before you write. Before using anything from the Flyte SDK (a function, a class or an argument of the `flyte` Python package, such as `flyte.Trigger` or `@env.task(retries=...)`, or a `flyte` command-line command), check that it exists and how it is called: search the `flyte-docs` MCP server, or inspect the installed package (`python -c "import flyte, inspect; print(inspect.signature(flyte.Trigger))"`, `flyte <command> --help`). The code in this guide was run on flyte 2.13.6; if the installed package and this guide disagree, trust the installed package. Do not rely on memory of Flyte 1 (`flytekit`). In the installed package, agents are in `flyte/ai/agents/`, the chat page in `flyte/ai/chat/`, apps in `flyte/app/`.
