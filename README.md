# Apify Actors: Examples, MCP Config & n8n Workflows

Companion code examples, Model Context Protocol (MCP) client configuration, and n8n Slack alert templates for three Pay-Per-Event (PPE) Actors hosted on Apify Store under [`manganese`](https://apify.com/manganese).

All three Actors call structured public JSON APIs or parse direct document downloads on lightweight CPU containers—no headless browsers, no residential proxy fees, and `$0` Actor start fees.

## Hosted Actors Overview

| Icon | Actor | What It Does | Pay-Per-Event Pricing |
| :---: | :--- | :--- | :--- |
| <img src="assets/icons/icon_multi_ats.png" alt="Multi-ATS Hiring Signals" width="36" /> | **[manganese/multi-ats-hiring-signals](https://apify.com/manganese/multi-ats-hiring-signals)** | Queries, filters, and diffs public job postings across **Greenhouse**, **Ashby**, and **Lever v0** (US + EU) from company domains, board URLs, or `ats:slug` IDs. | **$0** start<br>**$0.0025** / matched new job<br>**$0.005** / first-time domain detected (cached thereafter) |
| <img src="assets/icons/icon_rag_doc_parser.png" alt="RAG Document & Table Parser" width="36" /> | **[manganese/rag-document-table-parser](https://apify.com/manganese/rag-document-table-parser)** | Parses public **PDF, DOCX, XLSX, PPTX, EPUB, CSV, HTML, and TXT** URLs into Markdown, table JSON arrays, and page-attributed `tiktoken` (`cl100k_base`) chunks. | **$0** start<br>**$0.004** / parsed doc (`<= 50` pages)<br>**$0.003** / extra 50-page block<br>**$0** on `NEEDS_OCR` scanned PDFs |
| <img src="assets/icons/icon_fmcsa.png" alt="FMCSA Carrier Safety Triggers" width="36" /> | **[manganese/fmcsa-carrier-safety-triggers](https://apify.com/manganese/fmcsa-carrier-safety-triggers)** | Monitors newly registered active motor carriers (`triggers` mode) or enriches USDOT/MC/company lists (`lookup` mode) from public **U.S. DOT / FMCSA Socrata** tables with 24-month inspection and crash counts. | **$0** start<br>**$0.004** / enriched carrier (`lookup`)<br>**$0.006** / filtered trigger lead (`triggers`)<br>PII-safe default (`includeContactPii: false`) |

## Repository Structure

```text
.
├── assets/icons/
│   ├── icon_multi_ats.png
│   ├── icon_rag_doc_parser.png
│   └── icon_fmcsa.png
├── examples/
│   ├── multi_ats_hiring_signals.py     # Python (httpx) job board query & filter
│   ├── multi_ats_hiring_signals.mjs    # Node.js 18+ (built-in fetch) delta check
│   ├── rag_document_parser.py          # Python two-tier RAG triage (OK vs NEEDS_OCR)
│   └── fmcsa_carrier_triggers.mjs      # Node.js 18+ FMCSA new-fleet triggers (PII-safe, onlyNew)
├── mcp/
│   └── mcp_client_config.json          # Claude Desktop / Cursor config for https://mcp.apify.com
├── n8n/
│   ├── multi-ats-hiring-signals-slack.json
│   └── fmcsa-new-dot-alerts-slack.json
├── .gitignore
├── LICENSE
└── README.md
```

---

## Quickstart

### 1. Set `APIFY_TOKEN`

Create or copy an API token from [Apify Console -> Settings -> Integrations](https://console.apify.com/settings/integrations) and export it in your shell:

```bash
# macOS / Linux
export APIFY_TOKEN="<YOUR_APIFY_TOKEN>"
```

```powershell
# Windows PowerShell
$env:APIFY_TOKEN = "<YOUR_APIFY_TOKEN>"
```

> Apify's free tier includes **$5/month** in platform credits, which covers roughly 2,000 hiring signals, 1,250 parsed documents (`<= 50` pages), or 833–1,250 FMCSA carrier records per month. You can append `?maxTotalChargeUsd=0.25` to any REST API run URL to enforce a hard per-run spend ceiling.

---

### 2. Run via Apify REST API

Every Actor can be called synchronously over HTTPS via `/v2/acts/manganese~<actor-name>/run-sync-get-dataset-items`, returning the JSON dataset array directly in the HTTP response. Passing the token in the `Authorization: Bearer` header keeps secrets out of URL query logs.

#### Python (`httpx`)

```bash
pip install httpx
python examples/multi_ats_hiring_signals.py
python examples/rag_document_parser.py
```

Minimal inline call:

```python
import os
import httpx

token = os.environ["APIFY_TOKEN"]

resp = httpx.post(
    "https://api.apify.com/v2/acts/manganese~rag-document-table-parser/run-sync-get-dataset-items",
    headers={"Authorization": f"Bearer {token}"},
    params={"maxTotalChargeUsd": "0.25"},
    json={
        "urls": [
            "https://raw.githubusercontent.com/jsvine/pdfplumber/stable/examples/pdfs/background-checks.pdf"
        ],
        "chunkSizeTokens": 512,
        "chunkOverlapTokens": 64,
        "extractTables": True,
        "includeMarkdown": False,
        "includeChunks": True,
    },
    timeout=180.0,
)
resp.raise_for_status()

for doc in resp.json():
    print(doc["status"], doc["detectedFormat"], doc["pageCount"], len(doc["tables"]), len(doc["chunks"]))
```

#### Node.js 18+ (built-in `fetch`, zero npm packages)

```bash
node examples/multi_ats_hiring_signals.mjs
node examples/fmcsa_carrier_triggers.mjs
```

Minimal inline call:

```javascript
const token = process.env.APIFY_TOKEN;
if (!token) throw new Error("Missing APIFY_TOKEN environment variable");

const res = await fetch(
  "https://api.apify.com/v2/acts/manganese~multi-ats-hiring-signals/run-sync-get-dataset-items?maxTotalChargeUsd=0.25",
  {
    method: "POST",
    headers: {
      Authorization: `Bearer ${token}`,
      "Content-Type": "application/json",
    },
    body: JSON.stringify({
      targets: ["greenhouse:figma", "ashby:linear", "lever:ro"],
      keywords: ["Security", "Infrastructure"],
      excludeKeywords: ["intern"],
      onlyNew: false,
      maxJobsPerBoard: 5,
      includeDescription: false,
    }),
  },
);

if (!res.ok) throw new Error(`HTTP ${res.status}: ${await res.text()}`);
const jobs = await res.json();
console.log(`Matched ${jobs.length} postings:`, jobs);
```

---

### 3. Run via Hosted MCP Server (`https://mcp.apify.com`)

Apify's hosted MCP endpoint exposes all three Actors over Streamable HTTP without running a local container. Copy [`mcp/mcp_client_config.json`](mcp/mcp_client_config.json) into your **Claude Desktop** (`claude_desktop_config.json`) or **Cursor** (`.cursor/mcp.json`) settings and replace `<YOUR_APIFY_TOKEN>`:

```json
{
  "mcpServers": {
    "apify-manganese-actors": {
      "url": "https://mcp.apify.com?actors=manganese/multi-ats-hiring-signals,manganese/rag-document-table-parser,manganese/fmcsa-carrier-safety-triggers",
      "headers": {
        "Authorization": "Bearer <YOUR_APIFY_TOKEN>"
      }
    }
  }
}
```

**Context-window tips for MCP tool calls:**
- **`multi-ats-hiring-signals`**: Leave `includeDescription: false` (default) when scanning multiple boards so dozens of postings fit cleanly inside context limits. Set `includeDescription: true` only when you need plain-text role bodies (capped at 4,000 characters).
- **`rag-document-table-parser`**: Set `includeChunks: false` when an agent wants full `markdown` + `tables` for direct reading, or set `includeMarkdown: false` when storing pre-split `chunks` so the document text is not returned twice.
- **`fmcsa-carrier-safety-triggers`**: Use `mode: "lookup"` for specific `dotNumbers` / `mcNumbers` / `companyNames`, keep `includeContactPii: false`, and set `maxItems` (e.g. `10`–`25`).

---

### 4. Run via n8n (`@apify/n8n-nodes-apify`)

Two ready-to-import workflow JSON files live in [`n8n/`](n8n/):

1. **[`n8n/multi-ats-hiring-signals-slack.json`](n8n/multi-ats-hiring-signals-slack.json)** — Runs weekly against target company domains and ATS slugs with `onlyNew: true`, filtering out empty runs before posting newly opened roles to `#buying-signals` in Slack.
2. **[`n8n/fmcsa-new-dot-alerts-slack.json`](n8n/fmcsa-new-dot-alerts-slack.json)** — Runs daily at 08:00 in `triggers` mode for newly added active carriers (`states: ["TX", "FL"]`, `2`–`20` power units, `includeContactPii: false`, `onlyNew: true`) and posts carrier details plus 24-month inspection, out-of-service, and crash totals to `#carrier-alerts`.

**Setup steps in n8n:**
1. Install the official **`@apify/n8n-nodes-apify`** community node (or enable verified community nodes on n8n Cloud).
2. Import either JSON file via **Workflows -> Import from File**.
3. Attach your **Apify API** credential and **Slack API** credential in the flagged nodes, and set your target Slack channel.
4. **Seed your delta baseline**: Execute the workflow once manually (disable the Slack node on run #1 if you do not want currently open roles or current 7-day registrations posted). The named Apify Key-Value Store (`stateStoreName`) records current IDs so subsequent scheduled runs emit and bill only newly discovered records.

For **`manganese/rag-document-table-parser`** in n8n, call `Run actor and get dataset` with your document URL batch (`includeMarkdown: false`, `includeChunks: true`), then add a **Switch** node on `$json.status`:
- `OK` -> Split Out `chunks` -> Embed & upsert to pgvector / Qdrant / Pinecone.
- `NEEDS_OCR` *(billed `$0`)* -> Send `$json.url` to your OCR or Vision worker queue.
- `ERROR` *(billed `$0`)* -> Log `$json.url` and `$json.error`.

---

## When NOT to Use

Each Actor has strict scope boundaries by design:

- **`multi-ats-hiring-signals`**:
  - Queries unauthenticated public JSON board endpoints for **Greenhouse**, **Ashby**, and **Lever v0** (US + EU) only. Do **not** use for LinkedIn, Indeed, Glassdoor, Workday, iCIMS, Taleo, SmartRecruiters, or OAuth-protected private Lever `v1` endpoints.
  - Emits corporate job metadata only. Do **not** use if you are looking for recruiter emails, hiring manager names, or personal contact data.
- **`rag-document-table-parser`**:
  - Deterministic CPU parser (`pymupdf`, `python-docx`, `openpyxl`, `python-pptx`, `beautifulsoup4`, `tiktoken`)—**not** an OCR engine and **not** a headless browser.
  - Scanned or image-only PDFs averaging fewer than `20` non-whitespace characters per page return `status: "NEEDS_OCR"` at **$0 charge**; pair it with an OCR fallback for scanned paper archives.
  - Do **not** use on client-rendered JavaScript SPAs, password-encrypted files, legacy binary `.doc` / `.xls` / `.ppt` formats, private network URLs, or files exceeding `15 MB`.
- **`fmcsa-carrier-safety-triggers`**:
  - Joins four public U.S. DOT Socrata tables (`az4n-8mr2`, `kjg3-diqy`, `fx4q-ay7w`, `aayw-vxb3`). Do **not** use if you require private or official FMCSA **CSA BASIC percentile scores** (`kjg3-diqy` is a monthly registration/mileage census input table, and `safetySummary` reports raw empirical inspection and crash counts).
  - Do **not** use to verify active insurance policy binders or BOC-3 filings, which reside in separate FMCSA Licensing & Insurance tables.

---

## Cost, Architecture & Privacy Notes

- **Zero proxies**: None of the three Actors use residential or datacenter proxy pools. All requests go directly to public APIs (`boards-api.greenhouse.io`, `api.ashbyhq.com`, `api.lever.co`, `data.transportation.gov`) or user-supplied public document URLs.
- **Zero start fees & `$0` empty/triage runs**:
  - Scheduled `onlyNew: true` checks that find zero new jobs or zero new USDOT numbers cost **$0** in event fees.
  - `NEEDS_OCR` scanned PDFs, `ERROR` records, unmatched lookups, HTTP `4xx`/`5xx` responses, and filtered-out items cost **$0** in event fees.
  - Delta state (`onlyNew`) updates only after an item is charged and pushed to the dataset, so hitting a `maxTotalChargeUsd` budget limit mid-run never silently marks un-emitted records as seen.
- **Privacy, SSRF & archive guards**:
  - **`fmcsa-carrier-safety-triggers`** sets `includeContactPii: false` by default, stripping `cell_phone`, `email_address`, `fax`, and sole-proprietor (`power_units <= 1`) home street addresses and direct phone numbers before dataset output. Users who explicitly opt into `includeContactPii: true` are responsible for complying with TCPA, DNC, CAN-SPAM, and CCPA/CPRA rules. (For higher Socrata throughput, pass a free `data.transportation.gov` App Token via `socrataAppToken`.)
  - **`rag-document-table-parser`** parses document bytes strictly in memory (never written to disk or Key-Value Stores), pins resolved public IPs at TCP dial time to block DNS-rebinding SSRF, and enforces two-layer ZIP-bomb decompression caps on `.docx`, `.xlsx`, `.pptx`, and `.epub` archives. Only submit URLs you are authorized to download and process.
  - **`multi-ats-hiring-signals`** enforces DNS and per-redirect-hop private-IP SSRF checks whenever `/careers` HTML fallback detection is enabled.

## License

Released under the [MIT License](LICENSE).
