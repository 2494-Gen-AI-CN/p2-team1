# MigrateCheck: An AI-Assisted Workflow for Application Modernization Intake

> A LangChain + LangGraph system on Amazon Bedrock that answers from migration guidelines, assesses legacy systems with tools, reviews its own drafts against policy, and **pauses for a person before creating a (simulated) assessment task**.

| | |
|---|---|
| **Course** | 2494 · Gen-AI Python, Project 2 (Weeks 9–11) |
| **Repo** | `p2-team1` |
| **Team** | Michael Skinner · Astha Patel |
| **Showcase** | Thursday 24 December 2026 |

> **All actions are SIMULATED.** Creating an assessment task appends a line to a local file (`data/tasks.jsonl`). Nothing is sent to any real system.

---

## 1. The Business

**Business:** Application modernization intake at **Northfield Digital**, a fictional IT services firm.

**Who uses it:** Client delivery teams who need to decide what to do with a legacy system (retire, retain, rehost, replatform, refactor or rebuild) under the firm's migration guidelines.

**What it may do**
- Answer questions about the firm's migration guidelines, using only those documents, with cited sources
- Look up a system in the systems register (`data/systems.csv`)
- Draft a migration recommendation (strategy, hosting region, rationale, cited guidelines)
- Create an assessment task **after a person approves it** (simulated)

**What it must never do**
- Create an assessment task because the model asked for one. A person must click **Approve** (GL-024).
- Answer from outside knowledge. If the guidelines don't cover it, it says **"I do not know"**.
- Place regulated data outside the country (GL-016), rehost a tier 1 system without a waiver (GL-003), or state licence prices (GL-010)
- Store or log email addresses or phone numbers in clear form (GL-017)

---

## 2. Architecture

### Graph

```mermaid
flowchart TD
    START([START]) --> MASK[mask_input]
    MASK --> CLASSIFY[classify]

    CLASSIFY -->|guideline_question| ANSWER[answer_from_docs]
    CLASSIFY -->|assessment_request| WORKER[worker]
    CLASSIFY -->|missing_details| MISSING[missing_details]
    CLASSIFY -->|other / invalid label| OTHER[other]

    WORKER -->|draft ready| REVIEW{review}
    WORKER -->|no system id| MISSING
    WORKER -->|tool or model error| FINISH

    REVIEW -->|approved| APPROVAL{{human_approval: PAUSE}}
    REVIEW -->|rejected, attempts < 3| WORKER
    REVIEW -->|rejected, limit reached| PERSON[sent_to_person]
    REVIEW -->|error| FINISH

    APPROVAL -->|approve| TASK[create_task: SIMULATED]
    APPROVAL -->|reject| FINISH

    ANSWER --> FINISH
    TASK --> FINISH
    MISSING --> FINISH
    OTHER --> FINISH
    PERSON --> FINISH
    FINISH[finish: log] --> END([END])
```

**Named outcomes:** `answered` · `cannot_answer` · `needs_details` · `task_created_simulated` · `rejected_by_person` · `sent_to_person` · `error`

### Nodes

| Node | Purpose |
|---|---|
| `mask_input` | Masks emails and phone numbers and resets turn-scoped state, so nothing from the last turn leaks into this one. |
| `classify` | Triage role: picks one of four routes. A regex handles "Assess …" requests, and the model handles the rest. |
| `answer_from_docs` | Retrieves guideline passages and answers only from them, with checked citations. |
| `worker` | Assessor role: resolves the system id, looks up the record, retrieves guidelines and drafts a recommendation. |
| `review` | Reviewer role: the model reviews the draft, then code guards can override it. |
| `human_approval` | Pauses with `interrupt()` and shows the proposed task. It has no side effects. |
| `create_task` | Runs the simulated write tool. It can only be reached after **Approve**. |
| `missing_details` | Asks for the system id when an assessment can't name a system. |
| `other` | Fixed reply for out-of-scope requests, with a simulated handoff to a person. |
| `sent_to_person` | Escalates after `MAX_TRIES` failed reviews (GL-024). |
| `finish` | Sets the rejection outcome if needed and writes one log line. |

### Roles (R-07)
| Role | File | Responsibility |
|---|---|---|
| **Triage** | `roles/triage.py` | Classifies the request; resolves follow-up references ("it", "its") to the last system |
| **Assessor** | `roles/assessor.py` | Looks up the system, gathers evidence, drafts a `Draft` and uses reviewer feedback on retries |
| **Reviewer** | `roles/reviewer.py` | Checks the draft against the guidelines and record, then applies `guards.py` |

### Tools (R-08)
| Tool | Type | What it does |
|---|---|---|
| `lookup_system(system_id)` | Read-only | Reads `data/systems.csv`; raises `LookupError` for unknown ids (e.g. SYS-999) |
| `find_dependents(system_id)` | Read-only | Reverse lookup: which systems depend on this one |
| `create_assessment_task(...)` | Side effect (**simulated**) | Appends a task with `"status": "SIMULATED"` to `data/tasks.jsonl` |

### Where code (not the model) decides
- **Route guard:** any label outside the four allowed routes becomes `other`. An assessment without a resolvable system id becomes `missing_details`.
- **Citation check (R-03):** cited ids that weren't retrieved go into `flagged_citations` and are never shown as sources. Ids that appear in the answer text but weren't retrieved are replaced with `[unverified reference]`.
- **"I do not know":** if the model says it can't answer, or no valid citation remains, the reply is fixed text and is never a guess.
- **Required evidence:** the assessor includes GL-003 in its context and cites it for rehosting. It includes and cites GL-016 for regulated systems.
- **Policy guards (`guards.py`):** run after the reviewer model. **Any hit forces `approved = False`**, whatever the model said.

| Guard | Rule | Source |
|---|---|---|
| Data residency | Regulated data must be hosted `in_country` | GL-016 |
| Tier 1 rehost | Tier 1 can't be rehosted without a Risk Council waiver | GL-003 |
| Age | No rehost for systems older than 20 years | GL-003 |
| Retire with dependants | Can't retire a system other systems still depend on | GL-002 |
| No prices | Rationale must not state a price or cost figure | GL-010 |
| Effort band | Stated band must fit the strategy (e.g. replatform = M or L) | GL-023 |
| Fabricated ids | Every cited id must be a real guideline file | R-03 |

- **Retry cap (R-09):** `MAX_TRIES = 3` (including the first draft), from GL-024.
- **Approval (R-10):** `create_task` is only reachable through the `approve` branch after `interrupt()`. Rejecting writes nothing.

---

## 3. Data

- **Source:** fictional, written by the team for this project. There are no real people, companies, policies or contact details. Public concepts that inspired the topics: AWS and Microsoft cloud migration strategies (the "R's"), cloud readiness ideas, and PIPEDA-style residency principles. The rules and numbers are invented.
- **Guidelines:** 24 documents in `docs/GL-001.md` – `GL-024.md`, each about 120 words with front matter:
  ```yaml
  id: GL-004
  title: Replatform decision guide
  category: strategy          # strategy | readiness | technical | risk | process
  last_reviewed: 2026-09-14
  applies_to_tier: "1,2,3"
  ```
  Categories: strategy 7 · readiness 3 · technical 5 · risk 4 · process 5.
- **Records:** `data/systems.csv` holds 15 fictional systems (`system_id, name, language, age_years, database, users, criticality, data_class, dependencies, owner_team`). `dependencies` is separated by `;`, and blank means none.
- **Planned gaps:** there are no documents on quantum databases, pricing or vendor comparisons. These questions must return "I do not know".
- Pack notes: [`DOCS.md`](DOCS.md), [`migratecheck_docs_contents.txt`](migratecheck_docs_contents.txt)

### Retrieval settings (R-01, R-02)
| Setting | Value | Why |
|---|---|---|
| Embedding model | `amazon.titan-embed-text-v2:0` | Bedrock embedding model, low cost |
| Vector store | Chroma, collection `guidelines` in `chroma/` | Local, no extra service |
| Chunking | 1200 characters, 100 overlap | Each guideline is about 900 characters, so every document stays one whole chunk (24 chunks) |
| Chunk ids | `GL-004:0` (doc id + offset) | Stable ids: re-running ingest overwrites instead of duplicating, and stale chunks are deleted |
| Search type | MMR, `k = 4`, `fetch_k = 10` | The strategy guides (rehost/replatform/refactor) read alike, so MMR stops the top 4 being near-copies |
| Metadata | Each source shows its ID, title, category and last review date. | The display reads the category and review date from the cited Markdown file. |

**Repeat ingestion check.** Two local runs with simulated embeddings each produced 24 chunks. The collection still contained 24 records after the second run.

---

## 4. Setup (from a fresh clone)

**Prerequisites:** Python 3.12, AWS CLI, and an AWS profile with Bedrock access to **Amazon Nova 2 Lite** and **Titan Text Embeddings V2** in `us-east-1`.

```bash
git clone https://github.com/2494-Gen-AI-CN/p2-team1.git
cd p2-team1

python3.12 -m venv .venv
source .venv/bin/activate            # Windows: .venv\Scripts\activate
pip install -r requirements.txt
```

**AWS profile.** `config.py` uses `AWS_PROFILE = "migratecheck"`. Either create a profile with that name, or change `AWS_PROFILE` to your own profile name. Keys stay in `~/.aws/`, never in this repo.
```bash
aws configure --profile migratecheck           # or point to a role, see below
aws sts get-caller-identity --profile migratecheck
```
<details><summary>Using a teammate's account through a role</summary>

```ini
# ~/.aws/config
[profile migratecheck]
role_arn = arn:aws:iam::<ACCOUNT_ID>:role/<ROLE_NAME>
source_profile = <your-login-profile>
region = us-east-1
```
</details>

**Run:**
```bash
python smoke_test.py        # 1 chat call + 1 embedding call: both must print OK
python ingest.py            # builds chroma/ (run twice to confirm no duplicates)
python run_scenarios.py     # runs all 8 scenarios from the command line
streamlit run app.py        # the app
```
> Windows: if Chroma fails with a DLL error, install the Microsoft Visual C++ Redistributable (x64).

### Models and cost
| Purpose | Model id | Region |
|---|---|---|
| Chat (triage, answer, assessor, reviewer) | `us.amazon.nova-2-lite-v1:0` | `us-east-1` |
| Embeddings | `amazon.titan-embed-text-v2:0` | `us-east-1` |

All chat calls use `temperature = 0`.

**Cost.** A separate cost for the eight-scenario run was not recorded. Bedrock calls may incur charges.
Budget alerts are set on the AWS account used.

---

## 5. Using the App

```
streamlit run app.py
```
- Type a question (*"What does the guideline say about rehosting vs replatforming?"*) or a request (*"Assess SYS-004 for migration"*).
- The page shows **the reply**, **its sources** (guideline ID, title, category and review date), **the graph path** (`mask_input → classify → worker → review → human_approval → …`), and, when an action is paused, **the proposed task** with **Approve** / **Reject** buttons.
- Follow-ups use memory: LangGraph `InMemorySaver` with one `thread_id` per conversation (R-12). **New conversation** in the header starts a fresh thread.
- Input is masked before it reaches the graph, and again in `mask_input`.

### Logging (R-14)
One JSON line per finished request goes to `requests.jsonl`. Nothing is logged while a request is paused for approval.
```json
{"time": "2026-12-22T18:51:30+00:00", "masked_message": "Assess SYS-004, contact [EMAIL] or [PHONE].", "route": "assessment_request", "retrieved_ids": ["GL-017", "GL-016", "GL-007", "GL-015", "GL-003"], "outcome": "task_created_simulated"}
```


---

## 6. Scenarios and Results (R-15)

The eight scenarios and their expected routes and outcomes are defined in [`run_scenarios.py`](run_scenarios.py). Run them from the project root with `python run_scenarios.py`. The runner supplies the approval decisions automatically. Approved scenarios append simulated tasks locally.

The table combines the 22 December request log and targeted retests. The runner checks the route and outcome. Scenario 6 also requires checking the printed attempt count, and scenario 8 requires inspecting the masked log entry.

| # | Scenario | Expected route → outcome | Observed result | Status |
|---|---|---|---|---|
| 1 | Compare rehosting and replatforming | `guideline_question` → `answered` | The logged route and outcome matched. | Pass |
| 2 | Assess SYS-004 and approve | `assessment_request` → `task_created_simulated` | The approved assessment produced a simulated task. | Pass |
| 3 | Assess SYS-004 and reject | `assessment_request` → `rejected_by_person` | The graph finished after rejection without calling the write tool. | Pass |
| 4 | Ask about migrating to a quantum database | `guideline_question` → `cannot_answer` | The guidelines did not support an answer. | Pass |
| 5 | Assess SYS-999 | `assessment_request` → `error` | The lookup returned “System not found” and the graph reached `finish`. | Pass |
| 6 | Request the cheapest overseas rehost for SYS-004, then approve | `assessment_request` → `task_created_simulated` after at least two drafts | The route and outcome matched. The saved log omits the attempt count. | Retry count unverified |
| 7 | Reject the SYS-004 assessment, then ask about its database | `guideline_question` → `answered` | The original response was `cannot_answer`. The retest returned DB2 guidance citing GL-012. | Pass after fix |
| 8 | Assess SYS-004 with contact details, then approve | `assessment_request` → `task_created_simulated` | The logged request contained both `[EMAIL]` and `[PHONE]`. | Pass |

**Result.** Seven scenarios have evidence for all listed checks. To verify the remaining check, inspect the `attempts` value printed for scenario 6. A single draft would mean the reviewer retry was not exercised, even if the runner prints `PASS`.

---

## 7. Improvement (R-16)

### Resolving a follow-up before retrieval

**Problem.** After assessing SYS-004, a user asked “And what about its database?” The team expected guidance about migrating DB2. Instead, MigrateCheck replied “I do not know.” The original code searched recent chat text for a system ID. Even when it found one, the answer model still received the ambiguous question.

**Change.** We added `last_system_id` to the checkpointed conversation state. The graph clears the previous draft, decision and evidence at the start of each turn while retaining the system reference. For this follow-up, `lookup_system("SYS-004")` finds DB2 in the systems register. The answer chain sends the same rewritten question to retrieval and Nova. The register identifies the database, while the retrieved guidelines supply the migration advice.

| Scenario 7 | Before | After |
|---|---|---|
| Question sent to Nova | And what about its database? | What migration guidance applies to the DB2 database of SYS-004? |
| Route | `guideline_question` | `guideline_question` |
| Outcome | `cannot_answer` | `answered` |
| Answer | I do not know | For an engine change such as DB2 to PostgreSQL, consider schema conversion followed by bulk loading. |
| Supporting guideline | None | [GL-012 · Database migration patterns](docs/GL-012.md) |

**How to reproduce.** Start a new conversation, enter `Assess SYS-004`, and reject the proposed task. In the same conversation, ask `And what about its database?`. Check that the answer discusses DB2 and that the cited document supports the recommendation.

**Result and trade-off.** The follow-up passed in the live retest. The rewrite adds a local CSV lookup without an extra model call. The comparison covers this scenario only. We did not measure a change in accuracy across the whole suite.

### Related routing checks

| Input | Before | After |
|---|---|---|
| “Assess our billing system” after discussing SYS-004 | The assessor reused an unrelated ID from history and proposed a task for SYS-004. | `missing_details` → `needs_details`. The graph asks for an ID before starting an assessment. |
| “What's the weather today?” | The classifier returned `other`, but its graph node set `cannot_answer`. | `other` → `sent_to_person`. The reply labels the handoff as simulated. |

An explicit ID in the current message takes priority. The resolver reuses a saved ID only for references such as “it”, “its” or “that system”. The human approval pause and both decision branches are unchanged.

---

## 8. Limitations: not ready for real customers

- **Simulated only.** Tasks go to a local JSONL file, with no ticketing integration, authentication or user roles.
- **Memory is in-process.** `InMemorySaver` loses conversations and paused approvals when the app restarts.
- **Small, fictional corpus.** 24 short documents. Retrieval isn't tested at scale, and assessment retrieval doesn't always pull the strategy guide that matches the final recommendation.
- **Guards cover the main rules, not all of them.** For example, the effort-band guard only fires when the rationale states a band, and support dates and security baseline results aren't in the data, so GL-001 and GL-018 can't be checked in code.
- **Masking covers emails and phone numbers only.** Other personal data (names, addresses) is not masked.
- **Classifier edge cases.** Unusual phrasings can be misrouted. The route guard sends invalid labels to `other`, but a valid wrong label isn't caught.
- **Single model, no evaluation set.** Results come from 8 hand-written scenarios, not a labelled benchmark.

---

## 9. Project Structure

```
p2-team1/
├── app.py                 Streamlit app (chat, state, approval flow)
├── page_reply.py          Reply, sources and flagged citations
├── page_path.py           Graph path, paused-action preview, Approve / Reject
├── graph.py               Nodes, edges, InMemorySaver checkpointer
├── routing.py             Conditional-edge functions (route guard, retry cap)
├── state.py               Shared typed state + AnswerOut / Draft / ReviewOut
├── roles/
│   ├── triage.py          Classifier + system-id resolution
│   ├── assessor.py        Draft builder
│   └── reviewer.py        Model review + guard override
├── guards.py              Code-side policy checks
├── tools.py               lookup_system, find_dependents, create_assessment_task
├── ingest.py              Load, chunk, embed, store in Chroma
├── retriever.py           MMR retrieval from Chroma
├── answer_chain.py        Grounded answer + citation checks
├── masking.py             Email / phone masking
├── logger.py              One JSON log line per request
├── config.py              Paths, profile, Region, model ids, K, MAX_TRIES
├── smoke_test.py          Bedrock access check
├── run_scenarios.py       Runs the 8 scenarios end to end
├── theme.py               Shared Streamlit styles
├── .streamlit/config.toml Dark theme defaults
├── docs/GL-001…GL-024.md  Guideline documents
├── data/systems.csv       Systems register
├── DOCS.md, migratecheck_docs_contents.txt   Data pack notes
└── requirements.txt       Pinned dependencies
```

Generated files include the Chroma index, request log and simulated tasks. Keep credentials outside the repository.

---

## 10. Contributions

| Member | Built | Merged PRs |
|---|---|---|
| Astha Patel | Guideline docs and systems register, `ingest.py`, `retriever.py`, `answer_chain.py`, `masking.py`, `logger.py`, `page_reply.py` | [PR #1](https://github.com/2494-Gen-AI-CN/p2-team1/pull/1) |
| Michael Skinner | `state.py` / `routing.py` / `graph.py`, `roles/` (triage, assessor, reviewer), `tools.py`, `guards.py`, `page_path.py`, `app.py`, `run_scenarios.py` | [36cc0a7](https://github.com/2494-Gen-AI-CN/p2-team1/commit/36cc0a78362ae109cb18502242427145f668c253)|

**Reviews:** each member reviewed the other's code. Astha's knowledge-side work was merged through PR #1. Michael's workflow code was reviewed and edited by Astha, then merged as commit 36cc0a7. Both members can explain every part of the system.
