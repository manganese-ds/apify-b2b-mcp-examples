/**
 * Monitor newly registered active U.S. DOT motor carriers via Apify REST API.
 *
 * Runs manganese/fmcsa-carrier-safety-triggers in "triggers" mode with:
 *   - includeContactPii: false (strips cell/email/fax and sole-proprietor home street/phone)
 *   - onlyNew: true            (persists seen USDOTs in stateStoreName; $0 on quiet runs)
 *   - 24-month empirical roadside inspection (fx4q-ay7w) & crash (aayw-vxb3) counts
 *
 * Actor: https://apify.com/manganese/fmcsa-carrier-safety-triggers
 * Runtime: Node.js 18+ (uses built-in fetch, zero external dependencies)
 * Environment:
 *   APIFY_TOKEN        Apify API token (required)
 *   SOCRATA_APP_TOKEN  Optional free data.transportation.gov X-App-Token (raises cap to 5 req/s)
 */

const ACTOR_SYNC_URL =
  "https://api.apify.com/v2/acts/manganese~fmcsa-carrier-safety-triggers/run-sync-get-dataset-items";

async function main() {
  const token = process.env.APIFY_TOKEN?.trim();
  if (!token) {
    console.error("Error: set the APIFY_TOKEN environment variable first.");
    process.exitCode = 1;
    return;
  }

  const input = {
    mode: "triggers",
    states: ["TX", "FL"],
    minPowerUnits: 2,
    maxPowerUnits: 25,
    addedSinceDays: 14,
    hazmatOnly: false,
    includeSafetySummary: true,
    includeSmsInputCensus: true,
    safetyLookbackDays: 730,
    includeContactPii: false,
    onlyNew: true,
    stateStoreName: "fmcsa-tx-fl-new-fleets",
    maxItems: 20,
  };

  if (process.env.SOCRATA_APP_TOKEN?.trim()) {
    input.socrataAppToken = process.env.SOCRATA_APP_TOKEN.trim();
  }

  const url = new URL(ACTOR_SYNC_URL);
  url.searchParams.set("maxTotalChargeUsd", "0.30");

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

  const carriers = await res.json();
  if (!Array.isArray(carriers) || carriers.length === 0) {
    console.log(
      "No new USDOT registrations matched since last run ($0.00 event charge).",
    );
    return;
  }

  console.log(`Emitted ${carriers.length} new active carrier triggers:\n`);
  for (const c of carriers) {
    const docket = c.docketNumber ? ` / ${c.docketNumber}` : "";
    const safety = c.safetySummary;
    const inspections = safety ? safety.inspectionsTotal : 0;
    const oos = safety ? safety.totalOos : 0;
    const crashes = safety ? safety.crashesTotal : 0;

    console.log(
      `- ${c.legalName} (USDOT ${c.dotNumber}${docket})\n` +
        `  Location: ${c.phyCity ?? "n/a"}, ${c.phyState ?? "n/a"} ${c.phyZip ?? ""} | ` +
        `Added: ${c.addDate ?? "n/a"}\n` +
        `  Fleet: ${c.powerUnits ?? "n/a"} power units, ${c.totalDrivers ?? "n/a"} drivers | ` +
        `Hazmat: ${c.hazmatFlag ? "Yes" : "No"} | PII included: ${c.contactPiiIncluded}\n` +
        `  24m Empirical Safety: ${inspections} inspections (${oos} OOS), ${crashes} crashes`,
    );
  }
}

main().catch((err) => {
  console.error(err.message || err);
  process.exitCode = 1;
});
