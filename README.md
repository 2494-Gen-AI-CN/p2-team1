# p2-<team-name> — AI-Assisted Business Workflow
 
> LangGraph + Amazon Bedrock assistant that routes business requests, answers from company documents with citations, uses tools, reviews its own drafts, and **pauses for human approval before taking any action**.
 
**Course:** 2494 · Gen-AI Python — Project 2 (Weeks 9–11)
**Team 1:** Hodo Abdirizak · David Lu · Astha Patel · Michael Skinner
**Showcase:** Thursday 24 December 2026
 
---
 
## 1. The Business
 
**Business:** `<e.g. Purchase requests and exceptions>`
 
**Who uses it:** `<e.g. employees submitting purchase requests; procurement staff approving them>`
 
**What it may do:**
- Answer policy questions using only the business's documents, with citations
- Look up records (e.g. `<request status, vendor details>`)
- Draft and propose an action (e.g. `<submit / approve / escalate a request>`)
 
**What it must NOT do:**
- Take any action without a human approving it first
- Answer from outside knowledge when the documents don't support it
- Store or log personal contact details (emails/phone numbers are masked)
 
> ⚠️ All actions in this system are **simulated** — they write to a local file/table, not a real system.
 
---
 
## 2. Architecture
 
### Graph diagram
 
```mermaid
flowchart TD
    START([START]) --> MASK[mask_pii]
    MASK --> TRIAGE[triage / classify]
    TRIAGE -->|policy question| RETRIEVE[retrieve docs]
    TRIAGE -->|record lookup| LOOKUP[read-only tool]
    TRIAGE -->|action request| PLAN[plan action]
    TRIAGE -->|out of scope| UNSUPPORTED([outcome: unsupported])
 
    RETRIEVE --> ANSWER[grounded answer]
    LOOKUP --> DRAFT[draft reply]
    PLAN --> DRAFT
    ANSWER --> REVIEW{reviewer}
    DRAFT --> REVIEW
 
    REVIEW -->|rejected, retries left| DRAFT
    REVIEW -->|rejected, limit hit| ESCALATED([outcome: escalated])
    REVIEW -->|approved, no action| ANSWERED([outcome: answered])
    REVIEW -->|approved, has action| APPROVAL{{human approval — pause}}
 
    APPROVAL -->|approve| ACT[side-effect tool — simulated]
    APPROVAL -->|reject| CANCELLED([outcome: cancelled])
    ACT --> COMPLETED([outcome: completed])
 
    LOOKUP -. tool error .-> FAILED([outcome: failed])
    ACT -. tool error .-> FAILED
```
 
> Update node names to match the final code.
 
### Nodes
 
| Node | Purpose (one sentence) |
|---|---|
| `mask_pii` | Masks emails and phone numbers before any model or log sees the message. |
| `triage` | Classifies the request into a route using structured output. |
| `retrieve` | Fetches the top-k relevant document chunks from Chroma. |
| `grounded_answer` | Answers only from retrieved text and returns cited document ids. |
| `lookup` | Calls the read-only tool to fetch record data. |
| `plan_action` | Proposes an action with its arguments — does not execute it. |
| `review` | Checks the draft against policy and record facts; rejects with feedback. |
| `human_approval` | Pauses the graph and shows the planned action to a person. |
| `execute_action` | Runs the simulated side-effect tool after approval. |
 
### Roles
- **Triage** — decides the route
- **Worker** — retrieves, calls tools, drafts
- **Reviewer** — checks drafts against policy and records
 
### Tools
| Tool | Type | Description |
|---|---|---|
| `<lookup_record>` | Read-only | `<Reads from data/records.sqlite>` |
| `<submit_request>` | Side effect (simulated) | `<Appends a row to data/actions.csv>` |
 
### Where code (not the model) decides
- Cited document ids are checked against the retrieved ids; unretrieved citations are flagged
- The side-effect tool only runs after a human clicks **Approve**
- The review loop is capped at `MAX_REVIEWS = <n>` by a counter in state
- Routes are validated against an allowed list before branching
- PII masking happens in code before any model call
 
---
 
## 3. Data
 
- **Source:** `<invented / public source + link>` — contains no real personal details
- **Documents:** `<N>` documents in `data/docs/`, each with an id and metadata (`doc_id`, `title`, `category`, `<effective_date>`)
- **Records:** `data/<records>.sqlite` / `.csv` / `.json` used by the tools
 
### Retrieval settings
| Setting | Value | Why |
|---|---|---|
| Embedding model | `<amazon.titan-embed-text-v2:0>` | |
| Chunk size / overlap | `<800 / 100>` | |
| Search type | `<similarity / mmr>` | |
| k (results) | `<4>` | |
| Metadata filter / display | `<category>` | |
 
Re-running ingest does **not** create duplicates (chunks use deterministic ids).
 
---
 
## 4. Setup (from a fresh clone)
 
**Prerequisites:** Python 3.12, an AWS account with Bedrock model access in `<us-east-1>`, and the AWS CLI.
 
```bash
git clone https://github.com/<org>/p2-<team-name>.git
cd p2-<team-name>
 
python3.12 -m venv .venv
source .venv/bin/activate          # Windows: .venv\Scripts\activate
pip install -r requirements.txt
 
# Use your own named AWS profile — never commit keys
aws configure --profile <profile-name>
cp .env.example .env               # set AWS_PROFILE and AWS_REGION
 
python ingest.py                   # build the Chroma vector store
streamlit run app.py
```
 
### Models & cost
| Purpose | Model id | Region |
|---|---|---|
| Chat | `<model-id>` | `<region>` |
| Embeddings | `<model-id>` | `<region>` |
 
**Estimated cost per full scenario run:** `<$0.0X>`
Budget alerts are set on each member's AWS account.
 
---
 
## 5. Using the App
 
The Streamlit page shows:
- The reply
- Source documents (ids + metadata)
- The graph path taken
- **Approve / Reject** buttons when an action is paused
 
Follow-up messages use conversation memory (LangGraph checkpointer, one thread per conversation).
 
---
 
## 6. Scenarios & Results
 
Full expected vs. actual results: [`scenarios.md`](scenarios.md)
 
| # | Scenario | Expected route → outcome | Actual | Pass |
|---|---|---|---|---|
| 1 | Clean answer from documents | | | |
| 2 | Different route using a tool | | | |
| 3a | Paused action — approved | | | |
| 3b | Paused action — rejected | | | |
| 4 | Tool failure / unanswerable question | | | |
| 5 | Reviewer rejection loops within limit | | | |
| 6 | Follow-up depending on prior message | | | |
 
Saved output of a full run: [`runs/sample_run.md`](runs/sample_run.md)
Log sample: [`logs/sample.log`](logs/sample.log)
 
---
 
## 7. Improvement
 
**Change made:** `<e.g. k from 4 → 6>`
 
| Scenario | Before | After |
|---|---|---|
| 1 | | |
| 2 | | |
| … | | |
 
**Result:** `<one sentence — including if it made things worse>`
 
---
 
## 8. Limitations — Not Ready for Real Customers
 
- `<All actions are simulated; no real system integration>`
- `<Small document set; retrieval not tested at scale>`
- `<No authentication or user roles>`
- `<Classifier can misroute ambiguous requests>`
- `<PII masking covers emails and phone numbers only>`
 
---
 
## 9. Project Structure
 
```
p2-<team-name>/
├── app.py               # Streamlit UI
├── ingest.py            # Load, split, embed, store in Chroma
├── graph/
│   ├── state.py         # Typed shared state
│   ├── nodes.py         # Graph nodes
│   ├── tools.py         # Read-only + simulated side-effect tools
│   └── build.py         # Graph wiring, edges, checkpointer
├── data/
│   ├── docs/            # Business documents
│   └── <records>.sqlite
├── scenarios.md
├── requirements.txt
├── .env.example
└── README.md
```
 
Not committed: `.venv/`, `chroma/`, `logs/*.log` (except sample), `.env`
 
---
 
## 10. Contributions
 
| Member | Area | Merged PRs |
|---|---|---|
| Hodo Abdirizak | `<area>` | `<links>` |
| David Lu | `<area>` | `<links>` |
| Astha Patel | `<area>` | `<links>` |
| Michael Skinner | `<area>` | `<links>` |
 
All work was merged through reviewed pull requests; no direct commits to `main`.
