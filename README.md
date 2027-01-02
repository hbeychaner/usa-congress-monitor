# Congress Tracker

Congress Tracker is a local web application and data toolkit for exploring U.S.
congressional legislation, members, committees, and roll-call votes. Search
bills, read summaries and full text, inspect sponsorships and voting records,
and explore topic clusters, party perspectives, and member relationship graphs
once analytics are built.

---

## Quick start

### 1. Install the prerequisites

- [Git](https://git-scm.com/)
- Python 3.13+ and [uv](https://docs.astral.sh/uv/getting-started/installation/)
- Docker with Compose v2 (Docker Desktop on macOS)
- [Ollama](https://ollama.com/) installed natively on your host machine for
  generating human-readable topic labels. Pull the configured model once:
  ```bash
  ollama pull llama3.1
  ```
- A [Congress.gov API key](https://api.congress.gov/sign-up/) if you plan to
  fetch new records from Congress.gov (browsing already indexed data does not
  require a key).

> **Resource requirements:** Give Docker at least **12 GiB of memory** and keep
> at least **8 GiB of free disk space** on your host. Startup automatically
> checks available memory and disk space before launching containers. The weekly
> topic training needs most of that memory; see
> [how to run with 8 GiB](documentation/guides/configuration-and-deployment.md#running-with-less-memory).

### 2. Set up a fresh checkout

```bash
git clone https://github.com/hbeychaner/usa-congress-monitor.git
cd usa-congress-monitor
uv sync --all-extras
make local
```

`make local` is the one command that starts everything. It creates your local
`.env` file, starts the infrastructure (Elasticsearch, Redis, and RabbitMQ),
creates the local Elasticsearch API key if none exists, verifies that your native
Ollama server and label model are reachable, and starts the web app, API, workers and
the scheduler for every refresh. Committees, members, nominations, amendments and
several other sources come from Congress.gov, so add your `CONGRESS_API_KEY` to `.env` before the first run, or add
it and run `make local` again. `make up` is an alias. Use `make infra` to start
only the infrastructure. The durable job ledger volume is mounted automatically. See the
[SQLite operating boundary](documentation/OPERATIONS_RUNBOOK.md#live-sqlite-operating-boundary)
before inspecting or backing up the job database.

### 3. Open the app

- **Web app:** <http://localhost:5173>
- **API documentation (OpenAPI):** <http://localhost:8000/docs>

All backend endpoints live under `/api/v1`.

---

## Using the app

- **Bills & Search:** Find legislation by keyword, and filter it by Congress,
  chamber, type, subject, policy area, sponsor, party, committee, topic, date of
  introduction, recorded votes, or whether it became law. Chart the results, for
  example by Congress and party, or download all of them. Open any bill to read its summaries, actions, sponsors,
  related bills, and full text.
- **Members & States:** Browse members by state, chamber, or party and review
  their legislative sponsorship and voting history. See who voted, sponsored and
  worked on topics most like them, down to the single votes and bills.
- **Topics, Parties & Graph:** Explore BERTopic subject clusters, party
  framing comparisons, and member collaboration/voting networks. If an analysis
  view shows a "Not Built" banner, run the corresponding analytics build from
  the CLI or Admin page.
- **Admin:** Monitor background ingestion and indexing jobs and trigger
  rebuilds.

### Loading data into a fresh installation

A fresh installation starts with an empty search index. `make local` runs the web app,
the API, one worker that fetches and indexes, one analytics worker, one backup worker,
and the scheduler. From then on:

| Loads by itself | You start it |
|---|---|
| The current Congress: bills, summaries, text and votes from bulk files; other records from the Congress.gov API | Bills, text and votes of earlier Congresses |
| Topics, member graph and party perspectives, every Sunday | An earlier analytics build |
| | Weekly backups, which need a [destination](documentation/OPERATIONS_RUNBOOK.md#weekly-backups) |

To load earlier Congresses:
1. Follow the [ingestion guide](documentation/guides/ingestion.md) and prefer
   bulk GovInfo ZIP packages (`scripts/queue_govinfo_bulk.py`) and Voteview CSVs
   (`scripts/ingest_votes.py`) for full Congress backfills, using the
   Congress.gov API for bounded date windows or non-bulk resources.
   Recurring ZIP refreshes index only the bills that changed since the last one,
   and bills supplied by both sources keep one combined entry per fact.
2. Review the [worker profiles and capacity requirements](documentation/guides/configuration-and-deployment.md#managed-stack-compose)
   before running the optional `acquisition` workers, which `make local` does not
   start.

> **Notes on legislative data:**
> - Bill pages show how much detail has been fetched (`complete`, `partial`, or
>   `unknown`). A bill can be searchable by title and summary even before its
>   full text or all related sub-collections are downloaded.
> - On a bill's **Text** tab, *"Enacted public law text"* or *"Enacted private
>   law text"* indicates verified statute text rather than an earlier bill
>   draft. Linked source PDFs remain available alongside indexed text.

---

## Everyday commands

Run these commands from the repository root:

```bash
make stack-status                         # Show running Docker containers
curl --fail http://127.0.0.1:8000/ready   # Verify API and Elasticsearch readiness
make status                               # Print indexed document counts and job summary
make worker-monitor                       # Show active ingestion progress
make stack-logs                           # Follow container logs (Ctrl+C to exit)
make down                                 # Stop containers while preserving data volumes
make local                                # Start everything (alias: make up)
```

The stack refreshes everything on a schedule: bills from GovInfo and votes from
Voteview every day, other records from Congress.gov every day or every week, and
topics, the member graph and party perspectives every Sunday. The Admin page
(`/admin/ingest`) shows the age of each source; the
[refresh table](documentation/guides/ingestion.md#what-refreshes-when-and-from-where)
lists what runs when. The first bill refresh processes the whole current Congress and can take
several hours. For the few bills GovInfo does not publish, fetch them from
Congress.gov while the stack is running:

```bash
make repair-bills CONGRESS=119 BILLS="hr1 s2"   # Omit BILLS for all missing or outdated bills
```

For frontend dependency changes, run `npm run audit`, `npm run contracts:check`,
`npm test`, and `npm run build` from `frontend/app`; the audit gate is
`npm audit --audit-level=low`.

The manual `API contracts` workflow also runs release smoke: it builds the
production backend, worker, and frontend images, then checks isolated startup
and broker delivery for every job kind, including analytics cleanup, plus
prefork worker registration. The container worker explicitly permits its
root-run release environment while ignoring only Celery's specific
superuser-privileges warning.

See the [refresh policy](documentation/guides/ingestion.md#scope-and-item-fetch-policy)
and [supported operational entry points](documentation/guides/configuration-and-deployment.md#supported-operational-entry-points)
for data collection, analytics training, and maintenance commands.

If startup refuses to launch due to resource limits, run `make stack-capacity`
and see the [configuration guide](documentation/guides/configuration-and-deployment.md).
For troubleshooting failed jobs, restarts, or backups, consult the
[operations runbook](documentation/OPERATIONS_RUNBOOK.md) and the
[analytics retention policy](documentation/guides/analytics.md#6-rebuilds-retention-and-operational-checks).

---

## Learn more

- [Documentation home](documentation/README.md) and
  [published wiki](https://github.com/hbeychaner/usa-congress-monitor/wiki)
- [Architecture overview](documentation/architecture.md) and
  [visual diagrams](documentation/reference/visuals.md)
- [Configuration and deployment](documentation/guides/configuration-and-deployment.md)
  (including [testing and contracts](documentation/guides/configuration-and-deployment.md#testing-and-contracts))
- [Data collection and replay](documentation/guides/ingestion.md)
- [Analytics guide](documentation/guides/analytics.md)
- [Roadmap](https://github.com/hbeychaner/usa-congress-monitor/issues/54): planned work and
  its order
- [Changelog](CHANGELOG.md)
- [Security policy](.github/SECURITY.md)
