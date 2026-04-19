import re

import requests

from schemas.github import PRInfo, ChangedFile


def parse_pr_url(url: str) -> tuple[str, str, int]:
    """Extract owner, repo, pr_number from a GitHub PR URL."""
    pattern = r"github\.com/([^/]+)/([^/]+)/pull/(\d+)"
    match = re.search(pattern, url)
    if not match:
        raise ValueError(
            f"Invalid PR URL. Expected format: https://github.com/owner/repo/pull/123 — got: {url}"
        )
    return match.group(1), match.group(2), int(match.group(3))


def fetch_pr(owner: str, repo: str, pr_number: int, token: str = "") -> PRInfo:
    """Fetch PR metadata, diff, and changed files from the GitHub API."""
    headers = {"Accept": "application/vnd.github.v3+json"}
    if token:
        headers["Authorization"] = f"Bearer {token}"

    base_url = f"https://api.github.com/repos/{owner}/{repo}/pulls/{pr_number}"

    # Fetch PR metadata
    resp = requests.get(base_url, headers=headers, timeout=30)
    resp.raise_for_status()
    pr_data = resp.json()

    # Fetch diff
    diff_headers = {**headers, "Accept": "application/vnd.github.v3.diff"}
    diff_resp = requests.get(base_url, headers=diff_headers, timeout=30)
    diff_resp.raise_for_status()
    diff_text = diff_resp.text

    # Fetch changed files
    files_resp = requests.get(f"{base_url}/files", headers=headers, timeout=30)
    files_resp.raise_for_status()
    files_data = files_resp.json()

    changed_files = [
        ChangedFile(
            filename=f["filename"],
            patch=f.get("patch", ""),
            status=f.get("status", "modified"),
            additions=f.get("additions", 0),
            deletions=f.get("deletions", 0),
        )
        for f in files_data
    ]

    return PRInfo(
        owner=owner,
        repo=repo,
        pr_number=pr_number,
        title=pr_data.get("title", ""),
        description=pr_data.get("body", "") or "",
        diff_text=diff_text,
        changed_files=changed_files,
    )


def parse_raw_diff(diff_text: str) -> PRInfo:
    """Parse a raw unified diff pasted by the user into a PRInfo object."""
    changed_files: list[ChangedFile] = []

    # Extract file names from diff headers
    file_pattern = re.compile(r"^diff --git a/(.+?) b/(.+?)$", re.MULTILINE)
    matches = file_pattern.findall(diff_text)

    for _, b_path in matches:
        # Extract the patch for this file
        changed_files.append(
            ChangedFile(filename=b_path, patch="", status="modified")
        )

    return PRInfo(
        diff_text=diff_text,
        changed_files=changed_files,
    )
