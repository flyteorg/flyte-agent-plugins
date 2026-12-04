# Copilot Studio automations, rebuilt on Union

Twelve things Copilot Studio makers build most, each as a complete file that has been run. Copy the
closest one and change the names, instructions and sample data. Shared conventions:

- Every file starts on Union with `python <file>.py` (the block at the bottom) and prints the run
  link. A single step runs on the laptop with `flyte run --local <file>.py <task> --<input> <value>`.
- `ANTHROPIC_API_KEY` is the name of the secret holding the model key; `claude-haiku-4-5` is the
  model. Change both together if the user's model is different.
- "SAMPLE" marks made-up data. List every SAMPLE left in the file when you hand over.
- Addresses ending in `example.com` and secret names such as `ERP_API_TOKEN` are placeholders.
  Ask the user for the real system's address and for the name of its secret (or ask them to create one with `flyte create secret <NAME>`); until then keep SAMPLE DATA in the step and say so.
  The project and domain come from the user's Flyte configuration (`.flyte/config.yaml`); never hard-code them.
- Each tool call that is an `@env.task` starts its own container. Do not put the agent and its
  tools into one reusable environment: the agent waits for a tool that can never start. For
  faster tool calls, see the note under pattern 11.

## 1. An agent with instructions and tools

**In Copilot Studio:** you create an agent, write its Instructions, add tools on the Tools page and
let generative orchestration choose which tool to call from each tool's name and description.

**On Union:** an `Agent` with `instructions` and `tools`. Each tool is a function whose docstring is
the description. One task runs the agent, so each question is one tracked run with the tool calls
as steps under it. The block in the middle is the stand-in model for laptop tests without a model
key; it only switches on when `USE_STAND_IN_MODEL=1` is set and it labels its own answer.

```python
import os

import flyte
from flyte.ai.agents import Agent, LLMMessage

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


def stand_in_model(*tool_calls):
    """STAND-IN for the model, for local tests without a model key.
    Replays the given tool calls in order, then answers with the raw tool results."""

    async def call_llm(model, system, messages, tools):
        done = sum(1 for m in messages if m["role"] == "tool")
        if done < len(tool_calls):
            name, args = tool_calls[done]
            return LLMMessage(content="", tool_calls=[{"id": f"call_{done}", "name": name, "arguments": args}])
        results = " | ".join(m["content"] for m in messages if m["role"] == "tool")
        return LLMMessage(content=f"STAND-IN ANSWER (no model was called): {results}")

    return call_llm


if os.environ.get("USE_STAND_IN_MODEL"):
    agent.call_llm = stand_in_model(("look_up_order", {"order_id": "SO-1001"}))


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

```bash
flyte run --local order_helper.py look_up_order --order_id SO-1001          # one tool, on the laptop
USE_STAND_IN_MODEL=1 flyte run --local order_helper.py ask_order_helper --message "Where is order SO-1001?"   # whole loop, stand-in model
python order_helper.py                                                      # on Union with the real model
```

The stand-in replays the tool calls you list, in order, then returns the raw tool results. It
proves the wiring, not the agent's judgment. Leave the block out of files you hand over unless the
user wants to keep testing without a key.

## 2. An agent with topics and trigger phrases

**In Copilot Studio:** each topic has trigger phrases (classic) or a description ("The agent
chooses"), Question nodes that collect what the topic needs, then fixed steps and a Message node.

**On Union:** there is no trigger-phrase matcher. Each topic becomes one tool. The first paragraph
of its docstring carries the description and the old trigger phrases; its Question nodes become
typed inputs, and the agent asks the user for any input it does not have. A closed-list entity
becomes `Literal[...]` with UPPERCASE values (lowercase values fail when the tool is called in
flyte 2.13.6). The topic's fixed steps live inside the tool.

```python
from typing import Literal

import flyte
from flyte.ai.agents import Agent

env = flyte.TaskEnvironment(
    name="store_helper",
    image=flyte.Image.from_debian_base().with_pip_packages("litellm"),
    resources=flyte.Resources(cpu=1, memory="1Gi"),
    secrets=[flyte.Secret(key="ANTHROPIC_API_KEY", as_env_var="ANTHROPIC_API_KEY")],
)

# SAMPLE DATA: replace with your store directory.
HOURS = {"dallas": "Mon-Fri 6am-5pm, Sat 7am-12pm", "boston": "Mon-Fri 7am-4pm, closed weekends"}


# Topic "Check store hours". The first paragraph of the docstring replaces the topic
# description AND the trigger phrases: the agent reads it to decide when to use this tool.
@env.task
async def check_store_hours(branch: str) -> str:
    """Tell the customer when a branch is open. Use for questions like "when are you open", "opening hours", "are you open on Saturday"."""
    return HOURS.get(branch.lower(), f"No branch called {branch}. Known branches: {', '.join(HOURS)}.")


# Topic "Report a damaged delivery". Each Question node becomes a typed input; the agent
# asks the user for any input it does not have. A closed list of choices (a closed-list
# entity) becomes Literal[...], which the agent sees as the only allowed values.
# Write the choices in UPPERCASE: lowercase Literal choices fail when the tool is called.
@env.task
async def report_damaged_delivery(
    order_number: str,
    damage_type: Literal["BROKEN", "WET", "MISSING_ITEMS", "WRONG_PRODUCT"],
    description: str,
) -> str:
    """Log a claim for a delivery that arrived damaged. Use for messages like "my delivery is damaged", "broken shingles", "the pallet arrived wet"."""
    # The fixed steps of the topic live here (create the claim, notify the branch, ...).
    print(f"SAMPLE: would open a claim for {order_number}: {damage_type} - {description}")
    return f"Claim CLM-7731 opened for order {order_number} ({damage_type}). A branch rep will call within 24 hours."


agent = Agent(
    name="store-helper",
    instructions=(
        "You help customers of a building-supply distributor. Pick the tool that matches the request. "
        "If a tool needs information the user has not given (for example an order number), "
        "ask for it instead of guessing. If a tool returns an error, say it did not go through. "
        "Answer in two sentences at most."
    ),
    model="claude-haiku-4-5",
    tools=[check_store_hours, report_damaged_delivery],
    max_turns=6,
)


@env.task(report=True)
async def ask_store_helper(message: str) -> str:
    result = await agent.run.aio(message)
    if result.error:
        raise RuntimeError(result.error)
    return result.summary


if __name__ == "__main__":
    flyte.init_from_config()
    run = flyte.run(ask_store_helper, message="My delivery for order SO-1001 arrived with broken shingles.")
    print(run.url)
    run.wait()
    print(run.outputs())
```

Run with a message that leaves out the order number and the agent answers with a question instead
of calling the tool. In a single run that question is the output; in the chat page (pattern 11)
the user answers in the next message.

## 3. A topic that always follows the same steps (classic orchestration)

**In Copilot Studio:** a topic built from Question nodes, a Condition node with branches, Set
variable, a redirect to another topic and a final Message node. Nothing generative.

**On Union:** a fixed workflow, no agent and no model. The inputs are what the Question nodes
collected, `if / elif / else` is the Condition node, each action is one small task, and a redirect
is a call to the other topic's task. Started from the Union UI, the inputs appear as a form.

```python
from typing import Literal

import flyte

# No agent and no model: the steps always run in the same order, like a classic topic.
env = flyte.TaskEnvironment(name="return_request", resources=flyte.Resources(cpu=1, memory="1Gi"))


# Each action step of the topic is one small task (one tracked step on the run page).
# SAMPLE: replace the bodies with calls to your ERP, claims and email systems.
@env.task
async def create_credit_note(order_number: str, amount: float) -> str:
    return f"CN-{order_number[-4:]} for ${amount:.2f}"


@env.task
async def route_to_claims(order_number: str) -> str:
    return f"Claim opened for {order_number}; the claims team will call you within 2 business days."


@env.task
async def send_to_branch_manager(order_number: str, reason: str, amount: float) -> str:
    return f"Return for {order_number} ({reason}, ${amount:.2f}) sent to your branch manager for approval."


# "Redirect to another topic" = call that topic's task.
@env.task
async def damaged_goods_topic(order_number: str) -> str:
    return await route_to_claims(order_number)


# The topic itself. Its inputs are what the Question nodes collected;
# the if/elif/else is the Condition node; the return value is the final Message node.
@env.task
async def return_request(
    order_number: str,
    reason: Literal["DAMAGED", "WRONG_ITEM", "NOT_NEEDED"],
    amount: float,
) -> str:
    if amount < 100:
        credit_note = await create_credit_note(order_number, amount)  # Set variable
        message = f"Approved automatically. Credit note {credit_note} is on its way."
    elif reason == "DAMAGED":
        message = await damaged_goods_topic(order_number)
    else:
        message = await send_to_branch_manager(order_number, reason, amount)
    print(message)
    return message


if __name__ == "__main__":
    flyte.init_from_config()
    for inputs in [
        {"order_number": "SO-1001", "reason": "NOT_NEEDED", "amount": 45.0},
        {"order_number": "SO-1002", "reason": "DAMAGED", "amount": 860.0},
    ]:
        run = flyte.run(return_request, **inputs)
        print(run.url)
        run.wait()
        print(run.outputs())
```

```bash
flyte run --local fixed_topic_workflow.py return_request --order_number SO-1001 --reason NOT_NEEDED --amount 45
```

## 4. A tool that calls an API (REST API tool, HTTP Request node, connector)

**In Copilot Studio:** a REST API tool, a custom connector or an HTTP Request node, with a
connection that holds the credential (maker-provided credentials).

**On Union:** a task that calls the API with `httpx`. The credential is a secret that the user
creates once (`flyte create secret NAME`); the code only names it. `retries` and `timeout` on the
task replace the node's error handling. Flatten the response to simple text fields before
returning it.

```python
import os

import flyte
import httpx
from flyte.ai.agents import Agent

env = flyte.TaskEnvironment(
    name="order_api",
    image=flyte.Image.from_debian_base().with_pip_packages("litellm", "httpx"),
    resources=flyte.Resources(cpu=1, memory="1Gi"),
    # The connection's credential: stored once on Union as a secret, never in the code.
    secrets=[
        flyte.Secret(key="ANTHROPIC_API_KEY", as_env_var="ANTHROPIC_API_KEY"),
        flyte.Secret(key="ERP_API_TOKEN", as_env_var="ERP_API_TOKEN"),
    ],
)

# Placeholder address: ask the user for the real API's URL.
API_URL = "https://erp.example.com/api/orders"


# Tool = the REST API tool / HTTP Request node. retries: try again up to 3 times if the call
# fails; timeout: stop the call after 60 seconds.
@env.task(retries=3, timeout=60)
async def get_order_from_erp(order_number: str) -> dict[str, str]:
    """Fetch an order record from the ERP system by its order number."""
    headers = {"Authorization": f"Bearer {os.environ['ERP_API_TOKEN']}"}
    async with httpx.AsyncClient(timeout=30) as client:
        response = await client.get(API_URL, params={"order": order_number}, headers=headers)
        response.raise_for_status()  # an error here makes the task retry
    data = response.json()
    return {key: str(value) for key, value in data.items()}  # flatten for the agent


agent = Agent(
    name="order-api-helper",
    instructions="You answer questions about orders. Use get_order_from_erp and report what it returns.",
    model="claude-haiku-4-5",
    tools=[get_order_from_erp],
    max_turns=4,
)


@env.task(report=True)
async def ask_order_api_helper(message: str) -> str:
    result = await agent.run.aio(message)
    if result.error:
        raise RuntimeError(result.error)
    return result.summary


if __name__ == "__main__":
    flyte.init_from_config()
    run = flyte.run(ask_order_api_helper, message="Can you pull order SO-1001 from the ERP?")
    print(run.url)
    run.wait()
    print(run.outputs())
```

```bash
ERP_API_TOKEN=... flyte run --local rest_api_tool.py get_order_from_erp --order_number SO-1001
```

Secrets do not exist on the laptop, so a local run of the tool needs the variable set in the shell
Never print a real token.

## 5. A prompt with inputs and a structured output (prompt tool, AI Builder prompt)

**In Copilot Studio:** a Prompt tool built in the prompt builder, with input variables and JSON
output, used by an agent or by "Run a prompt" in an agent flow.

**On Union:** a task that makes one model call and returns a typed result. This is a fixed workflow
with a model step, not an agent. `@flyte.trace` records each model call on the run page. Without a
model key (on the laptop) the helper returns a labelled stand-in answer.

```python
import asyncio
import json
import os
from dataclasses import dataclass

import flyte
from litellm import acompletion

env = flyte.TaskEnvironment(
    name="email_triage",
    image=flyte.Image.from_debian_base().with_pip_packages("litellm"),
    resources=flyte.Resources(cpu=1, memory="1Gi"),
    secrets=[flyte.Secret(key="ANTHROPIC_API_KEY", as_env_var="ANTHROPIC_API_KEY")],
)

# The prompt template: {email} and {branch} are the prompt's inputs.
PROMPT = """You triage customer emails for the {branch} branch of a building-supply distributor.
Reply with JSON only: {{"category": "order status" | "complaint" | "quote request" | "other",
"urgency": "low" | "medium" | "high", "summary": "<one sentence>"}}

Email:
{email}"""


# The structured output (the prompt's JSON output, with named fields).
@dataclass
class Triage:
    category: str
    urgency: str
    summary: str


# One model call. @flyte.trace records its input and output on the run page; if the run is
# retried, a call that already finished is not paid for twice.
@flyte.trace
async def call_model(prompt: str) -> str:
    if not os.environ.get("ANTHROPIC_API_KEY"):
        # Local test without a model key: STAND-IN answer, no model was called.
        return '```json\n{"category": "other", "urgency": "low", "summary": "STAND-IN: no model was called"}\n```'
    response = await acompletion(model="claude-haiku-4-5", messages=[{"role": "user", "content": prompt}])
    return response.choices[0].message.content


# The prompt tool: typed inputs in, typed result out.
@env.task
async def triage_email(email: str, branch: str = "Dallas") -> Triage:
    text = await call_model(PROMPT.format(email=email, branch=branch))
    text = text[text.find("{") : text.rfind("}") + 1]  # drop ```json fences or extra words
    return Triage(**json.loads(text))


# A fixed workflow with a model step (not an agent): triage several emails at once.
@env.task
async def triage_inbox(emails: list[str]) -> list[Triage]:
    return await asyncio.gather(*(triage_email(email) for email in emails))


SAMPLE_EMAILS = [  # SAMPLE DATA
    "Where is order SO-1001? It was due Monday and my crew is waiting on site.",
    "Three bundles of shingles in my last delivery were cracked. This is the second time.",
    "Can you quote 40 sheets of 1/2in drywall for pickup next week?",
]

if __name__ == "__main__":
    flyte.init_from_config()
    run = flyte.run(triage_inbox, emails=SAMPLE_EMAILS)
    print(run.url)
    run.wait()
    print(run.outputs())
```

```bash
flyte run --local prompt_tool.py triage_email --email "Where is order SO-1001?"   # stand-in answer, no key
```

## 6. An agent that answers from our documents (knowledge, generative answers)

**In Copilot Studio:** you add knowledge sources (SharePoint, files, websites) and the agent
writes generative answers with citations; "Allow ungrounded responses" is off.

**On Union:** there are no built-in knowledge sources and nothing indexes documents for you. The
buildable equivalent is a search tool the agent must call, plus instructions to answer only from
what it returns and to name the source. Tell the user this before building. Start with the
documents in the file or loaded from storage; for a large document set the search tool calls a
real search service instead.

```python
import re

import flyte
from flyte.ai.agents import Agent

env = flyte.TaskEnvironment(
    name="policy_answers",
    image=flyte.Image.from_debian_base().with_pip_packages("litellm"),
    resources=flyte.Resources(cpu=1, memory="1Gi"),
    secrets=[flyte.Secret(key="ANTHROPIC_API_KEY", as_env_var="ANTHROPIC_API_KEY")],
)

# SAMPLE DATA: the knowledge source. Replace with files loaded from your document store.
DOCUMENTS = {
    "Returns Policy": "Unopened products can be returned within 30 days with the receipt. "
    "Special-order items and cut-to-length materials cannot be returned. A 15% restocking fee applies after 14 days.",
    "Delivery Policy": "Standard delivery is next business day for orders placed before 2pm. "
    "Deliveries over $1,500 are free; otherwise a $75 delivery fee applies. Jobsite deliveries need someone on site to sign.",
    "Credit Accounts": "Contractors can apply for a 30-day credit account with two trade references. "
    "Approval takes 3 to 5 business days.",
}


# Tool = the knowledge source. Simple keyword scoring; swap in a real search index later.
@env.task
async def search_documents(question: str) -> list[dict[str, str]]:
    """Search the company policy documents. Returns the best matching passages with their document titles."""
    words = set(re.findall(r"[a-z0-9]+", question.lower())) - {"the", "a", "an", "is", "do", "i", "can", "what", "how", "for", "of", "to", "my"}
    hits = []
    for title, text in DOCUMENTS.items():
        for passage in text.split(". "):
            score = len(words & set(re.findall(r"[a-z0-9]+", passage.lower())))
            if score:
                hits.append((score, {"title": title, "passage": passage}))
    return [hit for _, hit in sorted(hits, key=lambda h: -h[0])[:3]]


# The instructions replace "Allow ungrounded responses: off" and citations.
agent = Agent(
    name="policy-answers",
    instructions=(
        "You answer questions about company policies. Always call search_documents first. "
        "Answer only from the passages it returns and name the document title you used, like (Source: Returns Policy). "
        "If the passages do not answer the question, say \"I don't know\" and do not guess."
    ),
    model="claude-haiku-4-5",
    tools=[search_documents],
    max_turns=4,
)


@env.task(report=True)
async def ask_policy_question(message: str) -> str:
    result = await agent.run.aio(message)
    if result.error:
        raise RuntimeError(result.error)
    return result.summary


if __name__ == "__main__":
    flyte.init_from_config()
    run = flyte.run(ask_policy_question, message="Can I return special-order items?")
    print(run.url)
    run.wait()
    print(run.outputs())
```

## 7. Tools from an MCP server

**In Copilot Studio:** Add a tool, Model Context Protocol, then server URL and an API key header.

**On Union:** `MCPServerSpec` in `mcp_servers=[...]`. The server's tools become the agent's tools
with the descriptions the server provides. Three things are specific to flyte 2.13.6 and are in
the file: the image needs `mcp<2`, the URL must be the streamable-HTTP endpoint, and the tools
must be loaded with `await agent._ensure_mcp_loaded()` before the first run (otherwise the model
never sees them and invents an answer). Re-check these three when the installed version changes.

```python
import os

import flyte
from flyte.ai.agents import Agent, MCPServerSpec

env = flyte.TaskEnvironment(
    name="mcp_tools",
    # "mcp<2": the agent's MCP connector does not work with mcp 2.x yet.
    image=flyte.Image.from_debian_base().with_pip_packages("litellm", "mcp<2"),
    resources=flyte.Resources(cpu=1, memory="1Gi"),
    # Server URL: set STOCK_MCP_URL in your shell when you start the run; it is passed on to the cluster.
    env_vars={"STOCK_MCP_URL": os.environ.get("STOCK_MCP_URL", "")},
    secrets=[
        flyte.Secret(key="ANTHROPIC_API_KEY", as_env_var="ANTHROPIC_API_KEY"),
        flyte.Secret(key="STOCK_MCP_TOKEN", as_env_var="STOCK_MCP_TOKEN"),  # the server's API key
    ],
)


@env.task(report=True)
async def ask_stock_agent(message: str) -> str:
    # The MCP server's tools become the agent's tools; descriptions come from the server.
    stock_server = MCPServerSpec(
        name="stock",
        url=os.environ["STOCK_MCP_URL"],  # e.g. https://<server>/mcp/mcp (streamable HTTP)
        headers={"Authorization": f"Bearer {os.environ['STOCK_MCP_TOKEN']}"},
        tool_filter=["get_stock_level"],  # only these server tools are offered to the agent
    )
    agent = Agent(
        name="stock-agent",
        instructions="You answer stock questions. Always check the stock level before answering. Be brief.",
        model="claude-haiku-4-5",
        mcp_servers=[stock_server],
        max_turns=6,
    )
    # Needed in flyte 2.13.6: connect and list the server's tools now; otherwise the first run
    # does not hand them to the model and it answers without calling them (and makes numbers up).
    await agent._ensure_mcp_loaded()
    result = await agent.run.aio(message)
    if result.error:
        raise RuntimeError(result.error)
    return result.summary


if __name__ == "__main__":
    flyte.init_from_config()
    run = flyte.run(ask_stock_agent, message="How many sheets of PLY-4X8 do we have?")
    print(run.url)
    run.wait()
    print(run.outputs())
```

```bash
STOCK_MCP_URL=https://<your-server>/mcp/mcp python mcp_tools.py
```

## 8. Ask a person first: approvals, and waiting for a person's answer

**In Copilot Studio:** "Ask the end user before running" on a tool; "Run a multistage approval" and
"Request for information" in an agent flow; and, for cases the agent cannot handle, the Escalate
topic with a Transfer conversation node.

**On Union:** a run can pause until a person answers. `@tool(requires_approval=True)` pauses before
a sensitive tool; `flyte.new_condition` pauses a workflow for a yes/no, a number or typed text.
The person answers on the run page in the Union UI (the paused step shows the question and a
Signal button) or with a command. This happens in Union, not inside the chat, and it is not a
live handoff to a contact-centre agent: that has no equivalent (see `no-equivalent.md`).

Approval before a tool runs:

```python
import flyte
from flyte.ai.agents import Agent, tool

env = flyte.TaskEnvironment(
    name="credit_helper",
    image=flyte.Image.from_debian_base().with_pip_packages("litellm"),
    resources=flyte.Resources(cpu=1, memory="1Gi"),
    secrets=[flyte.Secret(key="ANTHROPIC_API_KEY", as_env_var="ANTHROPIC_API_KEY")],
)

# SAMPLE DATA: replace with a call to the real invoicing system.
INVOICES = {"INV-2001": {"customer": "Acme Roofing", "amount_usd": "1250.00", "status": "paid"}}


# Read-only tool: runs without asking anyone.
@env.task
async def look_up_invoice(invoice_id: str) -> dict[str, str]:
    """Look up the customer, amount and status of an invoice by its invoice number."""
    return INVOICES.get(invoice_id, {"customer": "not found", "amount_usd": "0", "status": "not found"})


# Sensitive tool: same as "Ask the end user before running" in Copilot Studio.
# Before it runs, the run pauses and a person must approve or reject the call.
@tool(requires_approval=True)
@env.task
async def issue_credit_note(invoice_id: str, amount_usd: float, reason: str) -> str:
    """Issue a credit note against an invoice. Returns the credit note number."""
    print(f"SAMPLE: would issue a credit note of {amount_usd} USD on {invoice_id}: {reason}")
    return "CN-0007"


agent = Agent(
    name="credit-helper",
    instructions=(
        "You help the billing team. Look up the invoice first. Issue a credit note only when asked to, "
        "and only for an invoice that exists. If a credit note is declined, say so and do not retry. "
        "Answer in two sentences at most."
    ),
    model="claude-haiku-4-5",
    tools=[look_up_invoice, issue_credit_note],
    max_turns=8,
)


@env.task(report=True)
async def ask_credit_helper(message: str) -> str:
    result = await agent.run.aio(message)
    if result.error:
        raise RuntimeError(result.error)
    return result.summary


if __name__ == "__main__":
    flyte.init_from_config()
    run = flyte.run(ask_credit_helper, message="Please issue a 100 USD credit note on INV-2001, the delivery was late.")
    print(run.url)  # the run pauses until someone approves or rejects the credit note
    run.wait()
    print(run.outputs())
```

```bash
flyte get condition <run-name>                              # shows the paused step; note the Action column
flyte signal condition <run-name> <action> true             # approve (false = reject)
```

If rejected, the tool does not run and the agent is told so; it then answers that the request was
declined. Because `@tool` wraps the task, run it locally through the wrapped task
(`issue_credit_note.target`), not by name.

Hand a case to a person and wait for their typed answer (a fixed workflow, no agent):

```python
from datetime import timedelta

import flyte
import flyte.errors

env = flyte.TaskEnvironment(
    name="ask_a_person",
    image=flyte.Image.from_debian_base(),
    resources=flyte.Resources(cpu=1, memory="1Gi"),
)


# Step 1: put together what the person needs to see.
@env.task
async def prepare_case(customer: str, problem: str) -> str:
    # SAMPLE DATA: replace with lookups in the real order and account systems.
    return f"**Customer:** {customer}\n\n**Problem:** {problem}\n\n**Open orders:** SO-1001 (shipped), SO-1002 (on hold)"


# Step 3: carry on with whatever the person answered.
@env.task
async def reply_to_customer(customer: str, answer: str) -> str:
    return f"Reply sent to {customer}: {answer}"


# The whole flow. Step 2 pauses the run, like "Request for information" in an agent flow:
# a person reads the case and types an answer; nothing runs until they do or time runs out.
@env.task
async def hand_to_person(customer: str, problem: str, wait_minutes: int = 60) -> str:
    case = await prepare_case(customer, problem)
    question = await flyte.new_condition.aio(
        "staff_answer",
        prompt=f"## Case needs a person\n\n{case}\n\nType the answer to send to the customer.",
        prompt_type="markdown",
        data_type=str,
        timeout=timedelta(minutes=wait_minutes),
    )
    try:
        answer = await question.wait.aio()
    except flyte.errors.ConditionTimedoutError:
        answer = "Thanks for your patience. A team member will call you back on the next business day."
    return await reply_to_customer(customer, answer)


if __name__ == "__main__":
    flyte.init_from_config()
    run = flyte.run(hand_to_person, customer="Acme Roofing", problem="SO-1002 has been on hold for a week.")
    print(run.url)  # the run pauses at step 2 until someone answers
    run.wait()
    print(run.outputs())
```

```bash
flyte signal condition <run-name> <action> "We released the hold; SO-1002 ships tomorrow."
```

Always set a `timeout` and decide what happens when nobody answers. While a run waits, its
container stays up, so keep the waiting task small.

## 9. An autonomous agent on a schedule (Recurrence trigger)

**In Copilot Studio:** an event trigger of type Recurrence starts the agent with no user; the
trigger payload and the instructions tell it what to do.

**On Union:** a `flyte.Trigger` with a `flyte.Cron` schedule on the agent's task. A schedule only
exists once deployed, and it keeps running until deactivated or deleted. The scheduled time is
passed in as UTC.

```python
from datetime import datetime

import flyte
from flyte.ai.agents import Agent

env = flyte.TaskEnvironment(
    name="morning_check",
    image=flyte.Image.from_debian_base().with_pip_packages("litellm"),
    resources=flyte.Resources(cpu=1, memory="1Gi"),
    secrets=[flyte.Secret(key="ANTHROPIC_API_KEY", as_env_var="ANTHROPIC_API_KEY")],
)


# Tool: the agent calls it to see which orders need attention.
@env.task
async def list_orders_on_hold() -> list[str]:
    """List the sales orders that are currently on hold, with how many days they have been on hold."""
    # SAMPLE DATA: replace with a query against the real order system.
    return ["SO-1002 on hold 7 days (credit check)", "SO-1017 on hold 2 days (missing PO number)"]


agent = Agent(
    name="morning-check",
    instructions=(
        "Every weekday morning you review orders on hold and write a short briefing for the branch manager: "
        "one line per order with the next step, oldest first."
    ),
    model="claude-haiku-4-5",
    tools=[list_orders_on_hold],
    max_turns=5,
)

# The "Recurrence" trigger: 7:00 every Monday to Friday, New York time.
# Cron fields: minute hour day-of-month month day-of-week.
weekday_mornings = flyte.Trigger(
    "weekday_mornings",
    flyte.Cron("0 7 * * 1-5", timezone="America/New_York"),
    inputs={"scheduled_for": flyte.TriggerTime},  # the time the schedule fired is passed in here
)


@env.task(report=True, triggers=weekday_mornings)
async def morning_briefing(scheduled_for: datetime) -> str:
    result = await agent.run.aio(f"Write the on-hold briefing for {scheduled_for:%A %d %B %Y}.")
    if result.error:
        raise RuntimeError(result.error)
    return result.summary


if __name__ == "__main__":
    flyte.init_from_config()
    flyte.deploy(env)  # a schedule only starts once deployed; it runs with nobody watching
```

```bash
flyte run --local scheduled_agent.py list_orders_on_hold                      # test the tool
flyte get trigger                                                             # list schedules
flyte update trigger weekday_mornings morning_check.morning_briefing --deactivate   # pause (--activate resumes)
flyte delete trigger weekday_mornings morning_check.morning_briefing                # remove
```

To check a new schedule without waiting, run the task once by hand
(`flyte run scheduled_agent.py morning_briefing --scheduled_for 2026-12-07T07:00:00`). If you
deploy a temporary every-minute schedule to prove it fires, delete it straight afterwards.

## 10. An agent started by an event from another system

**In Copilot Studio:** an event trigger from a connector ("When a new email arrives", "When an item
is created") sends a trigger payload to the agent.

**On Union:** there is no library of connector triggers. The other system sends an HTTP POST with
the payload to a webhook, and each POST starts one run of the agent task. The ready-made webhook
below needs no web code. If the source system cannot send HTTP calls, use a schedule (pattern 9)
whose first tool fetches the new items. If the event is a new file that another workflow on Union
produces or collects, start on the published file instead (end of this pattern).

```python
import flyte
from flyte.ai.agents import Agent
from flyte.app.extras import FlyteWebhookAppEnvironment

env = flyte.TaskEnvironment(
    name="supplier_inbox",
    # fastapi: this file also defines the web endpoint, so the agent's machine must be able to load it.
    image=flyte.Image.from_debian_base().with_pip_packages("litellm", "fastapi"),
    resources=flyte.Resources(cpu=1, memory="1Gi"),
    secrets=[flyte.Secret(key="ANTHROPIC_API_KEY", as_env_var="ANTHROPIC_API_KEY")],
)

# SAMPLE DATA: replace with the real supplier master data and ticket system.
SUPPLIERS = {"orders@acme-lumber.com": {"name": "Acme Lumber", "account": "SUP-311", "buyer": "Dana Ortiz"}}


@env.task
async def look_up_supplier(email: str) -> dict[str, str]:
    """Find the supplier account and responsible buyer for a sender email address."""
    return SUPPLIERS.get(email, {"name": "unknown", "account": "", "buyer": ""})


@env.task
async def file_ticket(queue: str, supplier_account: str, summary: str) -> str:
    """File a ticket in a queue: 'price-change', 'delivery-delay', 'invoice' or 'other'. Returns the ticket number."""
    print(f"SAMPLE: would file in {queue} for {supplier_account}: {summary}")
    return "TCK-0107"


agent = Agent(
    name="supplier-inbox",
    instructions=(
        "You triage emails from suppliers. Look up the supplier, decide which queue the email belongs to, "
        "file exactly one ticket with a one-sentence summary, then reply with the queue and ticket number."
    ),
    model="claude-haiku-4-5",
    tools=[look_up_supplier, file_ticket],
    max_turns=6,
)


# Copilot Studio: the event trigger. Its inputs are the trigger payload fields.
@env.task(report=True)
async def handle_supplier_email(sender: str, subject: str, body: str) -> str:
    result = await agent.run.aio(f"New email from {sender}\nSubject: {subject}\n\n{body}")
    if result.error:
        raise RuntimeError(result.error)
    return result.summary


# Ready-made webhook: another system POSTs the payload, each POST starts one run.
inbox_endpoint = FlyteWebhookAppEnvironment(
    name="supplier-inbox-webhook",
    endpoints=["health", "run_task", "get_run"],
    task_allowlist=["supplier_inbox.handle_supplier_email"],  # nothing else can be started
    resources=flyte.Resources(cpu=1, memory="1Gi"),
    requires_auth=True,  # callers must send a Union token
    depends_on=[env],
)

if __name__ == "__main__":
    import flyte.remote

    flyte.init_from_config()
    flyte.deploy(inbox_endpoint)
    url = flyte.remote.App.get(name="supplier-inbox-webhook").endpoint
    path = f"/run-task/{flyte.current_domain()}/{flyte.current_project()}/supplier_inbox.handle_supplier_email"
    print(f"POST {url}{path}")
```

The request the other system sends:

```bash
curl --compressed -X POST "<endpoint>/run-task/<domain>/<project>/supplier_inbox.handle_supplier_email" \
  -H "Authorization: Bearer <Union API key>" -H "Content-Type: application/json" \
  -d '{"sender": "orders@acme-lumber.com", "subject": "Price change", "body": "Lumber prices go up 4% on Jan 1."}'
# -> {"url": "<run link>", "name": "<run name>"}
```

The path is `/run-task/{domain}/{project}/{task}` and the body is the task's inputs. The caller
must send a valid Union credential even with `requires_auth=False`; for a system (not a person)
that is an API key which a Union administrator issues. To try it yourself without a key, run
`flyte proxy app supplier-inbox-webhook --port 8600` (needs `uv add aiohttp`) and POST to `http://localhost:8600/...`.
Stop and remove the endpoint with `flyte update app supplier-inbox-webhook --deactivate --wait`
then `flyte delete app supplier-inbox-webhook`.

**Started by a new file.** A run can also start by itself whenever a new file is published on
Union under a name: add a `flyte.OnArtifact` trigger to the agent task (or to a fixed workflow).
One step fetches or receives the file and publishes it; the triggered task starts once for every
new version, whoever published it (another workflow, a scheduled check, or by hand with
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


# The event trigger: starts by itself for every new version of "supplier_price_file".
# Put the agent call (as in the file above) inside this task when judgment is needed.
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

## 11. Publish the agent so people can chat with it

**In Copilot Studio:** Publish, then a channel: Demo website, Custom website, Teams and Microsoft
Copilot. Suggested prompts appear on the welcome page.

**On Union:** one channel, a hosted chat page with its own link. Each message is one tracked run
with the tool calls as steps, recorded under the person who sent it. Tell the user up front what
the page does not do: no Teams or other channels, text answers only (no cards, buttons or file
upload), the conversation is lost when the page is reloaded, the agent does not see who the user
is. Every message starts a fresh run.

```python
import flyte
from flyte.ai.agents import Agent
from flyte.ai.chat import AgentChatAppEnvironment

# Where the agent and its tools run (each chat message becomes one tracked run).
env = flyte.TaskEnvironment(
    name="order_chat",
    image=flyte.Image.from_debian_base().with_pip_packages("litellm"),
    resources=flyte.Resources(cpu=1, memory="1Gi"),
    secrets=[flyte.Secret(key="ANTHROPIC_API_KEY", as_env_var="ANTHROPIC_API_KEY")],
)

# SAMPLE DATA: replace with a call to the real order system.
ORDERS = {
    "SO-1001": {"status": "shipped", "carrier": "UPS", "eta": "2026-12-08"},
    "SO-1002": {"status": "on hold", "carrier": "", "eta": ""},
}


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


# One chat message = one run. `history` is the conversation so far on the page.
@env.task(report=True)
async def chat_turn(message: str, history: list[dict[str, str]]) -> str:
    result = await agent.run.aio(message, memory=history)
    if result.error:
        raise RuntimeError(result.error)
    return result.summary


# The published chat page (Copilot Studio: Publish + website channel).
chat_page = AgentChatAppEnvironment(
    name="order-helper-chat",
    agent=agent,
    task_entrypoint=chat_turn,  # run each message as a tracked run, tool calls as steps
    passthrough_auth=True,  # the run is started with the signed-in person's identity
    title="Order helper",
    subtitle="Ask where a sales order is, or report a problem with one.",
    prompt_nudges=[  # Copilot Studio: suggested prompts
        {"label": "Track an order", "prompt": "Where is order SO-1001?"},
        {"label": "Report a problem", "prompt": "Order SO-1002 has been on hold for a week, please escalate."},
    ],
    image=flyte.Image.from_debian_base().with_pip_packages("litellm", "fastapi", "uvicorn"),
    resources=flyte.Resources(cpu=1, memory="1Gi"),
    requires_auth=True,  # only people who can sign in to Union can open the page
    depends_on=[env],
)

if __name__ == "__main__":
    import flyte.remote

    flyte.init_from_config()
    flyte.deploy(chat_page)
    app = flyte.remote.App.get(name="order-helper-chat")
    print("Chat page:", app.endpoint)  # the link people open
    print("Union UI:", app.url)  # status, logs and settings in Union
```

```bash
python chat_page.py                                            # deploy; prints the link (first time takes a few minutes)
flyte update app order-helper-chat --deactivate --wait         # switch it off
flyte delete app order-helper-chat                             # remove it
```

`requires_auth=True` means only people who can sign in to your Union organization can open the
page. Leave it on: with per-message runs, chatting needs a signed-in user either way.

Check the deployed page yourself before handing over the link (the user cannot see what you see):

```bash
flyte proxy app order-helper-chat --port 8611 &     # a local door into the page, signed in as you; pick a free port
curl --compressed -X POST http://localhost:8611/api/chat -H "Content-Type: application/json" \
  -d '{"message": "Where is order SO-1001?", "history": []}'     # answer is in "summary"; allow 30 seconds
```

Wait until `http://localhost:8611/` returns the page before posting (a new app needs a minute to
start), keep `--compressed` (answers are gzip-compressed), and stop the proxy afterwards.

Faster tool calls (only if the user asks): keep the agent task in its own environment and move
the tools to a second one with `reusable=flyte.ReusePolicy(replicas=1, idle_ttl=300, concurrency=4)`
and `"unionai-reuse"` added to its image packages; the agent's environment lists it in
`depends_on`. Never make the
agent's own environment reusable together with its tools.

## 12. A main agent with specialist agents, and remembering between conversations

**In Copilot Studio:** child agents inside the agent, connected agents published separately; the
main agent picks one by its description, sends a task and gets a summary back. Global variables
and conversation history carry what was said earlier.

**On Union:** a specialist is an `Agent` wrapped in a task; the task's docstring is the description
the main agent chooses by. The run page shows the nesting: main agent, specialist, the
specialist's tool.

```python
import flyte
from flyte.ai.agents import Agent

env = flyte.TaskEnvironment(
    name="child_agents",
    image=flyte.Image.from_debian_base().with_pip_packages("litellm"),
    resources=flyte.Resources(cpu=1, memory="1Gi"),
    secrets=[flyte.Secret(key="ANTHROPIC_API_KEY", as_env_var="ANTHROPIC_API_KEY")],
)

# SAMPLE DATA: replace with calls to the real billing and shipping systems.
INVOICES = {"INV-501": {"amount": "1,240.00 USD", "status": "overdue", "due": "2026-11-30"}}
SHIPMENTS = {"SH-77": {"status": "in transit", "carrier": "FedEx", "eta": "2026-12-06"}}


# Tools that only the specialists use.
@env.task
async def look_up_invoice(invoice_id: str) -> dict[str, str]:
    """Look up the amount, status and due date of an invoice by its invoice number."""
    return INVOICES.get(invoice_id, {"amount": "", "status": "not found", "due": ""})


@env.task
async def look_up_shipment(shipment_id: str) -> dict[str, str]:
    """Look up the status, carrier and expected arrival of a shipment by its shipment number."""
    return SHIPMENTS.get(shipment_id, {"status": "not found", "carrier": "", "eta": ""})


billing_agent = Agent(
    name="billing-specialist",
    instructions="You answer billing questions. Look up the invoice before answering. Be brief.",
    model="claude-haiku-4-5",
    tools=[look_up_invoice],
)
delivery_agent = Agent(
    name="delivery-specialist",
    instructions="You answer delivery questions. Look up the shipment before answering. Be brief.",
    model="claude-haiku-4-5",
    tools=[look_up_shipment],
)


# Child agents: the main agent picks one by the description in the docstring.
# A task goes in, the specialist's summary comes back.
@env.task
async def billing_specialist(task: str) -> str:
    """Hand over any question about invoices, amounts owed, payments or due dates. Include the invoice number."""
    result = await billing_agent.run.aio(task)
    return result.summary or f"Billing specialist failed: {result.error}"


@env.task
async def delivery_specialist(task: str) -> str:
    """Hand over any question about shipments, deliveries, carriers or arrival dates. Include the shipment number."""
    result = await delivery_agent.run.aio(task)
    return result.summary or f"Delivery specialist failed: {result.error}"


main_agent = Agent(
    name="main-agent",
    instructions="You are the front desk. Hand each question to the right specialist and pass on their answer.",
    model="claude-haiku-4-5",
    tools=[billing_specialist, delivery_specialist],
    max_turns=6,
)


@env.task(report=True)
async def ask_main_agent(message: str) -> str:
    result = await main_agent.run.aio(message)
    if result.error:
        raise RuntimeError(result.error)
    return result.summary


if __name__ == "__main__":
    flyte.init_from_config()
    run = flyte.run(ask_main_agent, message="How much do we owe on invoice INV-501 and when was it due?")
    print(run.url)
    run.wait()
    print(run.outputs())
```

A connected agent (published on its own with `flyte deploy child_agents.py env`, used by name from
another file). Wrap the reference in a small function; passing the reference straight into
`tools=[...]` does not work in flyte 2.13.6:

```python
import flyte
import flyte.remote
from flyte.ai.agents import Agent

env = flyte.TaskEnvironment(
    name="connected_agent",
    image=flyte.Image.from_debian_base().with_pip_packages("litellm"),
    resources=flyte.Resources(cpu=1, memory="1Gi"),
    secrets=[flyte.Secret(key="ANTHROPIC_API_KEY", as_env_var="ANTHROPIC_API_KEY")],
)

# Connected agent: a specialist that someone else published on its own
# (`flyte deploy child_agents.py env`). We only know its name; the newest published version is used.
published_billing = flyte.remote.Task.get("child_agents.billing_specialist", auto_version="latest")


# The published agent carries no description for this agent, so wrap it in a small
# function: the docstring tells the main agent when to hand work over.
async def billing_specialist(task: str) -> str:
    """Hand over any question about invoices, amounts owed, payments or due dates. Include the invoice number."""
    return await published_billing(task=task)


main_agent = Agent(
    name="main-agent",
    instructions="You are the front desk. Hand billing questions to the billing specialist and pass on the answer.",
    model="claude-haiku-4-5",
    tools=[billing_specialist],
    max_turns=6,
)


@env.task(report=True)
async def ask_connected(message: str) -> str:
    result = await main_agent.run.aio(message)
    if result.error:
        raise RuntimeError(result.error)
    return result.summary


if __name__ == "__main__":
    flyte.init_from_config()
    run = flyte.run(ask_connected, message="How much do we owe on invoice INV-501?")
    print(run.url)
    run.wait()
    print(run.outputs())
```

Remembering between conversations: a `MemoryStore` keyed by a conversation or user id keeps the
transcript in Union's storage, so a later run continues where the earlier one stopped.

```python
import flyte
from flyte.ai.agents import Agent, MemoryStore

env = flyte.TaskEnvironment(
    name="remember_conversations",
    image=flyte.Image.from_debian_base().with_pip_packages("litellm"),
    resources=flyte.Resources(cpu=1, memory="1Gi"),
    secrets=[flyte.Secret(key="ANTHROPIC_API_KEY", as_env_var="ANTHROPIC_API_KEY")],
)

agent = Agent(
    name="branch-assistant",
    instructions="You help branch staff. Remember what people tell you about themselves. Answer in one sentence.",
    model="claude-haiku-4-5",
)


# One message in a conversation. Reusing the same conversation_id continues the conversation,
# even weeks later: the earlier messages are loaded from storage and given to the agent.
@env.task(report=True)
async def chat(message: str, conversation_id: str) -> str:
    memory = await MemoryStore.get_or_create.aio(key=f"branch-assistant-{conversation_id}")
    result = await agent.run.aio(message, memory=memory)  # earlier messages + this one
    await memory.save.aio()  # store the conversation, including this turn
    if result.error:
        raise RuntimeError(result.error)
    return result.summary


if __name__ == "__main__":
    flyte.init_from_config()
    for message in ["My branch is Dallas North.", "Which branch am I in?"]:
        run = flyte.run(chat, message=message, conversation_id="demo-user-1")
        print(run.url)
        run.wait()
        print(run.outputs())
```
