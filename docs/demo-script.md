# Demo Script — Agentic Student Survey

Open **http://&lt;frontend-loadbalancer&gt;/assistant**. Click
**"New conversation"** between scenarios so each starts fresh.

## Scenario 1 — Create (multi-turn intake + confirmation)

1. **You:** `Create a survey for Jane Smith. She liked atmosphere and sports. She heard about the university from friends.`
2. **Agent:** lists the remaining required fields (street/city/state/zip,
   phone, email, recommendation).
3. **You:** `She lives at 12 Main St, Boston MA 02118, phone 617-555-0101, email jane@example.com. She is very likely to recommend.`
4. **Agent:** shows a JSON summary of the draft and asks *“Shall I create it? (yes / no)”*.
5. **You:** `yes`
6. **Agent:** `Created survey #N for Jane Smith.`

## Scenario 2 — Read / query

1. **You:** `Show all surveys where students liked dorms.`
2. **Agent:** returns a list of matching surveys (or “No surveys matched.”).

Extra: `How many students are unlikely to recommend the school?`
→ Agent answers with a count.

## Scenario 3 — Update

1. **You:** `Change John Doe's recommendation to Likely.`
2. **Agent:** finds the survey, summarises the proposed change,
   and asks for confirmation.
3. **You:** `yes`
4. **Agent:** `Updated #N John Doe · … · recommendation: Likely.`

Ambiguous case: `Update Jane's survey and change interest source to Internet.`
→ If more than one Jane exists, the agent lists them and asks for the id.

## Scenario 4 — Delete with safety

1. **You:** `Delete John Doe's survey.`
2. **Agent:** `I found #N John Doe · 2026-03-02 · liked: Campus · recommendation: Likely. Do you want me to delete this survey? (yes / no)`
3. **You:** `no`
4. **Agent:** `Okay, I won't delete that survey.` *(nothing was deleted)*
5. **You:** `Delete survey N`
6. **Agent:** asks again, you reply `yes`, survey is deleted.

## What reviewers should see in the video

- The chat UI at `/assistant` with example-prompt shortcuts.
- Multi-turn follow-up questions during Create.
- A visible **yes / no** confirmation box for every write.
- `kubectl get pods` showing all three pods (`*-frontend`, `*-backend`, `*-agent`).
- Agent logs printing the LangGraph intent decisions and tool calls.
