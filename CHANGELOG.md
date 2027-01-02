# Changelog

## Unreleased

### Added

- Relationships appear where people already are. Topic pages rank the sponsors, supporters
  and amenders of their bills, bill pages show who offered amendments, and member pages show
  the closest members by votes, sponsorship and topics with the evidence for each. Every
  count opens the bills, roll calls or amendments behind it. Missing data is named, not shown
  as zero. `/api/v1/members/{id}/ties/{other}` gives the records behind two members (#30).
- Chart any bill search by year, Congress, chamber, type, party, policy area, committee, topic
  or topic group, and divide it further by a second one. The chart is part of the page address,
  so it can be shared. Every number is also in a table and links to its bills. Notes say
  what is left out, which periods are incomplete, and that bills from before 1989 have almost no
  full text to search. `/api/v1/bills/chart` gives the same numbers (#39).
- Download all bills of a search as CSV or JSON Lines from the Bills page, or with
  `/api/v1/bills/export`. Files say what was searched and how old the data was, and end with
  a line that shows they are complete (#40).
- `/api/v1/bills/scan` reads every bill of a search, beyond the 10,000 that pages can reach.
  All parts come from one state of the index, so nothing is missed or repeated while data is
  being loaded (#37).
- "Narrow these results" on the Bills page shows how the results divide by Congress, chamber,
  type, party, policy area, committee, topic and topic group. Choosing a value sets the
  filter and returns exactly the number shown. `/api/v1/bills/counts` gives the same counts
  (#34).
- Words in quotes are searched as a phrase: bills must contain exactly those words together
  and in that order, and near matches are not added. Capital letters and punctuation make no
  difference. Quotes can be combined with other words and filters. An existing index needs the
  new field `full_text.exact` and one update of the bills with text; see the
  [runbook](documentation/OPERATIONS_RUNBOOK.md#add-a-sub-field-to-an-existing-index) (#123).
- Start with a search on the home page. Results appear there, with a link to all results
  and filters. Without a search, the page shows the latest bill activity and votes, the age
  of the data and questions that open real results. `/api/v1/votes/recent` lists the newest
  roll-call votes of both chambers (#46).
- Back up the search indexes, raw source files, topic models, official PDFs and job
  history every Monday. Each backup goes to a new folder, every stored file is compared
  by SHA-256, and a sample of each index is restored and compared. The last 4 weekly and
  6 monthly backups are kept; backups made by hand are never deleted. The Admin page shows
  the last verified backup and warns when one is late or failed. Turn it on with
  `BACKUP_REMOTE` and `DISABLED_SCHEDULES` (#79).
- Fetch the abstract, sender and committee of older House and Senate communications, one
  Congress at a time while the worker is idle (`older-details` schedule) (#81).
- The same schedule fetches the sponsor, actions, subjects and summaries of 26,694 bills
  of the 94th and 95th Congress (1975 to 1978), which were known only from a list. They
  were missing from every search and analysis by sponsor or subject (#24).
- It also fetches the committees and subjects that most bills of 1973 to 2002 lack. Earlier
  imports had stored only a count and a link, and marked the bills as complete. Each bill
  now records which of these details were received, so a bill without subjects at the source
  is told apart from one that was never asked for, also in the coverage report. Bills
  fetched from the Congress.gov API now keep their subcommittees (#101).
- Store the cosponsors and actions of amendments since 2003, read from the official bill
  files. Amendments can now be found by cosponsor, and the daily refresh keeps both up to
  date. Until now only a count and a link were stored. `scripts/load_amendment_details.py`
  reads the files already downloaded (#104).
- Fetch the actions and cosponsors of amendments from 1981 to 2002 from the Congress.gov
  API, after the bills in the `older-details` schedule. GovInfo has no bill files for
  those years. About a hundred later amendments that no bill file holds are included (#104).
- Filter bills by sponsor, the sponsor's party, committee, policy area, topic, topic group,
  date of introduction and whether they became law, and sort them by best match, introduction,
  latest action or update. The Bills page and the cross-type search share these filters and
  return the same bills in the same order. `/search` also has pages and a total per type.
  Member, committee and topic pages link to a search of their bills (#33).
- Report how complete the stored records are, for every index and Congress. The Admin page
  and `scripts/report_coverage.py` separate fields that are present, empty at the source,
  missing, and never checked. The system status now lists every index (#23).
- Ask who sponsored, voted for or amended a list of bills, a topic, a topic group or a
  subject (`/api/v1/relationships`), with filters for Congress, dates, chamber and party.
  Every count opens the records behind it (#29).
- Record what each roll call decided: final passage, an amendment, procedure, a nomination,
  or something else. Only final passage counts as support for a bill. Senate votes that
  Voteview labels just "On the Motion" are identified from the bill's own actions, and stay
  "unclear" when no action names them. The bipartisan measure in the topic analysis now
  uses the same rule (#26).
- `BACKEND_PORT` changes the port of the local API, for computers where another program
  uses 8000.
- `scripts/load_bill_text.py` loads the text of bills that GovInfo's bulk files do not
  cover, mainly 2003 to 2012, from its public pages (#80).
- `scripts/backups.py` lists, creates, verifies, downloads and restores backups (#79).

### Changed

- Filters no longer decide whether a bill search adds near matches: only the text does.
  A narrow filter on a common word now returns exact matches only (#34).
- `AGENTS.md` describes the search index as it is: which fields hold original words, which hold
  base forms, and what was tried for quoted phrases (#123).
- The bar lists on Topics, Parties and member pages put labels above the bars on phones, so
  long names are readable. Their labels are links or buttons that work by keyboard. The
  States page lists every state beside the map, and Topics can be limited to a subject group
  without the chart. State pages stack House and Senate on phones (#45).
- The graph page fits phones. One finger scrolls the page over the graph, and two move or zoom
  it. A list below the graph has every connection, for use by keyboard and screen reader (#42).
- On phones, each row of a table is a block of labelled values, so titles are readable without
  scrolling sideways. The filters of Bills and Members fold behind a button that shows how
  many are active and names them (#44).
- The header is 56 px high at every width; on phones it took up to 186 px. Small screens have
  a menu button, Search comes first, Admin is set apart, and the current section is marked on
  detail pages too. The server status appears only when there is a problem (#43).
- Topics and party word clouds use one stop word list: spaCy's defaults plus the legislative
  and drafting words. Topics no longer pick words such as "subsection", and "fire", "system"
  and "interest" can appear again. Published topics change when they are next trained. Search
  keeps all of these words (#111).
- `/bills/recent` and `/search` reject unknown parameters and bill types instead of ignoring
  them or finding nothing, because a misspelled filter returned unfiltered results (#33).
- The ingestion guide starts with the table of every source and its schedule, the README
  says what loads by itself after `make local`, and both point to the roadmap issue (#25).
- Fetch details of the weekly Congress.gov lists only for new and changed records, plus a
  quarter of the others, so that every record is checked within four weeks
  (`DETAIL_RECHECK_WEEKS`). Every record of the current Congress was fetched each week,
  about 21,000 requests. The first run of each list still fetches everything once (#62).

- Store fetched records before fetching more. On the local worker, long fetch jobs kept
  results waiting for hours, and the next run fetched them again. A fetch job now waits
  while its source has unfinished index jobs or more than 25 are pending
  (`INGEST_MAX_PENDING_INDEX_JOBS`) (#62).

- Follow the hourly allowance that Congress.gov states instead of a fixed 4,800 requests.
  All workers now use the same rate, so a faster job no longer holds back the others.
  `INGEST_RATE_LIMIT_PER_HOUR` still sets a fixed limit; `INGEST_RATE_LIMIT_SHARE`
  (default 0.8) sets the share of the allowance to use (#62).

### Fixed

- State pages no longer list members in the Congress that began as they left. Ohio, for
  example, showed a senator for the 119th Congress whose term had ended before it. State
  and graph pages and the full ingest take the current Congress from the date, so the
  120th appears on January 3, 2027 (#125).
- Struck-out passages in bills of 1993 and 1994 are searchable. GovInfo prints them with a
  hyphen before every letter, so each letter had become a word. The backticks that GovInfo
  prints as opening quotes no longer break phrases. `scripts/remove_print_marks.py` updates
  bills stored earlier without changing their published text (#112).
- Member search requires every word of the search to fit the member, so an exact phrase or the
  name of a bill no longer lists dozens of unrelated members. Six of the nine fields it used
  were not indexed: "TX" and "New York" now find the members of those states. Initials,
  titles such as "Senator", misspellings and nicknames still work (#113).
- Date and order a member's bills by their latest action. They used the day Congress.gov
  last edited the record, because the field they asked for was empty on every bill. The
  index definition no longer declares 25 fields that nothing ever filled, and a test
  compares what reads ask for with what indexing stores (#102).
- Write long bill texts in requests of at most 10 MB. Loading the text of a whole Congress
  could stop with a timeout, because one request held up to 100 MB (#80).
- Load topics and a topic's bills faster, by reading only the fields that are used (#29).
- Store the published text of bills that were first fetched before they had one. The
  blank text stored then was never replaced (#80).
- Find amendments by sponsor again, and for the first time by the bill they change. Each
  weekly list refresh erased the searchable sponsor of every amendment it listed, and the
  changed bill was stored but never searchable. `scripts/repair_amendment_links.py`
  restores both from the stored records (#95).
- Allow background jobs 120 seconds for a search request (`ES_WORKER_TIMEOUT_SECONDS`).
  Writing very long bill texts stopped after 10 seconds when the computer was busy (#80).
- Replace bill texts from the API when a later version is published. Their version is now
  read from the printed heading, and `scripts/load_bill_text.py` also loads later
  versions of texts already stored (#80).
- Rank bill searches properly. Search now also covers summaries and short titles, finds
  citations such as "H.R. 3590", and puts title matches before matches in the text. The
  expected bill is in the first 10 results for 55 of 58 fixed searches; before, 20 of 53. The
  Bills page uses the same search, best match first (#82).
- Make the whole text of long bills searchable. Only the first 200,000 characters were.
  `scripts/refresh_long_lemmas.py` updates bills stored earlier (#82).
- Update the development tool `js-yaml` to 4.3.3, which fixes GHSA-2xrw-5p2q-h55j.

## 0.2.0 (2026-12-28)

First tagged release.

### Changed

- Publish the local Redis on port 6390 instead of 6379, which other local projects often
  use; `REDIS_PORT` changes it. Run `make restart` once after updating. Host processes
  use the same default (#22).

- Run every refresh by default instead of the bill refresh alone. `make local` now
  also refreshes votes, all Congress.gov sources, topics, the member graph and party
  perspectives, and trims logs. `DISABLED_SCHEDULES` replaces
  `CELERY_BILL_REFRESH_ONLY`; only `retention-maintenance` is off by default, also for
  deployments that do not set the variable (#22).

- Give each daily Congress.gov source its own job, spread the weekly lists over the
  nights of the week, and rebuild analytics in order on Sundays. Scheduled jobs resume
  after an interruption on the local stack as well (#22).

- Give the analytics worker 5 GB, measured on a full topic training. The complete local
  stack now needs 12 GB of Docker memory; the configuration guide explains how to run it
  with 8 GB (#22).

- Start the analytics worker with the local stack. The startup check now compares
  measured normal memory use plus the largest single peak with Docker's memory (#22).

- Raise the local scheduler's memory limit from 96 MB to 128 MB; it reached the old
  limit while starting (#22).

- Keep downloaded archives during retention unless `RETENTION_DELETE_ARCHIVES=true`
  (#22).

- Refresh bills from GovInfo bulk ZIPs by default. The scheduler that
  `make local` starts ran a daily per-bill Congress.gov refresh, which had hidden
  the existing GovInfo schedule since `CELERY_BILL_REFRESH_ONLY` was introduced.
  It now selects its entries from the full schedule: the GovInfo refresh at 10:00
  UTC, recovery of interrupted jobs, and release of finished Redis streams. The
  operations worker reads the bulk queue as well. Daily and coverage-gap
  Congress.gov jobs no longer request bills in any deployment (#21).

- Index ZIPs in parts of at most 500 bills (`GOVINFO_INDEX_BATCH_RECORDS`), each
  with its own archive and index job. Memory no longer grows with the ZIP, index
  jobs read the archive instead of a second copy in Redis (about 420 MB for a full
  Congress), and an interrupted refresh repeats only its unfinished parts. Index jobs larger
  than `INDEX_SHARED_RECORDS_MAX` run alone, so one task cannot collect hours of
  work (#21).

### Added

- Show every data source on the Admin page with its last complete refresh, its age and
  whether it is overdue (`GET /api/v1/admin/source-freshness`) (#22).

- Record vote refreshes as jobs, with retries and recovery (#22).

- Follow both the outgoing and the new Congress for 90 days from January 3, without
  failing on files that are not published yet (#22).

- Add `make repair-bills CONGRESS=119 [BILLS="hr1 s2"]` to fetch bills from
  Congress.gov when the GovInfo files lack them. Bill details are saved even when
  the text download fails, and a named bill that could not be saved fails the job
  (#21).

- Add `--refresh` to `scripts/queue_govinfo_bulk.py` to reprocess an earlier
  Congress in the same way as the daily refresh (#21).

### Fixed

- Read long Congress.gov lists completely. Their order changes between pages, so one pass
  skipped records: 30% of Senate communications and smaller shares elsewhere. Lists are
  now read per Congress and repeated with other page sizes until the stated total is
  reached. Jobs report what is still missing and fail above `INGEST_MAX_FAILED_SHARE`
  (#68).

- Ignore Finder's `.DS_Store` files when old topic models are cleaned up; they stopped the
  cleanup (#22).

- Store every record once. List entries and detailed records of amendments, reports,
  hearings, treaties, meetings, prints, committees and members had different ids, and some
  ids changed on every refresh, so most were stored twice or more. Each resource now has
  one id form built from its Congress, type, number and similar fixed values (#66).

- Store each part and errata edition of a committee report, and the title, date, committees and
  bills of every report. Only the first part was read (#66).

- Combine all sections of a day in the bound Congressional Record; only the first was
  kept (#66).

- Lint `cdm/models` and include its new files in commits. The ignore rule for trained models
  also covered this package (#66).

- Find members by chamber again. The filter on the members page matched nobody, and
  member summaries missed most members (#66).

- Keep communications of different types apart. Each type is numbered from 1, but the id
  left the type out, so an executive communication and a petition with the same number
  replaced each other. Ids now read `senate_communications:118:Senate:ec:552`. A
  communication without a Congress, type or number is rejected (#64).

- Fail and retry an ingest job when more than 1% of its records could not be fetched
  (`INGEST_MAX_FAILED_SHARE`). Such jobs counted as successful, even with every record
  missing, so their source looked current. Fetched records are still indexed, and a retry
  requests only the missing ones (#22).

- Include vote refreshes in the release check, which failed on the unknown job kind (#22).

- Fetch the details of each part of a split nomination. Every part got the citation and dates
  of the undivided nomination, because the part was missing from the request (#66).

- Keep the copy with content when Congress.gov publishes a committee report twice (#66).

- Wait up to 30 seconds for a list page and ask for a smaller one after a timeout. Slow
  answers from Congress.gov stopped long lists (#66).

- Let `scripts/submit_ingest.py` pass over records that Congress.gov lists but cannot serve
  (`--max-skipped-list-pages`), as the scheduled jobs do (#66).

- Retry jobs when the source cuts off a response. One such response failed a long list for
  good (#66).

- Retry jobs that lose their Redis or RabbitMQ connection. A short outage failed them for
  good, which could cost a weekly source its refresh (#22).

- Keep the content of Senate communications. All details shared one made-up id and
  replaced each other, so the abstract, committees and dates were never stored (#22).

- Make two browser tests wait until a dropdown has returned focus. They could fail on a
  slow machine without a fault in the app (#22).

- Fill gaps in dated Congress.gov sources after outages longer than 30 days. They were
  skipped, which left the missing period empty for good (#22).

- Accept meetings and prints of joint committees, and print numbers such as `4-05`,
  which were rejected (#22).

- Keep related-bill links and the update date of a bill that is newer than its
  GovInfo file. Files of past Congresses lag behind Congress.gov, and reading one
  removed links to later reintroductions (#21).

- Let the ingest command scripts (`repair_bills.py`, `queue_govinfo_bulk.py`,
  `submit_ingest.py`, `queue_full_ingest.py`, `reconcile_govinfo_bulk.py`) run
  in the operations image, which has no analytics libraries (#21).

- Keep the action type, code, time, source system, committees and roll-call
  references, title codes and dates, by-request sponsorship and related-bill latest
  action that BILLSTATUS files publish. The new parser version makes the next
  refresh reprocess every bill once (#21).

- Recover jobs left "running" by a stopped local stack, and close interrupted
  daily API refreshes instead of repeating them. The local stack never restarts
  other failed Congress.gov backfills on its shared worker (#21).

- Stop bill updates from storing the same list entry twice. Entries are now
  matched by identity across the Congress.gov API and GovInfo files, combined
  with the details of both, and removed when a complete, current BILLSTATUS file
  no longer lists them. Laws, text versions, amendments, summaries and reports
  are never removed. Older files cannot undo newer ones, incomplete fetches
  remove nothing, and simultaneous updates are retried (#20).

- Correct the BILLSTATUS parser: read laws, cosponsor withdrawal dates and
  related-bill relationships, and stop adding amendment actions to the bill's own
  actions. Withdrawn cosponsors no longer count as active in
  `cosponsor_bioguide_ids`. The new parser version makes the next ZIP refresh
  reprocess every bill once (#20).

- Add `scripts/repair_bill_lists.py` to preview, apply and restore the cleanup of
  bills that already hold repeated entries (#20).

- Refresh GovInfo bulk ZIPs every day instead of only once. Scheduled package
  jobs now carry a `refresh_date`, share a per-package workspace that makes
  conditional requests effective, and queue only the bills whose XML or parser
  version changed. Unchanged ZIPs create no index job, and a failure before the
  index job is durable is retried without losing the change. Manually queued
  packages are unaffected. Archives of any size can now be written in one batch
  (House ZIPs exceeded SQLite's variable limit), and a missing BILLS ZIP is no
  longer retried against a single-bill content URL (#19).

- Restore the manual release-smoke workflow by including pytest-asyncio in its
  isolated dependency group. The release driver now recognizes the repository's
  asyncio loop-scope configuration before starting production image checks.
  Include analytics cleanup in the release probe's explicit broker-routing
  matrix and in the integration test's expected route so every job kind is
  consumed and verified. Allow the root-run container worker explicitly in the
  strict release-smoke environment and ignore only Celery's specific
  superuser-privileges warning prefix so unrelated user warnings remain
  errors.

- Upgrade frontend and Python dependencies with patched releases for the
  cross-spawn, Vite, pypdf, and Transformers advisories; keep the frontend
  build and test suites compatible with Vite 8 and TypeScript 5.9.

- Simplify startup: `make local` now starts everything (infrastructure, native
  Ollama, API/UI, the operations ingest/index/maintenance worker and the daily
  bill-refresh scheduler) and creates the Elasticsearch API key only when `.env`
  has none. `make up` and its aliases are equivalent; `make infra` starts only
  infrastructure. The stack profiles are fixed at `operations,scheduler` and are
  no longer selectable through `STACK_PROFILES`, so plain startup can no longer
  drop the scheduler. Acquisition, analytics, dedicated and observability
  profiles remain available only through direct Compose commands.

- Upgrade GovInfo bulk acquisition (`GovInfoDiscovery.collection_zip_package`,
  `list_congress_packages(..., prefer_zip=True)`, `GovInfoPackageRunner`,
  `GovInfoRefreshScheduler`, and `scripts/queue_govinfo_bulk.py`) to download,
  extract, archive, and batch-index official hyphenated per-measure-type `.zip`
  archives for `BILLSTATUS`, `BILLSUM`, and `BILLS` (`BILLSTATUS-119-hr.zip`,
  `BILLSUM-119-hr.zip`, `BILLS-119-1-hr.zip` — 32 HTTP requests per Congress
  instead of ~50,000+ individual XML downloads); preserve canonical per-file
  `.xml` URLs in `source_metadata` when extracting from `.zip` archives; read
  the explicit `<latestAction>` element in `GovInfoBillStatusParser` instead of
  defaulting to the oldest `<actions>` item; preserve existing API-verified
  `hydration_status: "complete"` during Painless script merges in
  `cdm/store/opensearch.py`; disable redundant default Congress.gov
  API item fetching on `house_vote` (covered by Voteview bulk CSVs); recognize
  `govinfo:billstatus`-hydrated bills in `IndexedBillState.from_source()` so
  `StaleBillFilter` does not redundantly re-fetch them across 11 Congress.gov
  API endpoints when their `update_date` is current; and add
  `--govinfo-bulk-bills` to `FullIngestConfig` / `scripts/queue_full_ingest.py`
  to skip 11-endpoint Congress.gov bill hydration for modern Congresses covered
  by GovInfo bulk ZIPs.
- Decompose `cdm/models/other_models.py` (2,554 lines) into cohesive domain
  modules (`committees.py`, `communications.py`, `identifiers.py`,
  `legislation.py`, `nominations.py`, `people_lists.py`, `records.py`,
  `reports.py`, `taxonomy.py`) while retaining `other_models.py` as a
  backward-compatible re-export module; remove 15 unused single-field parameter
  wrapper classes from `cdm/models/identifiers.py` and compact verbose field
  wrappers and duplicate helpers across `cdm/models/bills.py`,
  `cdm/models/people.py`, `cdm/models/shared.py`, and the domain model modules;
  remove runtime lazy imports in `cdm/models/validators.py` and
  `cdm/ingest/resource_config.py`; move `TopicModeler` constants into
  `TopicModelerConfig` in `cdm/config/topic_analysis.py`; retire
  `requirements.txt` in favor of `uv`; add `mypy` static type checking and
  whole-repo `ruff` checking to `.github/workflows/contracts.yml`; add
  route-level lazy loading and vendor chunk splitting in `frontend/app`; and
  refresh documentation and Mermaid diagrams (`bill-request-sequence.mmd`,
  `worker-architecture.mmd`, `deployment.mmd`, `backend-components.mmd`) in
  plain English.
- Upgrade vulnerable Python dependencies in `pyproject.toml`, `requirements.txt`,
  and `uv.lock` (`anyio`, `certifi`, `filelock`, `pyjwt`, `pytest`,
  `python-dotenv`, `setuptools`, `soupsieve`, `urllib3`) to resolve all 46
  open Dependabot security alerts.
- Align `frontend/app/package.json` and `frontend/app/package-lock.json`
  (`react-dom`, `@types/react-dom`, and `@vitejs/plugin-react`) with React 18
  and Vite 6 so `npm ci` resolves cleanly in CI, and mock missing index state in
  `tests/test_party_service.py::test_repository_snapshot_carries_version_and_identity`.
- Set `asyncio_default_fixture_loop_scope = function` in `pytest.ini` and
  `pyproject.toml` so `pytest -W error::UserWarning` in CI does not fail on
  `pytest-asyncio`'s unset loop scope deprecation warning.
- Publish a main-branch-only security policy with private GitHub vulnerability
  reporting. Add CodeQL scanning for Python and JavaScript/TypeScript on pushes,
  pull requests and a weekly schedule, plus weekly Dependabot update PRs for uv,
  npm and GitHub Actions. Keep dependency updates reviewable, retain the npm
  audit gate, and document the separate owner-managed GitHub security settings.
- Use Node.js 24-based checkout, Node setup, uv setup and artifact-upload actions
  in both hosted CI jobs, eliminating the deprecated Node.js 20 action-runtime
  warning without changing the frontend's Node.js 22 runtime or test commands.
- Run analytics cleanup, predecessor publication, read-only retirement and
  native Ollama startup regression tests in hosted contract CI.
- Bind graph repair bundles and rollback checks to the actual published pointer,
  including its retained predecessor; preserve exact source snapshots on restore
  and exercise concurrent-write rollback refusal with that publication metadata.
- Retain the live topic model and one predecessor, each graph signal's current
  and previous generation, and one previous perspective snapshot per Congress.
  Successful non-preview analytics builds submit a separate durable cleanup
  job on the maintenance queue. Verify actual HTTP model/graph/perspective
  readbacks before bounded deletion; serialize analytics and cleanup claims,
  protect live dependencies and shared caches, reject unknown ownership and
  unsafe paths, and leave source data, archives and downloaded base models alone.
- Focused maintained documentation on current architecture, contracts and
  operating procedures; removed embedded migration/closeout narratives and
  corrected frontend routes. Incident reports and implementation plans remain
  as ignored local copies rather than tracked documentation. Release history
  stays in this changelog.
- Retired 13 obsolete operational entry points from version control while
  retaining exact local copies under targeted ignore rules: legacy native
  diagnostics, one-off migrations/reparsing/redispatch, unused scaffolding and
  superseded infrastructure wrappers. Retired their legacy health-helper tests.
  Keep the supported setup, ingestion, analytics, guarded repair, contract,
  documentation and deployment tools. Route `make status`, `make health-check`
  and `make worker-monitor` through existing bounded HTTP endpoints, propagate
  HTTP failures, and stop auto-opening a native SQLite monitor with `make worker`.
- Include native Ollama readiness in `make up` and its aliases: reuse a running
  endpoint or start the local service, require the configured label model, and
  verify application-container access before reporting startup success. Missing
  models, failed service starts and unreachable endpoints fail explicitly.
  Do not add a competing Docker model server, implicitly download models,
  regenerate existing labels or stop a shared Ollama server on `make down`.
- Moved the managed live job ledger into one shared Docker volume, eliminating
  reproduced native SQLite SIGBUS crashes on the macOS bind-mounted WAL.
  Migration preserved every table; the formerly crashing workload then passed
  720 HTTP requests with 1,200 concurrent ledger writes.
- Bound spaCy inference to whitespace-preferred 8,192-character chunks with
  independent memory zones, retaining the existing 200,000-character derived
  lemma allowance and complete source text. Bound operations bulks and Redis
  prefetch to 32 documents; stop failed sub-batches without acknowledging
  remaining entries. Both formerly oversized bills index within the original
  1 GiB worker allocation.
- Accept source-provided committee activities without dates, preserving their
  names rather than rejecting otherwise valid complete bills.
- Reused the existing daily ingest scheduler and stale-bill filter for a
  current-Congress catch-up pass, rather than introducing another service.
  Compare aware same-day updates in full, preserve newer indexed versions,
  include canonical law projections in the state lookup, and enable actual
  bill hydration for coverage-gap jobs. Preserve existing law discriminators
  and nonempty text during normal bill merges. The opt-in Compose scheduler
  runs only daily bill refresh through the existing serial operations worker,
  without analytics/retention schedules or another refresh subsystem.
- Bound cold frontend dependency optimization within its existing 256 MiB
  allocation, preventing esbuild-triggered restart loops after renewed volumes.
- Fixed the failing GitHub dependency-audit step without weakening its severity
  gate or downgrading Vite. Pinned the reviewed `@ryotsu/picomatch@4.0.7-a`
  replacement for all Vite/fdir/tinyglobby matcher consumers, with lockfile
  integrity and bounded regression tests for CVE-2026-112366 plus ordinary glob
  compatibility. The previous matcher exceeded the child-process deadline;
  the replacement passes and `npm audit --audit-level=low` reports no findings.
- Removed three stale lint suppressions in the job heartbeat and index CLI.
  Repository Ruff and focused heartbeat/deployment tests pass; runtime behavior
  is unchanged. Corrected managed-stack acceptance instructions to avoid
  opening the live container-managed SQLite ledger from host-native commands.

### Added

- Reconciled the captured 20,010-identity Congress 119 list with serving:
  no remaining stale/skeleton candidates, 1,909 unique complete hydrated records
  and critical-field/relationship readbacks, including 1,867 fetched full texts
  and 42 authoritative empty text inventories. All 22 owned index jobs and
  zero-pending/zero-lag stream checks pass. Preserve 18,101 exact original
  versions; all 1,731 changed originals and 178 additions are accounted for,
  with all 136 law discriminators retained. Recover the final in-flight stream
  record into a separate archive. A supported larger-page request resolved one
  source's inconsistent cached pagination without weakening completeness checks.
  This is not all-history/all-field freshness or a new 24-hour observation.
- Activated restricted daily refresh and verified the private PortableSSD
  recovery package. Relocated only independently hash-verified duplicate backup
  files, preserving local paths as SSD-dependent symlinks. Documented named-volume
  restoration, bounded runtime behavior and the unchanged historical RTO limits.
- Documented the private portable operational-backup procedure separately from
  the data-only cloud payload. Removed simultaneous full-stack verification
  from the agreed task scope without claiming an unperformed restore or a
  passing historical recovery-time objective.
- Completed a private, non-overwriting dated Google Drive data-only backup:
  25 current indices / 3,622,617 documents, published models and retained public
  source archives. All 170 payload files / 5,026,339,543 bytes passed independent
  downloaded SHA-256 checks. Actually restored and exactly read back all 436
  district geometries, 250 legislation records and 250 nonempty current-model
  vectors; retired all owned scratch targets. Downloaded and read all five
  model files, 1,531,866 logical source records, 49,249 raw source files and 112
  official PDFs. Uploaded and independently checked the completion receipt.
  Preserved serving state, the original worker and the local snapshot; excluded
  credentials, private code, sensitive records and operational/ledger/broker
  state. Documented recovery steps and resumable quota handling without claiming
  scheduled automation, full-system/separate-host recovery or a passing RTO.
- Reopened the explicit content/recovery blockers without changing the closed
  execution or the accepted day. Downloaded and independently validated both
  complete historical law PDFs with a recorded 96 MiB allowance restricted to
  their exact official URLs; other downloads retain the 32 MiB bound. Reused
  successful captures and verified the one transiently failed Senate version
  against its official GovInfo package metadata. Conditionally published both
  complete law records and all 12 captured versions.
- Recovered the resolution's available full text and exact 99 original cosponsors
  from official GovInfo MODS, which identifies Lincoln Chafee `C001040`; the
  failing Congress API attempts to resolve `C000269` on the introduction date.
  Published that evidence with explicit alternate-source provenance and partial
  API hydration, not fabricated API success or later sponsorship/withdrawal
  completeness. All three owned repairs pass shadow/stale-write/rollback and
  real API checks; their shadows are retired.
  Exact per-shard checkpoints reconcile just three serving writes, preserving
  all 371,366 original document versions, 10,449 prior enriched sources,
  628,082 original job rows/integrity and current model/graph/707-perspective
  HTTP contracts. Complete enrichments total 10,451; one additional resolution
  remains explicitly partial. Ordering, source-check age and wider historical
  coverage remain uncertified.
- Actually restored and source-readback-verified every one of the retained
  25 indices, all 3,244,277 documents/vectors and the closed ledger.
  The preserved full attempt verified 20 indices in 1,471.070 seconds before
  an oversized district-geometry bulk request failed HTTP 413.
  A five-index/557-record continuation passed in 51.637 seconds with actual
  serialized requests bounded to 32 MiB; maximum measured request was
  33,485,998 bytes. All owned targets are retired and serving state is unchanged.
  These are individually verified backup contents across preserved phases,
  not a stitched passing 15-minute recovery or off-host/full-system certificate.
- Corrected full-stack image selection: all operational workers and Beat use
  the API dependency target; only the analytics worker installs analysis.
  The isolated replacement is **2,031,682,476 bytes**, versus
  **11,304,318,664 bytes** for the running operations image (about 82% smaller).
  Verified task imports and real NLP in a network-disabled, 1 GiB/1 CPU
  container without Torch, NVIDIA, BERTopic or sentence-transformers.
  All 45 deployment/read-boundary tests, Ruff and Compose validation pass.
  Reclaimed only two inspected unused/unshared dependency-build cache records;
  no retained data, volumes or in-use images were pruned, and the original
  live worker was not recreated. Documented logical/shared image sizes and
  Docker Desktop's delayed host-disk reclamation.
- Completed and independently reconciled the genuine uninterrupted local day:
  **86,400.149 seconds**, from **2026-11-07 01:54:45 UTC** to
  **2026-11-08 01:54:46 UTC**, **432,000 offered/completed reads**, zero failures,
  **p95 0.343 seconds** and **1,440 timed indexing jobs/28,800 records**.
  Verified all 1,922 separate warm/stress/timed jobs, exact retained archives
  and zero-pending acknowledgements; all 4,319 resource samples preserve the
  original floors, and the unchanged worker had no restart/OOM.
  Post-day readback preserves all 371,366 original versions, 10,449 enriched
  sources and three blocked records, all 628,082 protected job rows, the
  five published model-file hashes and current topic/graph/707-perspective
  HTTP contracts. Retired only the accepted owned shadow/streams, retaining
  every archive and failed attempt. Finished the fixed evidence-or-blocker
  closeout and current documentation/wiki disposition: content/freshness and
  full/off-host restoration remain explicitly uncertified, not waived.
- Warm the existing CPU spaCy model in the parent before indexing workers fork,
  sharing model-weight pages across execution children and replacements without
  changing commands, allocations, model identity or inference behavior.
  Collect and freeze the long-lived parent heap so child garbage collection
  does not undo copy-on-write sharing; future task objects still undergo GC.
  A controlled real-fork probe measured 42,782 GC-induced minor faults without
  freezing versus 17 with it. The first warm-only full stress stopped at 160
  successful jobs after an unexpected worker restart, with the exact next job
  recovered and preserved; it did not pass. Runtime guards also detect worker
  start/restart changes even when the new cgroup's OOM counter has reset.
  Frozen-only stress reached 328 successful jobs and one child rotation, then
  another unexpected restart; all 331 owned jobs/6,620 archived sources are
  terminal and verified, and that failed scratch is retired. Isolate the
  operational composition root from analytics imports; register analytics
  implementations at queue-selected Celery startup with all Python imports at
  module level, preserving the original broker-facing name/routing/time limits.
  A fresh operations import measured 305,201,152 bytes and model warmup
  595,853,312 bytes, with no unrelated analysis modules loaded.
  The full 480-job preflight passed in 1,233.788 seconds: 9,600 exact
  projections/all 9,120 frozen inputs, three observed child PIDs/two original
  rotations, zero restart/OOM and unchanged 1 GiB allocation. Every one of the
  482 preflight jobs/archives and 24 resource samples is verified; all 628,082
  original ledger rows and integrity remain intact. This is not a qualifying day.
- Start a fresh genuine 86,400-second observation at **2026-11-07 01:54:45 UTC**
  after full stress and source-pinned publication, retaining five reads/second,
  1,440 timed indexing batches, original floors/allocations and sleep guards.
  Actual reads and completed/retained timed jobs are verified. Earliest
  qualifying completion was **2026-11-08 01:54:45 UTC**; no passing day was
  claimed at startup. The complete passing receipt is recorded above.
  Gate warmup on the selected indexing queue; ingestion-only and sender-free
  initialization retain their previous behavior. Added warm-only/queue-gating
  regressions, with 48 focused normalization/task/retry tests passing.
  The last interrupted owned job was explicitly recovered with its exact
  original payload, 20 exact sources, zero pending/lag and all 628,082 protected
  job rows unchanged. A full-corpus 480-job stress check requires 9,600 exact
  projections, all 9,120 inputs and two child rotations before another real day.
- Corrected sustained-observation clock selection after macOS successfully
  stepped UTC backward by 89.289665 milliseconds. The old observer stopped
  after 6,491.686 seconds despite 32,459 successful reads, p95 0.346 seconds
  and no API/worker OOM. Its journal accounts for 109 completed timed indexing
  batches plus two preflight batches; all 628,082 original jobs remain unchanged.
  The replacement compares nonadjustable monotonic and suspend-inclusive Darwin
  clocks, preserving the original two-second gap and 86,400-second requirements.
  UTC remains an event timestamp, not a continuity clock. Added clock-step,
  actual-gap and exact-loop-equivalence regressions; retained the failed receipt
  with zero qualifying time and retired only its completed owned scratch.
- Regenerated the complete source-symbol references for the new configuration
  and NLP service. Started the replacement continuous observation on November 6
  at 21:03 UTC after real warm acceptance, with unchanged rates, safety floors
  and Docker allocations; no passing day is claimed before actual completion.
- Bounded search-normalization memory with an injected, typed spaCy service:
  serialized memory zones, one-text inference microbatches and excluded unused
  parser/NER components. Kept the model, 200,000-character cap, raw text,
  filtering and public helpers unchanged. Added concurrency, cleanup, failure
  and real transient-vocabulary regressions; 60 captured pre-change projections
  and all 9,120 complete frozen workload projections match exactly. Offline
  peak RSS is 673.1 MiB with an unchanged string store. Actual warm acceptance
  passes 75 reads and two 20-record batches, including the longest text, through
  the original worker without an OOM. The last observation failed after 5,881.866 seconds
  with a worker OOM, despite a healthy API, p95 0.342 seconds and zero scheduling
  gaps. Recovered only its exact interrupted 20-record job using the original
  payload and unchanged 1 GiB worker; all 628,082 original jobs verify unchanged.
  The failed observation remains retained with zero qualifying time.
- Bounded managed API hot reload to `/workspace/cdm`, preserving code reload
  and the original 512 MiB allocation without watching retained data or frontend
  dependencies. The previous supervisor held 104,893 inotify watches; the
  real-day run failed after 3,913 seconds with another API OOM despite p95
  0.348 seconds. Its failed receipt remains retained and is not qualifying time.
  The corrected runtime has 42 watches and a warmed API near 213 MiB, with
  75 successful reads and actual 20-record indexing. Added a deployment
  regression for the explicit watch root. The subsequent observation started
  November 6 at 18:58 UTC and later failed on worker memory, not API readiness.
- Accepted the complete expanded analytics corpus: 109,726 usable inputs,
  892 visible topics, 114,537 collaboration/126,412 topic edges and 707
  Congress/topic perspective results with 19 stability-passing splits.
  Reconciliation preserves every original training projection and adds exactly
  35; actual HTTP/browser checks validate current lineage and results.
  Preserved a disk-guarded graph attempt and revalidated its complete stages
  after lossless storage recovery; no data pruning or threshold changes.
- Actually restored and hash-verified all five files/27,890,390 bytes of the
  current published model. Recovered a divergent host/container SQLite ledger
  view using a verified current snapshot, preserving all 628,082 protected
  original rows and resuming the exact queued 20-record job. The later incident
  exceeded 15 minutes; the earlier 77-second restart is not its recovery time.
  Documented Docker-only live ledger access and unsafe legacy native checks.
  Retained both failed sustained-operation attempts, including an API OOM.
  A lightweight ledger helper passed 23 regression checks and warm HTTP/index
  smoke; these preparation checks do not certify a genuine 24-hour observation.
- Verified actual RabbitMQ/Redis/API interruption and recovery through the
  original 1 GiB operations worker in 77.4035 seconds, including exact queued
  indexing and preservation of all 628,082 prior job rows. Post-maintenance
  source/version checks preserve 371,366 originals, 10,449 enrichments and the
  three blocked metadata records. Retained a complete 25-index/vector/ledger
  backup; actual full restoration stopped at the combined resource guard after
  two complete indices and 116,500 legislation records. Documented that full
  restoration, its 15-minute objective and off-host recovery remain unproved;
  maintenance completion is not a full-restore certificate.
- Conditionally published all 10,449 acquired missing-record enrichments, with
  9,026 primary full texts and all 12,956 captured versions retained. Exact
  source/version/API acceptance passes every record; all 371,366 original
  versions and the three blocked metadata records are preserved. The owned
  full-scope shadow passed stale-write rejection and conditional rollback and
  was retired. Actual browser checks render detail and S.171's expanded text.
  Selection evidence explicitly identifies 487 source-listed representatives
  whose revision ordering is unresolved, rather than inventing ranks/latest text.
  Cached acquisition completion is retained as provenance, not minted into
  document source freshness. All 19,832 Congress 119 records still lack that
  check evidence; wider history, refreshed analytics, full recovery and the
  real 24-hour acceptance remain open.
- Finished the long missing-content queue and recovered its format/transient
  exceptions: 10,449 of the fixed 10,452 records have complete detail and all
  listed text staged. Three remain explicit blockers: two oversized law PDFs
  and the repeated S.Res.218 API failure.
  Acquisition itself performed no serving writes; subsequent publication is
  recorded above. Independent verification preserves
  original detail timestamps and captured versions, checks all 25 exception
  recoveries and their source/PDF/OCR evidence, and confirms no serving writes.
- Corrected text-version completeness to count all retrieved anonymous source
  rows while keeping normalized/downloaded versions distinct. Typed
  `repeated_text_versions` evidence retains exact multiplicities; missing rows,
  explicit-ID repetition and contradictory source counts remain incomplete.
  S.171 now verifies five source rows/four distinct versions and captures all
  four texts, preserving the original cached source-check time. Regenerated
  frontend contracts expose the new evidence.
- Added verified historical act/joint-resolution openings and both older
  Statutes page-header layouts to PDF recovery. Running headers and partial
  acts remain rejected; page, volume and Congress must agree with official
  metadata, and adjacent laws remain excluded. Source-sealed on-device OCR
  recovered five damaged text layers without changing resource/download bounds.
  Rich historical HTML is accepted only with independently matching bill and
  Congress headings; granule suffixes are not mistaken for citation pages.
- Added strict support in bounded recovery for legacy Congress.gov draft-text
  URLs whose filenames omit the Congress number. Path and filename must agree
  with the selected Congress, measure and number; nonblank formatted bodies and
  actual version codes/ranks are retained. All three failing Congress 102
  canaries now capture text. The resumed stage preserves all 3,852 prior records
  by exact logical archive comparison and reuses 35,763 validated API caches
  without duplicating their bodies; a complete nine-collection cache replay
  proves zero network attempts. Nine separate unresolved source/detail cases
  remain explicit blockers, not completed coverage. No serving enrichment writes
  or request/deadline/resource-limit relaxation occurred.
- Corrected enacted-law PDF headings to recognize historical `102d`/`103d`
  Congress spellings while requiring the heading's Congress to agree with the
  law identity. Regression tests preserve adjacent-law boundaries and reject
  mismatched Congresses. Missing-content recovery now distinguishes bill drafts
  from enacted-law references: official law XML or independently matched
  MODS/PDF evidence is required, without inventing draft ranks or relaxing
  response-size/resource limits. Prior staged successes and failed executions
  remain retained. The verified restart preserves 570 staged records and resumes
  the same roster, separately retaining one upstream HTTP 500 and two unverified
  law PDFs as explicit blockers. Eligible-queue completion cannot certify full
  coverage or silently erase these unresolved records.
- Recovered all 10,452 independently verified missing Congress 93-119 identities
  from retained official metadata using create-only writes. Exact readback and
  64 actual API canaries pass; all 371,366 original document versions remain
  unchanged. The index now contains 381,818 documents, with zero missing IDs
  from the captured official roster. Metadata is not full-detail/text coverage.
  The subsequent finite, resumable acquisition queue for those same identities
  shared the existing 4,800-request/hour budget, with explicit request, deadline,
  disk and RSS limits and no acquisition-phase serving writes. Its successful canary
  verifies all nine detail collections and captures nonblank versioned text.
  Thirty-five newly created Congress 113+ records require analytics input
  reconciliation; prior model acceptance remains scoped to its frozen corpus.
- Added opt-in full-text deferral to bill hydration and `IngestRunner`, preserving
  ordinary hydration's automatic text retrieval by default. Separate acquisition
  can validate all nine detail collections and retain text-version metadata and
  existing text without using the authenticated API session for public downloads.
  Direct-model and runner-path regressions verify no text request when deferred.
- Published verified collaboration/topic graphs with 114,539/125,009 edges,
  exact current topic-model lineage and complete Congress 113-119 HTTP/browser
  acceptance. Historical edge generations and the accepted voting pointer are
  unchanged. Graph candidate writes are immutable and publication captures
  pre-build pointer versions for create-only/conditional CAS.
- Published complete deterministic Congress 113-119 perspectives on the same
  topic model: 91,782 recorded policy-corpus bills, 727 eligible topic/Congress
  results and 32 stability-passing splits. All seven overview and all 727 topic
  HTTP responses match exact content, model lineage and stability gating.
  Snapshot publication captures pre-fit versions and rejects stale creates or
  updates; isolated real-store rollback checks pass. No sampling, LLM labels,
  extra workers or Docker resizing were introduced.
- Completed non-overwriting disposition of all 9,354 retained text variants:
  older/unversioned/unranked/equal-rank ambiguity is preserved, with no provably
  rank-newer candidate. Complete official Congress 93-119 identity reconciliation
  now confirms exactly 10,452 absent IDs among 381,749 unique official IDs,
  retaining all 1,543 catalog pages without ingest. Of those gaps, 10,362 are in
  Congress 93/100/101/102/103; 35 are Congress 113+. Every candidate payload seal
  and live physical-index absence is independently verified. Missing-record
  recovery and current source-check metadata remain explicit content/freshness
  gaps; no existing record was re-ingested or rewritten.
- Verified complete local topic publication: the durable succeeded job and live
  pointer agree on the 109,691-bill model, with 878 topic rows, 30 metasubjects
  and 137,230 sealed fitted actions. Saved-model seals and actual topic, group,
  trend, detail, assignment and similarity API lineage pass; browser results
  expose the new model. The monitored run completed in 3,264 seconds with peak
  parent RSS 1,930,690,560 bytes, within unchanged resource limits. Graph and
  perspective lineage and actual 24-hour acceptance remain separate.
- Conditionally applied all 3,128 independently reproduced local content
  repairs after topic publication. Exact source/version checks and all 1,533
  preservation sentinels pass, retaining all 1,532 historical law texts.
  Corrected shared canonical bill/law read eligibility across bill, member,
  subject and graph surfaces. Current-code strict final acceptance verifies
  all 3,128 repairs; all 136 law projections also pass detail/browse/search with
  unchanged source versions. Exact canonical-ID queries bypass heavyweight NLP.
  The owned unaliased scratch shadow is retired after acceptance; no redundant
  ingest, reapplication or discriminator rewriting was performed.
- Recorded the second monitored analytics stop as a capacity blocker: the
  8 GiB free-disk floor was crossed during trend computation, and the owned
  process was terminated before publication. No completed fitted-row checkpoint
  exists for that attempt. Retained evidence and existing data remain intact;
  another retry requires restored disk headroom, not a lower safety threshold.
  After the user freed space, approximately 22 GiB free and 53% host free memory
  were verified. A separate guarded retry retains both failed attempts and uses
  a job-lifetime idle-sleep inhibitor, without changing system sleep settings.
  That repeat subsequently completed as recorded above.
- Fixed full topic publication against the retained legacy analysis index:
  compatible text/keyword label mappings remain unchanged and only missing
  fields are added. Incompatible mappings and unacknowledged changes fail
  explicitly, with full-run schema preflight before costly corpus fitting;
  previews still make no schema writes. Fresh and legacy real-store cases
  verify immutable writes, interruption, compare-and-swap publication and
  rollback. The first monitored full build stayed below its resource cap but
  failed before publication on the old mapping conflict; its failed job and
  model remain retained. A guarded repeat keeps the original complete corpus
  and cached vectors and checkpoints exact fitted result rows before indexing.
- Established one fixed local release-closeout checklist for content/freshness,
  analytics, actual 24-hour operation, recovery and final publication, without
  silently reducing historical detail/text requirements. Froze the complete
  109,691-bill existing analytics corpus and approved one monitored host job
  with a 4 GiB RSS stop threshold, unchanged Docker/worker allocations and
  exact retained-vector reuse. All 109,691 vectors match and are copied into
  the model-owned cache, with zero misses and no legacy-cache writes.
  Audited all 180 central/staged archives and 49,207 nested GovInfo archives:
  no retained identity is absent from search. Independently reproduced 3,084
  unexpanded committee collections and 44 missing texts; all 3,128 projections
  pass owned-shadow stale-write/rollback rehearsal. Serving repairs were held
  until topic publication so they could not invalidate frozen source versions.
  Existing text variants and bill-identity law read visibility remain explicit
  open findings, not authorization to overwrite or re-ingest.
  Eighteen controller safeguards and ten actual
  isolated pipeline failure/replay/WAL-restore checks pass; full-system restore
  and sustained-load acceptance remain separate. The pipeline fixture now
  accepts an optional environment-supplied search API key. Corrected stale
  analytics documentation about publication pointers, execution ownership and
  read-only training previews.
- Completed the retained Congress 94/95 enacted-law catalog: 959 additional
  texts resolve all 72 outstanding references and add 887 other laws, for 1,532
  verified texts total. Four official volume-level MODS catalogs independently
  establish primary bills; recovery uses 807 XML texts, 148 publisher PDF text
  layers and four complete on-device facsimile OCR transcriptions. Adjacent laws
  on shared PDF pages are excluded. Captured Congress law actions corroborate
  damaged printed bill numbers; an official Code citation independently resolves
  Public Law 94-284's conflicting start page while labeling its linked PDF a
  partial facsimile. Original conflicting evidence remains retained.
  Owned-shadow stale-write/rollback probes, live browser canary, conditional
  publication and all 1,532 actual API checks passed. Another 1,061 preserved
  source/version images include the original 573 texts. The owned shadow is
  retired; details/hydration/analysis, mappings/aliases, failed-job history and
  the original worker allocation remain unchanged. No Congress API acquisition
  was needed. Added typed evidence/recovery adapters, an isolated historical PDF
  dependency group, regression tests and source-quality/partial-PDF UI labels.
  This closes the retained catalog, not earlier drafts, wider history, freshness
  or complete bill-detail coverage.
- Published all 573 verified historical enacted-law texts: 203 in Congress 94
  and 370 in Congress 95, comprising 307 public and 266 private laws.
  Fresh source/version freezes, owned-shadow stale-write/rollback probes,
  a live API/browser canary and all 573 final API checks passed. Another 560
  noncandidate records stayed source/version-exact; mappings/aliases, detail
  evidence, analysis and failed-job history are unchanged. Existing nonblank
  text cannot be overwritten. Law/version labels, plain-text rendering,
  Statutes provenance and indexed lemmas are wired through the existing API
  fields. No upstream requests, new workers or allocation changes were needed.
  The owned shadow was retired. At that checkpoint, 72 unresolved references and
  wider content coverage remained open; the publisher does not claim earlier draft coverage or
  complete detail hydration.
- Reused the interrupted acquisition to enrich 459 Congress 94 bills locally:
  500 expanded committee rows and the archived subject/detail evidence passed
  independent collection audits, owned-shadow rehearsal, conditional serving
  writes and all 459 real API checks. The other 41 original records stayed
  source/version-exact. No acquisition, extra workers or expanded allocation
  was needed; the owned shadow was retired and failed-job history preserved.
- Added a typed streaming reader for sealed official Statutes at Large XML.
  It preserves original citations for reprints, leaves missing law-session
  metadata unknown, checks independent law identity/citation evidence and
  exposes explicit per-law quarantine alongside a fail-fast reader.
  Four retained bulk volumes supplied verified enacted-law text for 573 of
  645 indexed historical references, without Congress API calls or PDF OCR.
  The remaining 72 references did not pass matching; seven XML components were
  quarantined. The independently verified staging was subsequently published
  through the guarded serving gate above, not represented as earlier bill drafts.
- Clarified that historical identity recovery is a baseline, not completion:
  full detail and full text wherever available remain required. Recovery now
  distinguishes indexed content, reusable local content, upstream availability,
  unassessed fields and failures; missing modern evidence alone is not a
  download backlog. The ingestion guide separates published bill versions from
  enacted-law PDFs and records the different official bulk coverage ranges.
  A read-only field audit compared 64,426 serving bills with 180 local archives:
  459 committee expansions from the interrupted acquisition are locally
  recoverable, while no additional nonblank local full text is missing from
  serving. All 645 older indexed text references are enacted-law PDFs.
  No new acquisition or serving enrichment was performed by this audit.
- Completed local-only replay of all 26,694 missing captured bill identities:
  16,979 from Congress 94 and 9,715 from Congress 95. All were atomically created
  from retained list metadata without upstream requests. Exact sources/versions
  passed readback, all 37,732 pre-existing versions stayed unchanged, and all
  64,426 captured identities are now present. A real API canary preceded bulk
  continuation; twenty final API cases passed. The owned shadow was retired.
  Detail evidence remains unknown rather than being falsely certified complete;
  original failed acquisition jobs, mappings/aliases and protected analysis
  state are unchanged. Twenty-nine writer/controller regressions pass.
- Added a typed, atomic create-only bill writer for controlled local replay.
  It pins the cluster, physical index UUID and alias bindings; validates source
  identities; disables transport retries; verifies exact created sources and
  versions; and treats conflicts as existing records only after readback.
  Partial failures retain verified successes and explicit rejected identities.
  Ordinary ingest/upsert and worker routing are unchanged.
- Reconciled historical recovery by actual Elasticsearch presence rather than
  missing modern completeness proof. Across the 64,426 captured identities,
  37,732 already have serving documents; the other 26,694 have retained local
  list records but no matching document in any of the 24 physical user indices.
  All 32,378 scoped identities in 176 central bill archives are already indexed.
  Stopped the redundant third existing-record acquisition at 459 archived bills,
  verified archive integrity, restored the original consumer and retained all
  evidence without serving writes. Further acquisition/promotion is paused;
  prepare local-only replay for genuinely missing identities, distinguishing
  list metadata from full detail and preserving existing documents.
- Completed the second 500-record Congress 94 recovery chunk through independent
  archive audit, guarded shadow rehearsal, conditional serving repair, all 500
  actual API checks and owned-shadow retirement. The remaining acquisition used
  5,071 request tokens with no extra network retries or OOM and restored the
  original consumer. Isolated control probes now respect genuinely omitted
  text/empty fields and the existing nullable API contract without changing
  stored absence or weakening nonempty collection-count checks. Forty-one
  control/CAS regressions pass; serving mappings and protected analysis remain
  unchanged. Sealed the third disjoint 500-record batch and verified its
  one-record exclusive smoke, with all new serving originals unchanged.
- Rechecked reported test failures before continuing historical recovery:
  the normal Python suite passes 966 cases with 144 intentionally gated
  integration cases, frontend tests pass 67 cases, browser fixtures pass 42
  cases with two opt-in live checks skipped, and CI's isolated recovery checks
  pass. No failing repository test was reproduced. Sealed the next 500
  unresolved Congress 94 identities only after re-verifying the previous 500
  acknowledged repairs; a one-record exclusive acquisition smoke passed with
  all new serving originals unchanged. Twenty-six continuation/acquisition
  guards pass. Acquisition remains separate from serving repair.
- Completed the first 500-record Congress 94 guarded serving repair: sealed
  candidates, frozen-version conditional writes, fsynced intent/acknowledgement
  journals and exact source/version readback. The live canary and all 500
  versioned API detail checks passed; the owned unaliased shadow was retired.
  Serving mappings/aliases and protected analysis state are unchanged.
  Acquisition progress, repair receipts and original failed-job outcomes remain
  separate; broader history, analytics and sustained-operation gates stay open.
- Validated all 500 Congress 94 recovery candidates in an owned unaliased shadow.
  Exact ordinary-merge inventory found 484 legacy committee count/URL descriptors
  that would become invalid list entries, plus 16 empty slots. A narrow repair
  rehearsal expands only matching descriptors with equal verified counts,
  preserves actual records/richer fields, makes empty collections explicit and
  verifies exact readback, idempotent ordinary replay, stale-write rejection and
  conditional rollback/reapplication. Serving sources/versions, mappings and
  analysis state were unchanged during rehearsal. Ordinary application merging
  is not changed; live repair followed through a separately sealed
  conditional-write gate.
- Completed and independently audited the first 500-record Congress 94 recovery
  chunk: exact identities, archive integrity, model validation and all nine
  collection counts passed. Acquisition left all serving originals/versions
  unchanged.
  The exclusive acquisition process exited without OOM and automatically
  restored the operations consumer. No serving promotion or failed-scope closure
  was implied; preservation-aware shadow validation and live conditional repair
  followed separately. Candidates
  contain no nonblank full text, which does not authorize removal of retained
  GovInfo content.
- Validated an explicitly approved exclusive acquisition window within the
  existing 1 GiB operations allocation: pause the idle consumer, run sealed
  staging alone, then restore and verify the original consumer. One live bill
  passed complete collection-count checks with all 500 serving originals and
  versions unchanged. Five supervisor regressions cover failure/interruption,
  false-success rejection and restoration despite log transport failure.
  No new worker profile, extra memory, relaxed guard or serving repair is implied.
- Reworked the root README as a newcomer guide: prerequisites, fresh-checkout
  setup, first use, data-loading expectations, safe everyday commands and
  focused documentation links. Technical details and recovery history stay in
  their owning documentation; cloud setup commands now live in the deployment
  guide rather than the introductory README.
- Captured and independently reconciled all 64,426 canonical bill identities
  for the three original failed scopes: 26,694 were absent from the captured
  serving inventory and 35,573 existing
  rows lack valid versioned completeness proof. Sealed the next 500 existing
  Congress 94 originals and separate upstream acquisition metadata without
  serving writes or failed-job relabeling. Five focused recovery-helper cases
  passed; initial admission refused acquisition at the required container memory
  reserve, without silently relaxing guards or claiming a completed backfill.
- Completed the frozen 3,047-row local bill repair: archive identity/count/proof
  audit, isolated real-index merge validation, stale-version rejection and
  conditional rollback rehearsal, refreshed consumers, a one-record API canary
  and version-conditional writes with fsynced intent/acknowledgement journals.
  Every repaired source/version was read back; seventeen API cases across eleven
  Congresses passed. Serving mappings/aliases and analysis state are unchanged.
  Original failed jobs, broader history/freshness and soak/recovery gates remain
  open. Daily-payload tests strictly validate serialized resource lists, resolving
  three type diagnostics without casts or suppressions.
- Typed bill/amendment full-text download failures retain their original network
  cause for shared retry classification and isolated backfill recovery.
  Connection/timeouts and HTTP429/5xx remain transient; permanent HTTP failures,
  parsing failures and untyped runtime errors do not gain retries. Existing
  attempt, cooldown and staging process budgets are unchanged.
- Bounded network recovery for the isolated local-readiness acquisition
  experiment: three full-item attempts with 30/60-second cooldowns and six
  extra network retries per process, using the existing failure classifier.
  Checkpoints expose retry state; validation/storage/safety failures still stop.
  All 1,495 retained candidates were preserved and the timed-out bill passed
  unchanged on retry. Application job/client retry policy is unchanged.
- Related-bill hydration preserves anonymous nested relationship row
  multiplicities and separately reports distinct relationships per bill.
  Repeated grouped pages do not multiply counts; explicit-identity duplicates,
  conflicting metadata, missing collections and source-count mismatches remain
  incomplete or fail. The exact historical response has four rows, three
  distinct relationships and two related bills.
- Action hydration distinguishes source rows from distinct normalized bodies.
  Repeated anonymous actions retain their bodies and occurrence counts in
  source-only evidence; explicit-identity duplicates/conflicts and raw count
  mismatches still block completeness. Regression coverage reproduces the
  historical 35-row/31-body response without inventing event identities.
- Curated wiki publication limited to current code and operating reference.
  Plans and incident reports remain repository-only; explicitly marked
  historical sections are omitted from otherwise current chapters. Navigation
  no longer advertises planning/history pages, and regression tests prevent
  excluded content from returning during regeneration.
- Related-bill hydration now reconciles source counts against distinct nested
  relationships, while separately retaining the top-level record count.
  Congress 103 S.J.Res.106 proves two relationships to one bill; page-size-one
  requests repeat that fully grouped bill, which must not multiply its links.
  Missing relationship lists and duplicate links cannot establish completeness;
  conflicting bill metadata still fails. Recovery v2 stopped safely at15
  candidates; stronger evidence is refetched rather than retroactively relabeled.
- Evidence-based hydration recovery now distinguishes co-sponsorship episodes
  from people, validates actual `count`/`countIncludingWithdrawnCosponsors`
  pagination semantics and counts a subjects policy area once. Same-episode
  contradictions and changing/mismatched counts still fail. Optional active
  counts are retained in source-only evidence and generated frontend contracts.
  The expanded acquisition stopped safely before serving writes when these
  cases appeared; the exact live failure now proves 70 episodes/67 active and
  111 subject rows (110 legislative plus one policy area).
- Read-only local Compose capacity admission before managed startup, covering
  selected profiles across both projects, existing containers, unknown/unbounded
  services and explicit memory/disk safety reserves. It refuses oversized
  topologies without resizing Docker, stopping containers or deleting state.
- Canonical member full-name serialization preserves authoritative names during
  alias-based hydration round trips. Historical live probes reproduced null-name
  validation failures and silent alternate-name replacement; regressions cover
  both without relaxing required names or changing snake-case storage output.
  Eleven identical isolated retrieval probes pass after the fix; serving data,
  failed jobs and analysis pointers remain unchanged.
- Portable offline Compose-rendering checks: the subprocess working directory
  now matches its isolated project/PWD, avoiding runner-dependent absolute-mount
  failures without weakening the mount or queue assertions.
- An explicit source-only legislation mapping for versioned bill hydration
  assessments. Full-suite mapping validation exposed the missing declaration;
  CI now includes those audits. Evidence stays in `_source`, while the existing
  derived hydration-status keyword remains searchable. No live mapping/data
  migration or acquisition is performed by this declaration.
- Controlled managed Compose cutover with a slim API image, bounded one-slot
  index/maintenance worker and explicit opt-in acquisition/analytics/scheduler/
  observability profiles. Verified SQLite/volume backups and retirement of the
  old native services precede startup; no retained state is pruned. Actual
  production-image/broker, isolated real-store and managed desktop/narrow browser
  acceptance pass. Full-load, automatic acquisition and cloud operation are not
  certified by this scoped release gate.
- Lightweight `--wiki-only --wiki <directory>` documentation preparation/checking
  without source extraction, Node, scientific imports or a live API. Default
  source/visual stale checks remain explicit and unchanged. Refreshed deployment/
  C4 visuals, operations evidence, profile guidance and reproducible wiki
  publication with source-revision links.
- Sealed voting-only staging, measured API/browser acceptance and CAS
  publication/rollback. Create-only edges, full history/source preservation,
  exact candidate receipts and fail-closed concurrency/response handling prevent
  partial stages or unknown writes from becoming successful publication.
  Approved promotion serves 116,450 edges over Congresses 113-119, including
  48,655 with Congress 114 evidence. Both real desktop/narrow browser views pass
  before and after the switch; other pointers/aliases and the worker hold remained
  unchanged at gate three. No pruning, live rollback or worker restart occurred
  during that publication gate.
- An explicit bounded live graph-schema/source-repair workflow: complete
  historical graph before-images and isolated restore proof, eight additive-only
  mapping paths, exact source version preconditions, fsynced per-write receipts,
  resumable acknowledged rollback and fail-closed handling of indeterminate
  responses. It never publishes pointers, changes aliases or resumes workers.
  The approved retained deployment repair restored all 1,824 Congress 114
  sources and installed those mappings after a full 1,148,223-document graph
  backup/restore proof; graph documents and pointers were unchanged at gate two.
- Sealed graph-repair capture/verification and different-cluster staging with
  exact source/pointer rollback, concurrent-change rejection and owned-index
  cleanup. `GraphBuildJob.stage()` writes a candidate without publication;
  ordinary builds retain their publish behavior. A full retained-input rehearsal
  produced 116,450 voting edges across Congresses 113-119, including 48,655 with
  Congress 114 evidence. Gate one made no live record/mapping/pointer changes.
  Two-cluster acceptance is wired into CI; the API import boundary is preserved.
- Graph mapping preflight before edge writes/pointer publication, explicit
  health failures for drift and warnings for unknown Congress scope, searchable
  topic explanations, and rejection of partial topic scans/unlinked vote inputs.
  Graph writes now target the same physical index as pointer writes and reads.
- A verified Congress 114 voting-gap fix: integral ICPSR CSV identities are
  normalized at the Pydantic boundary, instead of silently missing `"10713.0"`
  to `"10713"` joins. Invalid identities, conflicting/missing member links and
  mismatched roll-call sets fail before emitting replacement records. Retained
  CSVs reconstruct all 1,824 roll calls offline; the later approved bounded
  source repair and voting publication are recorded above.
- Versioned, source-aware bill hydration evidence and explicit unknown/partial
  states in the API and bill page, including compatibility with older servers.
  Correct object-shaped subjects, bounded pagination, exact distinct counts,
  unresolved envelopes and conflicting responses are covered by regressions.
  Detail updates validate atomically; failed/empty text downloads are rejected.
  Legacy completeness labels no longer establish proof. New GovInfo BILLSTATUS
  v3/BILLSUM v2 normalized snapshots remain explicitly unassessed for API
  hydration. No live relabel, reingestion or worker restart was performed.
- A read-only live serving inventory: all 21 declared families and three
  auxiliary indices, alias topology, searchable field capabilities, declared
  schema differences, observed scope/hydration counts and bounded identity checks.
  Application write counters stayed unchanged. Seven missing graph field paths,
  empty bridge indices and unknown freshness/coverage remain explicit release
  findings, not silent migration or completeness claims.
- Operator-approved search-only startup with retained data and a recorded
  temporary suspension of four legacy service trees; workers/Beat remain held
  for review, without changing registrations or restart policies.
- Typed source authority, completeness and independent source-check freshness
  contracts, deterministic bill reconciliation, bounded read-only archive
  inspection, target alias/mapping inventory and explicit all-resource/history
  coverage gaps. These are shadow/staging evidence, not a live migration or
  full-history completeness certificate.
- An opt-in API-only production image target and isolated image checks proving
  training packages are absent while real spaCy normalization/OpenAPI contracts
  match the full image. The default image remains worker-capable.
- Typed, fixture-backed Chromium acceptance tests in the existing contracts CI:
  critical state/member/bill navigation, reproducible query URLs, keyboard and
  narrow-screen behavior, unavailable states, and stale-response isolation.
- Fail-closed browser network fixtures with self-tests, plus retained failure
  traces/screenshots and CI artifact upload.
- A full dependency-audit CI gate, generator type-guarantee regressions, and
  map-rendering/color-interpolation acceptance checks.
- Real Redis/Elasticsearch acceptance for mixed-success bulk writes, whole-batch
  acknowledgement safety, abandoned-message reclaim, interrupted archive handoff,
  trimmed/lost streams, duplicate terminal jobs, and incomplete-archive rejection.
- Bounded disposable services in the existing CI workflow, reusing durable-job,
  canonical-projection, analytics-publication/rollback, and measured-query tests;
  scoped Ruff validation and a 30-minute job limit.
- A user-selected manual pre-release image gate, real RabbitMQ envelope delivery
  for every job kind, prefork worker/queue discovery, API health/readiness and
  packaged-mapping checks, and production nginx SPA/asset checks.
- Configurable immediate/delayed job-route regressions on every push/PR, and a
  locked, training-free dependency group for the release test driver.
- A killed-writer/WAL-backup restore case reusing the existing pipeline fixture:
  retained pre-restore files, restored progress/terminal state, recovery dispatch,
  archive replay, and duplicate-delivery safety.
- Thirty lifecycle characterization cases plus transaction-rollback and
  unrelated-row isolation checks.

### Changed

- GovInfo reconciliation CLI defaults to a 100-record preview. `--archives-only`
  avoids search access; `--write-staging` explicitly submits durable replacement
  work and rejects preview limits or aliased targets. Live bill merging remains
  additive. Generated reference/wiki refresh follows release acceptance.
  Verified with 447 selected regressions, 21 final real-store pipeline/projection
  cases and clean scoped lint/type checks. Production Python grows by 932 lines
  for the contracts and reporting; this increment is not a net code reduction.
- Standardized managed local operation on Compose; retired the native launchd
  installer and unmanaged background startup. Thin Make/shell aliases now share
  one path, with read-only legacy-agent guards and an explicit preserved-plist
  migration rather than automatically switching live services.
- Consolidated Python Compose settings, installed dependencies at image build
  time, added restart/readiness policies, and retained original absolute archive
  paths plus shared ledger/Beat state during native-to-container migration.
  Shell/Make management shrinks by 220 lines; 379 focused tests and four actual
  development-image/broker/restart cases pass without switching live services.
- Centralized bulk-write rejection handling for stream indexing, archive replay,
  graph writes, Voteview ingestion and reconciliation. All rejected item
  identities/details survive instead of only the first three; successful result
  shapes remain compatible and whole-buffer late acknowledgement is unchanged.
- Moved analysis construction into the existing worker composition root, removed
  four single-use metasubject factory wrappers, and shared the topic-model reader.
  Training dependencies now belong to the `analysis` group; normal development
  installs still include it, with existing locked package versions retained.
  Production Python shrank by another 23 lines. The opt-in API image measured
  2.03 GB versus the prior 11.30 GB full image; the full image remains the default.
- Replaced the Redocly-based contract generator with pinned Hey API type-only
  generation, preserving offline exports and existing application response aliases.
- Frontend tooling now requires Node 22.18+; CI and Docker builds use Node 22.
- Production Python installs use `--no-cache`, excluding the duplicate uv
  download cache from the runtime image without changing locked dependencies.
- Consolidated five job-ledger transitions into one transactional write boundary,
  preserving their existing guards/window semantics and removing 46 net
  production Python lines.
- Recovery instructions now use SQLite's backup API rather than copying a live
  WAL database's main file; rollback preserves the old database and sidecars.

### Fixed

- GovInfo source checks retain actual HTTP fetch times through cached reparsing.
  New normalized archives are immutable per artifact/parser/check snapshot, and
  each index job pins its own archive rather than replaying unrelated versions.
  BILLSTATUS completeness evidence cannot leak into live serving projections
  as though authoritative removals had already been applied.
- Archive fallback can no longer declare success by counting the same record
  once from a stream and again from an incomplete archive. Failed reconciliation
  writes no longer emit a new report claiming completion.
- Restoring a historical party through browser history no longer clears the
  member filter; restored options remain available while the draft changes,
  and Independent is no longer duplicated in the selector.
- All nine reported npm dependency-audit findings, through patched Vite/router/
  source-map dependencies, removal of the old generator chain, and compatible
  color/YAML overrides. Full audits now report zero vulnerabilities.
- VS Code's missing `process` diagnostic in the Playwright configuration by
  referencing the browser TypeScript project from the root solution.

## 2026-11-02

### Added

- Canonical engineering improvement plan reconciling existing product and local
  specialist plans with source-backed simplification/reliability findings,
  decision gates, migration safeguards and testable delivery waves.
- Source-backed documentation for architecture, data structures, indexing and
  merge rules, ingestion/replay, API/frontend responsibilities, analytics,
  configuration and deployment.
- C4 context/container/component views and rendered Mermaid data-flow,
  relationship, request-sequence and deployment visuals.
- Reproducible Python and TypeScript declaration references, local-link checks,
  and focused documentation-tooling tests.
- A locally generated GitHub wiki with home, sidebar, footer and rewritten
  cross-links; repository docs remain canonical and publication is manual.

### Changed

- Replaced the stale documentation landing page, removed obsolete collector and
  Streamlit instructions there, and clarified Elasticsearch versus historical
  OpenSearch naming and local/cloud deployment boundaries.

## 2026-10-20 (broker)

### Fixed

- RabbitMQ now has a fixed hostname, so queued messages survive container recreation. Previously every recreate got a random node name and started with an empty broker, leaving queued ingest jobs without messages. After the next `make up`, run `scripts/resume_queued_jobs.py --kinds ingest` once.

## 2026-10-20

### Added

- Google Cloud deployment: Terraform in `infra/terraform` (VPC, Artifact Registry, Secret Manager, Cloud Run API and frontend, worker and Elasticsearch VMs with snapshotted disks, HTTPS load balancer with Identity-Aware Proxy), production images `Dockerfile.prod` and `frontend/app/Dockerfile.prod`, and `deploy/gcp` (worker compose file, image build script). See the README deployment section.

## 2026-10-19

### Changed

- Parties analysis: a bill is also bipartisan when a passage vote on it drew yea votes from more than half of the voting members of both the Democratic and Republican parties, in addition to the cosponsor rule. Rebuild with `scripts/build_perspectives.py` to apply it.
- A bill's Votes tab now merges Voteview roll calls (House and Senate, 113th Congress onward) with Congress.gov House votes, de-duplicated by chamber, session and Clerk roll number; Senate votes are now shown and each vote is labelled with its chamber.

### Added

- Party perspectives rebuild automatically every Monday at 07:00 for the current Congress, and from a new "Party perspectives" card on the Admin page (`/api/v1/admin/perspectives`). The Admin build cards share one `BuildStatusCard` component.
- Each vote on a bill's Votes tab shows a chart of the yea, nay, present and not-voting share per party (`GET /api/v1/votes/{rollcall_id}/breakdown`); selecting a segment lists those members with links to their profiles.
- Bills page: a "Has votes" filter (`has_votes` on `GET /api/v1/bills/recent`) and a Votes column showing each bill's recorded vote count.

## 2026-10-18

### Changed

- Parties page language is now evidence-backed: each party shows the CRS subjects its bills carry more often than the other party's, plus phrases that must appear in at least 5 bills from 3 sponsors; clicking a phrase lists example bills. Plural and word-order variants are merged, rare member names are dropped from phrases, and a party or bipartisan group with fewer than 5 supported phrases shows no cloud instead of noise.
- Near-duplicate subjects (one is the other plus trailing words, e.g. "Housing and Community Development" and "... funding") are shown once.
- Approach summaries are written from subjects and sample bill titles rather than raw phrases, and avoid generic wording. Rebuild with `scripts/build_perspectives.py` to refresh stored results.

### Added

- Parties page (`/parties`, `GET /api/v1/parties`, `GET /api/v1/parties/topics/{id}`): the topics each party sponsors most per Congress, a per-party phrase cloud (bigrams and trigrams) with a one-sentence Ollama summary of each party's approach, and a "Bilateral Support" section for topics where at least a quarter of bills draw cosponsors from the other party. Procedural measures and ceremonial bills are excluded.
- `scripts/build_perspectives.py` builds and stores the analysis (`--congress` repeatable, `--all-topics`, `--dry-run`); learned cross-topic boilerplate, sponsor names and states are filtered from the phrases. Topic clusters ("Perspectives") are shown only when they pass the stability gate.

## 2026-10-17

### Added

- `make up`, `make down`, `make restart` and `make stack-status` (`scripts/stack.sh`) start or stop containers, Celery agents, the API and the frontend in one command; `ingest_launch_agent.sh stop` unloads the agents without removing their plists.

### Changed

- At most `ingest_max_concurrent_jobs` (2) ingest jobs run at once; further jobs are deferred and rechecked every `ingest_defer_seconds` (300s), so a few congresses finish instead of all crawling together on the shared API budget.

### Fixed

- Crash recovery asks the workers which jobs they are actually running before requeueing silent ones, so a laptop sleep no longer turns live ingest jobs into queued rows with duplicate messages; live jobs get their heartbeat refreshed instead.

## 2026-10-16

### Changed

- Ingest jobs are no longer failed after 6 hours: ingest tasks have a 5-day time limit (`celery_ingest_soft_time_limit`), and a task that does hit its soft limit retries in place instead of being marked failed and waiting behind other jobs.
- Running ingest jobs queue an index job every 100 new records (`ingest_partial_index_every`) instead of only when the attempt ends, so long jobs bank progress continuously and a retry or restart skips what is already indexed.

## 2026-10-15

### Fixed

- The admin ingest page's active-jobs table is now titled "Per Ingest Job" and notes that index jobs appear only in the Job Ledger, which counts every job kind.
- Ingest attempts that fail or hit the time limit now queue index jobs for the records they already fetched, so retries skip them instead of refetching the same bills every attempt (long-running congress jobs were looping without ever indexing anything).

## 2026-10-14

### Fixed

- Sparse historical API records no longer fail ingest: sponsors with blank `sponsorshipDate`/withdrawn dates or a null/missing `state`, recorded votes without a `url`, actions without `text`, and bill relationships identified by the Government Publishing Office now validate (about 2,900 items were being skipped).
- Crash recovery no longer requeues live long-running jobs: every running job now heartbeats its ledger row (`job_heartbeat_seconds`, 60s), so all kinds use the 15-minute stale cutoff and jobs stranded by a worker restart or kill are requeued within about 20 minutes.
- Coverage-gap planning treats queued, running and retrying windows as covered and no longer re-dispatches existing jobs, so waiting jobs are not duplicated against the API budget.
- Failed ingest jobs are requeued only when no ingest job is queued, running or retrying, so retries use idle API budget instead of competing with live jobs.
- Failure recovery and log trimming run on a dedicated `congress-maintenance` queue and worker, so saturated ingest workers can no longer starve the 5-minute recovery sweep.

## 2026-10-11

### Removed

- Admin ingest progress no longer calls Congress.gov on each page poll (it previously made uncached, unmetered requests that spent API budget); progress comes from the ledger only.
- Dead code found by a vulture audit and verified by AST/reference checks: unused response/meta models (`meta_models`, `data_types`, `consumer_models`), unused helpers and enums, and unused `Pipeline.run_*` and index-manager methods.
- Legacy local ingest CLIs `scripts/ingest.py`, `scripts/ingest_all.py` and `scripts/ingest_history.py` (they bypassed the job ledger and the shared rate budget), their tests, and the unused `cdm.services` package. Ingest unit tests import `cdm.ingest.runner` directly.

### Fixed

- `CDGClient` takes an injectable `sleeper`, so rate-limit backoff is tested with a recording fake instead of real waits.
- Ingest jobs now draw from one Redis-backed Congress.gov request budget (`SharedTokenBucket`, `INGEST_RATE_LIMIT_PER_HOUR` total) instead of one budget per job; concurrent jobs previously exceeded the API key's hourly limit and all stalled on 429 backoff.
- Integration tests are opt-in (`RUN_INTEGRATION_TESTS=1`) so a test run no longer spends API budget.

### Added

- Fresh-clone bootstrap: `.env.example`, `make env-init` (also run by `make local`) generates local secrets and links the compose env file, `make es-api-key` mints the OpenSearch API key; integration tests are skipped by default.
- Stale-bill refresh: `submit_ingest.py --refresh-stale` lists a Congress, compares each bill's list `updateDate` with the indexed `update_date`, and hydrates only changed bills or never-hydrated skeletons; admin progress targets just those bills.
- Record library: `--retain-records` upserts every fetched record into `data/record_library/congress-N/records.sqlite3` (latest write wins, outside job retention) for future reindexing.
- Admin ingest job table shows per-job speed (items/hour since start) and ETA, and a single `completed / total` progress indicator instead of the Observed/Target/Remaining columns.

- Topic page "Related Topics" chart: nearest topics by embedding-centroid similarity. Training now stores each topic's `centroid`; the current model was backfilled from its saved embeddings.
- Member profile "Legislative Topics" bars link to the topic page (`topic_id` added to member topic items).
- Topic-centered member graph: `GET /api/v1/graph/topic-neighborhood` centers on a metasubject, topic or CRS subject and shows its top sponsors with their collaboration/voting/topic links. The graph page has a "Centered on topics" mode with a picker.

### Fixed

- Admin ingest job table shows "Congress N" in the Scope column for jobs without a date window.

- `scripts/submit_ingest.py` accepts `--item-resources` so bills can be hydrated (bill detail fetches were silently skipped).

- Member graph no longer returns a 500 (shown as "Failed to fetch") when several seeds and a large limit push an edge query past the 10,000-result window.

### Changed

- Recounted missing legislative subjects per Congress (all of the 91st-107th, 117th-119th largely upstream gaps).
- Deleted archive directories of succeeded GovInfo jobs for the 118th and earlier (19 GB to 2.4 GB); ledger rows kept.
- README documents the topic model, metasubjects and archive retention.

## 2026-09-16

### Added

- Metasubject builder resolves duplicate names after naming: the largest group (or any override-pinned group) keeps the name and the rest are renamed by a second Ollama pass that sees example topics from every colliding group, with a deterministic fallback.

- Member graph metasubject overlay: `include_metasubjects` / `metasubjects_per_member` on `/graph/neighborhood` return each member's dominant metasubjects (from sponsored-bill assignments), with a "Show metasubjects" toggle and detail panels on the graph page.
- `SponsoredBillReader` shares the sponsored-bill lookup between the topic and metasubject overlay builders (constructor-injected).

- CRS subject tracking as a human-annotated complement to modeled topics:
  `GET /api/v1/subjects` aggregates legislative subjects and policy areas,
  `/bills/recent` accepts a `subject` filter, and member topic responses now
  include per-member subject/policy-area shares. Frontend: Topics page lists
  CRS subjects with counts, bill pages link subject badges to filtered bill
  lists, bills page gained a subject filter (URL-drivable via `?subject=`),
  and member profiles show a CRS Subjects breakdown.
- Fixed the govinfo BILLSTATUS parser never extracting legislative subjects:
  it looked for `<legislativeSubject>` elements, but the real feed nests them
  as `<legislativeSubjects><item><name>` — every hydrated bill had
  `legislative_subjects: []`. Already-processed packages need a manifest-forced
  re-parse to backfill subjects.
- GovInfo bulk downloads are now rate limited (`GOVINFO_RATE_LIMIT_PER_HOUR`,
  default 1,200 per worker process via a token bucket) after the unthrottled
  backfill drew connection-level throttling from govinfo.gov (SSL EOF, DNS
  resolution failures, 429s) and failed 4,061 package jobs.
- `scripts/relemmatize_indices.py` recomputes stale `*_lemma` fields in place
  for every index that declares lemma siblings, needed after the lemmatizer
  started dropping stop words.
- Topic API surface: `GET /api/v1/topics` and `/topics/{topic_id}` (topic list,
  time trend, representative bills), `GET /api/v1/bills/{bill_id}/topics`
  (per-bill topic labels), and `GET /api/v1/members/{bioguide_id}/topics`
  (topic share + per-quarter trend over the member's sponsored/cosponsored
  bills), all served from the latest model version in
  `congress-analysis-topics`. `MemberProfileResponse.topics` is now populated.
  Frontend: TopicsPage and TopicDetailPage render live model output, bill pages
  show topic badges, and member profiles show a Legislative Topics card with a
  topics-over-time breakdown.

- Discovery-phase BERTopic topic modeling: `cdm/utils/topic_modeler.py` wraps
  batch BERTopic (all-mpnet-base-v2 embeddings, bigram vectorizer with
  legislative-boilerplate stopwords) over bill titles + latest summaries, with
  `topics_over_time` for temporal trends and `transform` for assigning new
  documents. `scripts/train_topic_model.py` trains on the legislation index,
  saves versioned models under `models/topics/`, and writes topics,
  per-document assignments, and topics-over-time rows to the
  `congress-analysis-topics` index. Batch + periodic refit was chosen over
  online `partial_fit` (fixed cluster count, no outlier handling) because the
  corpus is bounded with a small daily trickle.

### Changed

- Resolved remaining pyright/ruff findings: typed `SimilarMember` construction, Pydantic aggregation models for the member subject overlay, `Self` return for `AgreementCounts.__iadd__`, and specs registry import ordering pinned with `isort: skip_file`.

- Typing sweep: `JsonObject`/`JsonValue` (covariant) and `Elasticsearch` client types replace most `dict[str, Any]`/`Any` in ingest, store, models, and job code; Elasticsearch responses are read via `.body`; `JobStore` returns typed `JobRow`/`PrunedJob`.
- `cdm/data_collection` helpers are classes: `UrlIdParser`, `CanonicalIdBuilder`, `PaginationResolver`, `IdStrategyApplier` (injected into `CDGClient`), and `SpecRegistry` (module aliases kept for spec registration).

- Worker code converted from module functions to injected classes:
  `cdm/workers/tasks.py` is now only thin Celery wrappers; logic lives in
  `IngestJobRunner`, `GovInfoPackageRunner`, `GovInfoBatchRunner`,
  `IndexJobRunner`, `ReconciliationRunner`, the planners (`DailyIngestPlanner`,
  `CoverageGapPlanner`, `StaticRefreshPlanner`), `JobRecoveryService`,
  `RetentionService`, `JobDispatcher`, and `JobSubmitter`, wired by
  `WorkerContainer` (`cdm/workers/runtime.py`). Job payloads are Pydantic
  models (`cdm/jobs/payloads.py`) that serialize to the same JSON, so ledger job
  ids are unchanged. `submit_job` and `index_streams` were replaced by
  `JobSubmitter.submit` and `StreamIndexer`; the unused
  `cdm/store/redis_indexing.py` was removed. Recovery now routes every job kind
  to its own task and queue (reconcile jobs were previously sent to the
  GovInfo task).
- Typed ledger rows (`JobRow`, `CoverageRow`) and JSON aliases
  (`cdm/utils/json_types.py`) replace `dict[str, Any]` in the job store and
  Redis stream code.

- Transient-error detection for worker jobs now unwraps
  `GovInfoDownloadError.__cause__` (requests SSL/connection/timeout errors were
  previously classified permanent), and the failed-job recovery sweep
  recognizes throttling signatures (`max retries exceeded`, `failed to
  resolve`, `sslerror`, `disk i/o error`) as retryable — the 4,061 failed
  backfill jobs requeue automatically.
- Topic modeling now runs on lemma fields: `build_topic_documents` prefers
  `title_lemma`/summary `text_lemma` for the c-TF-IDF vectorizer while keeping
  raw text for sentence embeddings (embedders degrade on lemmatized input).
- Fixed ~10-15s of overhead on every Celery task: each task constructed a
  fresh `JobStore`, whose init re-registered ingest windows for every ingest
  job row under an exclusive cross-process file lock — six workers serialized
  behind it, so even a no-op task took ~12s. The store is now cached per
  worker process and the init reconciliation is set-based (only repairs
  jobs with missing window rows plus one bulk status sync).
- GovInfo bulk backfill traffic (batch fan-out and package jobs) moved to a
  dedicated `congress-bulk` Celery queue; the ingest worker now consumes
  `congress-ingest,congress-bulk` round-robin. Previously ~83k backfill
  messages shared one FIFO queue with operational tasks, so the daily sweep,
  coverage-gap, retention, and `recover_failed_ingest_jobs` messages sat
  behind the entire backlog — beat kept sending recovery tasks that were
  never consumed, leaving crashed ingest jobs stuck in "running".
- Admin page now shows real backfill progress: a GovInfo bulk backfill card
  with a progress bar, package counts, trailing-hour throughput, and an
  estimated completion time, plus progress bars for the overall ingest window
  and each active job. The progress endpoint no longer enumerates every
  queued GovInfo package as an "active job" (211k rows with a COUNT query
  per batch every 10 seconds — it hammered the jobs SQLite the workers write
  to); the backfill is aggregated in two GROUP BY queries instead.
- Launchd ingest worker concurrency raised from 2 to 6: the two long-running
  daily API-ingest tasks were pinning both slots, starving the queued GovInfo
  bulk package tasks.

## 2026-09-15

### Changed

- Lemma fields are now reserved for semantically meaningful free text:
  legislation title/full text/summaries/notes/amendment purpose+description,
  amendment purpose/description, nomination description, treaty topic, and
  CRS report title/summary. Names, committee names, related-bill titles, and
  formulaic action strings dropped their `.lemma` multi-fields (keyword-only).
  `full_text` is now lemmatized into a searchable `full_text_lemma` sibling
  and carried through the version-ranked bill-text merge script; bill search
  queries `full_text_lemma` instead of `latest_action_text_lemma`, member
  search dropped its `name_lemma` clause, and the lemmatizer truncates inputs
  at spaCy's `max_length` so huge bill texts can't fail the pipeline.
  Mappings pushed live (additive) and workers restarted.
- Frontend surfaces the full indexed record set: bill detail now returns and
  renders action history, cosponsors, summaries, titles, text versions,
  committees, related bills, and the bill-text version code; member profiles
  now include honorific, birth/death years, current-member status, contact
  details (website, office, phone), leadership roles, and the full service
  history; the admin page gained a live system-status panel (new
  `/admin/system-status` endpoint) showing per-index document counts and job
  ledger counts by kind and status.
- Bill text now lives on the bill document: `bulk_upsert` converts GovInfo
  BILLS records into version-ranked scripted updates on the parent
  `bill:{congress}:{type}:{number}` document (later lifecycle stages win:
  `ih` → `enr`; API-hydrated text is never overwritten). The 24 existing
  `bill-text:*` child documents were merged onto their parents and deleted,
  the backend's child-doc fallback was removed, and the legislation mapping
  gained `full_text_version_code`/`full_text_version_rank` (pushed live).
- Documentation refresh: new C4-style Mermaid diagrams under
  `documentation/diagrams/` (system context, ingest→indexing→search data
  flow, application components, data model); worker-architecture.mmd updated
  for the GovInfo live-alias merge; README rewritten to cover the GovInfo
  bulk backfill path and link the diagram set.

- Bill backfill switched from the rate-limited Congress.gov API to GovInfo
  bulk data (unmetered): the GovInfo BILLSTATUS/BILLSUM parsers now emit
  snake_case fields matching the API hydration path and the legislation
  mapping (`introduced_date`, `latest_action.action_date`,
  `sponsors[].bioguide_id/full_name`, `policy_area`, `subjects
  .legislative_subjects`, committee `system_code`, summary
  `action_date/action_desc/version_code`), so bulk records merge cleanly onto
  the same documents. `queue_govinfo_bulk.py` no longer requires
  `--staging-version` — omitting it merges into the live alias. Queued
  BILLSTATUS+BILLSUM+BILLS for congresses 116–119 (~211k packages) and
  cancelled the four API hydration backfill jobs they supersede. Removed the
  completed one-time `scripts/migrate_jsonl_to_sqlite.py` and stale `data/`
  checkpoint directories.

### Fixed

- Pipeline audit follow-ups: hydrated bill items carried a
  `:{introduced_date}` id suffix from the ingest runner, so they indexed as
  duplicates instead of upserting over their skeleton list records — the
  indexer now canonicalizes bill ids (24 existing duplicates merged and
  removed). The legislation mapping gained `sponsors`, `policy_area`,
  `introduced_date`, `latest_action`, `type`, `reference_id`, and
  `version_code` (all previously unqueryable under `dynamic: false`, which
  made the `policy_area.name`/`sponsors.full_name` search clauses dead code);
  pushed live in place. Cancelled the four stale historical bill jobs
  (superseded by the hydration backfill). Queued a historical treaty backfill
  — the treaty index was empty because treaties only ever ran in 2-day daily
  windows.
- Bill hydration never ran through the worker pipeline: `Pipeline` ignored
  `fetch_items=True` for bills because `fetch_items_default=False` always won,
  so every indexed bill was a skeleton (no sponsors, actions, subjects,
  summaries, or text). New `PipelineConfig.item_resources` override lets
  payloads opt specific large resources into item fetch; daily, coverage-gap,
  and full-ingest payloads now pass `item_resources: ["bill"]`. Hydration
  backfill jobs queued for congresses 116–119.
- Bill detail API now falls back to the latest GovInfo `bill-text:` record
  (ranked by text-version lifecycle) when the bill document has no inline
  `full_text`.
- Coverage-gap ingest jobs now pass the current Congress, matching daily
  ingest. Previously they hit the bare `/v3/bill?fromDateTime=...` endpoint,
  which returns records from *any* congress touched by Congress.gov metadata
  backfills — ~16,000 bills from congresses 91–112 (e.g. 1978's SJRES 105 with
  a 2026 updateDate) leaked into the index this way. Existing old records are
  retained.

## 2026-09-14

### Added

- Unified member activity: amendments now index flattened
  `sponsor_bioguide_ids` / `cosponsor_bioguide_ids` (plus newly mapped
  `purpose` and `submitted_date`), and all 128,750 existing amendment docs were
  backfilled in place. New `GET /api/v1/members/{bioguide_id}/activity`
  endpoint merges bill and amendment activity (sponsor/cosponsor detection,
  per-type counts, type filter, pagination), and the member profile page gained
  an "All Activity" section with document-type filter and paging.
- spaCy lemmatization (`en_core_web_md`) for search: the mappings loader now
  injects a `{field}_lemma` sibling (whitespace analyzer) for every text field
  declaring a `.lemma` multi-field, `to_document` populates the siblings at
  index time (including nested fields like `actions.text`), and bill/member
  search queries lemmatize the user query and match the new fields. Query-time
  lemmatization degrades gracefully when the model is unavailable; index-time
  lemmatization fails loudly. Mapping additions were pushed in place to all 19
  live indices (existing docs gain lemmas as they are re-indexed).

### Fixed

- `IndexManager.ensure_aliases` (invoked by every index-job `create(...,
  exists_ok=True)`) no longer moves aliases that already exist — it only adds
  missing ones. Previously any routine index job could silently steal the
  read/write aliases back to the bare index, undoing a versioned migration's
  alias flip.
- Rebuilt `congress-legislation` from the canonical spec: the live index had
  drifted to `actions.source_system: keyword` while the spec (and all
  documents produced by ingest) use an object (`name`/`code`), causing
  `document_parsing_exception` failures for every bill with actions. All
  25,350 documents and both aliases were preserved; the two index jobs that
  failed on the bad mapping were requeued and succeeded.
- Pushed additive mapping updates (lemma multi-fields, `_meta.mapping_version`
  stamps) in place to the 18 remaining indices; a full audit now reports zero
  drift between live mappings and `documentation/opensearch_mappings.yaml`.
- Replaced the four failed index jobs targeting the deleted
  `congress-legislation-v118` staging index with live-alias replays (archive
  fallback), all succeeded; cancelled the archiveless legacy bill index job as
  superseded by the historical congress-scoped re-ingest.

### Added

- Added a daily retention maintenance task: prunes succeeded/cancelled jobs
  older than `RETENTION_DAYS` (default 30) from the ledger, deletes their
  Redis record streams and per-job archive directories, removes orphaned
  streams, and vacuums SQLite. Coverage history (`ingest_windows`) is always
  preserved so gap scheduling and future historical backfills are unaffected,
  and jobs referenced by unfinished index jobs are protected until those
  resolve.
- Index jobs now fall back to replaying the durable per-job archive when the
  Redis stream no longer holds the expected records (Redis restart or maxlen
  eviction), healing the "Indexed 0 records, expected N" failure class
  automatically.
- Cancelling a job now stops its in-flight run: the ingest progress callback
  polls the job ledger about once a minute and raises `IngestCancelledError`,
  which propagates through the item-fetch pool and ends the task without a
  retry instead of burning API budget until the soft time limit.

### Fixed

- Terminal job-store updates (`mark_succeeded`/`mark_failed`) no longer
  overwrite an ingest window that was cancelled while an attempt was still
  in flight; cancelled coverage windows stay cancelled.
- Cancelled the redundant `2022-11-06 → 2023-11-05` date-window job whose
  coverage fully overlaps the Congress 117/118 congress-scoped historical
  jobs, freeing shared API budget.
- Fixed historical ingest resume never skipping archived items: list-cache
  payloads are snake_case model dumps but were validated without `by_name`,
  silently dropping alias-only fields such as `introduced_date` and
  `latest_action`; archive record ids also carried datetime suffixes that
  never matched date-only list identities. Every retry refetched all items
  from scratch, which is why large historical jobs repeatedly exhausted the
  six-hour task limit.
- Added HTTP timeouts to bill and amendment full-text fetches; a dead
  connection previously blocked an ingest thread in a socket read
  indefinitely, stalling historical jobs without failing them.
- Made `SoftTimeLimitExceeded` failures retryable by automatic recovery. Now
  that resume dedupe banks progress across attempts, timed-out historical
  jobs converge instead of restarting from zero.
- Fixed `schedule_coverage_gaps` crashing with a naive/aware datetime
  comparison when completed coverage windows mixed timestamp formats.
- Automatic recovery now redispatches ingest jobs that remain queued in SQLite
  for more than 24 hours without a broker delivery, repairing the stranded-job
  state caused by interrupted worker or RabbitMQ handoffs.

## 2026-09-13

### Added

- Added macOS launchd supervision for the ingest worker, OpenSearch index
  worker, and Celery Beat. `make services` now installs and starts all three
  agents, while `make ingest-service-status` reports their state.
- Added persistent RabbitMQ configuration with a seven-day consumer
  acknowledgement timeout so historical tasks can survive extended laptop
  sleep and resume through durable job/archive recovery.

### Changed

- Updated the README and operations documentation to distinguish unattended
  launchd operation from foreground development commands and to prevent
  duplicate workers or Beat schedulers.
- Moved ingest activity classification and heartbeat timestamps into the
  backend's durable progress response, simplifying the admin page to display
  worker-owned state.

### Fixed

- Hardened job claiming, terminal-state protection, stale-job recovery, and
  archive/checkpoint resumption so interrupted workers do not overwrite
  cancelled jobs or repeat completed records.
- Accepted nullable or missing fields present in real Congress.gov bill
  payloads and corrected the OpenSearch mapping for structured
  `actions.source_system` values.

## 2026-09-04

### Fixed

- RabbitMQ backlog explosion: orphan-job recovery now claims stranded jobs
  atomically, caps recovery batches, and refreshes requeue timestamps so a
  crashed worker can no longer cause runaway duplicate redispatch. Lowered
  `RABBITMQ_PREFETCH` default from 200 to 10.
- `cdm/store/index_manager.py` re-parsed the OpenSearch mappings YAML from
  disk on every document validated during indexing; `load_definitions()` is
  now cached with `@lru_cache`.
- `cdm/jobs/store.py` had two near-duplicate atomic job-claim methods
  (`mark_running`/`claim_running`) that could drift; consolidated into one
  `mark_running(job_id, *, update_windows=True)`.
- `cdm/jobs/store.py` list/query methods (`stale_active`, `stale_queued`,
  `failed`, `queued`, `jobs`) had an N+1 query pattern (select ids, then
  `get()` each in a loop); now fetch full rows in a single query.
- `cdm/data_collection/client.py` retried HTTP 429 responses unboundedly
  (up to 1-hour sleeps, no attempt cap) while 5xx errors were capped; added
  `max_rate_limit_attempts` so rate-limit retries also give up and raise.
- `scripts/queue_full_ingest.py` dispatched a full historical plan
  (~2,000 jobs) to Celery in one unthrottled loop; added `--batch-size`/
  `--batch-delay` to pace dispatch.
- Unit test suite took ~3 minutes because ingest fixture tests exercised the
  real client rate-limit sleep (~0.72s per simulated API call, uncapped by
  test mocks). Added `tests/unit/conftest.py` to neutralize it; suite now
  runs in under 3 seconds (202 tests).
- `cdm/ingest/archive.py`, `cdm/ingest/govinfo.py`, and
  `cdm/backend/services/admin_service.py` used raw `sqlite3` connections and
  hand-written SQL alongside the rest of the codebase's SQLAlchemy Core
  usage; migrated to SQLAlchemy for consistency and to fix a PRAGMA
  multi-statement `executescript` call that isn't portable across drivers.
- `cdm/backend/services/admin_service.py` didn't recognize `govinfo_bulk`
  jobs (only `govinfo_bulk_batch`) when reporting active ingest progress,
  undercounting in-flight GovInfo package jobs in the admin UI.
- **Git tracked the docs directory as `Documentation/` (capital D) while
  every reference in code and docs used lowercase `documentation/`**
  (`cdm/store/index_manager.py`'s OpenSearch mappings loader,
  `tools/swagger_to_endpoint_specs.py`). Invisible on macOS's
  case-insensitive filesystem, but a fresh checkout on a case-sensitive
  filesystem (Linux CI, Docker, most production servers) would materialize
  `Documentation/` and silently break OpenSearch index creation. Renamed the
  tracked directory to `documentation/` to match.

### Removed

- Dead code with zero usages anywhere in the codebase, confirmed via
  workspace-wide search and a full test-suite re-run after deletion:
  `cdm/data_collection/collector.py`, `cdm/links/resolver.py`,
  `cdm/search/client.py`.
- The Streamlit dashboard (`cdm/streamlit/`), superseded by the React/Vite
  frontend under `frontend/app/`.
- `INGEST_CHECKLIST.md`, superseded by `README.md`'s Operations section.
- `cdm/backend/api/schemas/` — an entire package of re-export-only modules
  (`members.py`, `search.py`, `states.py`) with no consumers anywhere in the
  codebase; discovered via `ruff`'s `F401` unused-import check.

### Chores

- Fixed all `ruff check` findings repo-wide (unused imports, import
  ordering, an unnecessary `datetime` timezone replacement in
  `cdm/ingest/runner.py`); `ruff check .` and `compileall` are clean.

### Changed

- `scripts/health_check.py` and `scripts/monitor_ingest_progress.py` updated
  to match the current job/coverage schema.
- `frontend/app/src/pages/AdminIngestPage.tsx` simplified to match the
  updated admin ingest-progress API shape.

## 2026-08-22

### Added

- Automatic recovery of transient ingest failures through a Celery Beat task
  that runs every 10 minutes.
- Daily incremental ingestion with a two-day overlap, UTC date boundaries,
  current-Congress selection, and resource-scope-aware query parameters.
- A resource scope catalog that prevents unsupported date filters from being
  sent to static or global Congress.gov endpoints.
- Restart-safe JSONL/JSON-array migration tooling with bounded-memory parsing,
  throttling, progress reporting, integrity verification, and delete-after-
  success behavior.

### Changed

- Replaced legacy JSONL and large JSON-array archives with compressed,
  deduplicated SQLite record archives and list-page caches.
- List-page cache writes now use one SQLite transaction per page, reducing
  connection and commit overhead during large backfills.
- Transient HTTP, timeout, and connection failures retry with capped
  exponential backoff without a fixed terminal retry count. Non-transient
  failures retain bounded retry behavior.
- Corrected resource metadata: amendments and house votes are static/global;
  laws are the Congress-path-scoped resource.
- Removed the legacy whole-file checkpointed paginator; `IngestRunner` now
  owns checkpoint, cache, deduplication, and fallback behavior.

### Verification

- Migrated 140 legacy files containing 734,560 item rows.
- Verified 339 SQLite databases with `PRAGMA integrity_check`.
- Removed legacy migration sources and SQLite sidecar files after verification.
- Full unit suite passes: 128 tests.

## 2026-08-09

### Added

- Durable SQLite job records with idempotent submission and lifecycle status.
- RabbitMQ/Celery worker tasks for ingest and OpenSearch indexing.
- Redis Streams as the primary ingest-to-index handoff, with consumer-group
  recovery and acknowledge-after-bulk semantics.
- Celery Beat scheduling for overlapping daily ingestion windows.
- Bounded retry/backoff, late acknowledgements, and worker-loss requeue.
- `scripts/submit_ingest.py`, `make worker`, and `make beat` operational commands.
- Worker architecture diagram and operational documentation.

### Fixed

- Forwarded date-window arguments through the legacy ingest CLI wrapper.
- Made the local macOS worker command use Celery's `solo` pool to avoid
  Objective-C fork-safety crashes.
- Completed the Ruff and Pylance cleanup across production modules, scripts,
  tools, and tests, including explicit exception handling and typed Pydantic
  defaults.

### Changed

- Centralized endpoint HTTP methods and identifier-reference sources as string
  enums while preserving existing serialized values.
- Added a smoke-tested full-ingest planner with historical date windows,
  congress-scoped jobs, and idempotent queue submission.
- Added per-job, per-attempt durable archives for fetched list and item records,
  with durable persistence before indexing.