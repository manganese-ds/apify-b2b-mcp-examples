"""Query and filter Greenhouse, Ashby, and Lever v0 boards via Apify REST API.

Actor: https://apify.com/manganese/multi-ats-hiring-signals
Dependencies: pip install httpx
Environment:
    APIFY_TOKEN  Apify API token (required)
"""

from __future__ import annotations

import os
import sys
from typing import Any

import httpx

ACTOR_SYNC_URL = (
    "https://api.apify.com/v2/acts/manganese~multi-ats-hiring-signals"
    "/run-sync-get-dataset-items"
)


def fetch_hiring_signals(
    token: str,
    targets: list[str],
    *,
    keywords: list[str] | None = None,
    exclude_keywords: list[str] | None = None,
    remote_only: bool = False,
    only_new: bool = False,
    state_store_name: str = "multi-ats-hiring-signals-state",
    max_jobs_per_board: int = 10,
    max_total_charge_usd: str = "0.25",
) -> list[dict[str, Any]]:
    payload = {
        "targets": targets,
        "keywords": keywords or [],
        "excludeKeywords": exclude_keywords or [],
        "departments": [],
        "remoteOnly": remote_only,
        "onlyNew": only_new,
        "stateStoreName": state_store_name,
        "maxJobsPerBoard": max_jobs_per_board,
        "includeDescription": False,
    }

    response = httpx.post(
        ACTOR_SYNC_URL,
        headers={"Authorization": f"Bearer {token}"},
        params={"maxTotalChargeUsd": max_total_charge_usd},
        json=payload,
        timeout=180.0,
    )
    response.raise_for_status()
    return response.json()


def main() -> int:
    token = os.environ.get("APIFY_TOKEN", "").strip()
    if not token:
        print("Error: set the APIFY_TOKEN environment variable first.", file=sys.stderr)
        return 1

    # Targets accept company domains ("linear.app"), board URLs, or "ats:slug".
    targets = [
        "greenhouse:figma",
        "ashby:linear",
        "lever:ro",
    ]

    jobs = fetch_hiring_signals(
        token,
        targets=targets,
        keywords=["Engineer", "Security", "Infrastructure"],
        exclude_keywords=["intern"],
        remote_only=False,
        only_new=False,  # Set True on scheduled runs to emit/bill only unseen jobIds
        max_jobs_per_board=5,
    )

    if not jobs:
        print("No matching job postings returned ($0.00 event charge).")
        return 0

    print(f"Matched {len(jobs)} job signals:\n")
    for job in jobs:
        remote_tag = " [Remote]" if job.get("isRemote") else ""
        comp = f" | {job['compensation']}" if job.get("compensation") else ""
        matched = ", ".join(job.get("matchedKeywords") or []) or "all"
        print(
            f"- [{job['company']} / {job['ats']}] {job['title']}{remote_tag}{comp}\n"
            f"  Dept: {job.get('department') or 'n/a'} | "
            f"Location: {job.get('location') or 'n/a'} | "
            f"Matched: {matched}\n"
            f"  URL: {job['jobUrl']}"
        )

    return 0


if __name__ == "__main__":
    raise SystemExit(main())
