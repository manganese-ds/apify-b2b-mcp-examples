/**
 * Query and diff Greenhouse, Ashby, and Lever v0 job boards via Apify REST API.
 *
 * Actor: https://apify.com/manganese/multi-ats-hiring-signals
 * Runtime: Node.js 18+ (uses built-in fetch, zero external dependencies)
 * Environment:
 *   APIFY_TOKEN  Apify API token (required)
 */

const ACTOR_SYNC_URL =
  "https://api.apify.com/v2/acts/manganese~multi-ats-hiring-signals/run-sync-get-dataset-items";

async function main() {
  const token = process.env.APIFY_TOKEN?.trim();
  if (!token) {
    console.error("Error: set the APIFY_TOKEN environment variable first.");
    process.exitCode = 1;
    return;
  }

  const input = {
    // Accepts plain domains ("linear.app"), direct ATS URLs, or "ats:slug"
    targets: ["greenhouse:figma", "ashby:linear", "lever:ro"],
    keywords: ["Engineer", "Security", "RevOps"],
    excludeKeywords: ["intern", "contract"],
    departments: [],
    remoteOnly: false,
    // Set onlyNew: true on recurring schedules so already-seen jobIds cost $0
    onlyNew: false,
    stateStoreName: "multi-ats-hiring-signals-state",
    maxJobsPerBoard: 5,
    includeDescription: false,
  };

  const url = new URL(ACTOR_SYNC_URL);
  url.searchParams.set("maxTotalChargeUsd", "0.25");

  const res = await fetch(url, {
    method: "POST",
    headers: {
      Authorization: `Bearer ${token}`,
      "Content-Type": "application/json",
    },
    body: JSON.stringify(input),
    signal: AbortSignal.timeout(180_000),
  });

  if (!res.ok) {
    const body = await res.text();
    throw new Error(`Apify API error (HTTP ${res.status}): ${body}`);
  }

  const jobs = await res.json();
  if (!Array.isArray(jobs) || jobs.length === 0) {
    console.log("No new matching job postings ($0.00 event charge).");
    return;
  }

  console.log(`Received ${jobs.length} matched job signals:\n`);
  for (const job of jobs) {
    const remote = job.isRemote ? " [Remote]" : "";
    const pay = job.compensation ? ` | ${job.compensation}` : "";
    console.log(
      `- [${job.company} / ${job.ats}] ${job.title}${remote}${pay}\n` +
        `  Location: ${job.location ?? "n/a"} | Published: ${job.publishedAt ?? "n/a"}\n` +
        `  ${job.jobUrl}`,
    );
  }
}

main().catch((err) => {
  console.error(err.message || err);
  process.exitCode = 1;
});
