#!/usr/bin/env python3
"""Build plain-text IPv4 allowlists (one CIDR per line) for UniFi dynamic lists.

Outputs (repo root):
  webhooks.txt          GitHub hooks + Azure DevOps + Dynamics 365 Business Central
                        + hand-maintained entries from extra-ipv4.txt
  github-hooks.txt      GitHub webhook senders (api.github.com/meta "hooks")
  azure-devops.txt      Azure service tag "AzureDevOps"
  business-central.txt  Azure service tag "Dynamics365BusinessCentral"

Exits non-zero without writing anything if any source fails or looks wrong,
so a bad run never replaces a good list.
"""
import ipaddress
import json
import re
import sys
import urllib.request
from pathlib import Path

UA = {"User-Agent": "unifi-ip-lists (+https://github.com/gunnargestsson/unifi-ip-lists)"}
SERVICE_TAGS_PAGE = "https://www.microsoft.com/en-us/download/details.aspx?id=56519"
SERVICE_TAGS_RE = re.compile(
    r"https://download\.microsoft\.com/download/[^\"']+ServiceTags_Public_\d+\.json"
)
# Sanity floors: a source returning fewer ranges than this is treated as broken.
MIN_COUNTS = {"github-hooks": 3, "azure-devops": 20, "business-central": 20}


def fetch(url: str) -> bytes:
    req = urllib.request.Request(url, headers=UA)
    with urllib.request.urlopen(req, timeout=60) as resp:
        return resp.read()


def ipv4_only(prefixes) -> list[str]:
    nets = {ipaddress.ip_network(p, strict=False) for p in prefixes}
    v4 = [n for n in nets if n.version == 4]
    return [str(n) for n in sorted(v4)]


def read_extra(path: Path) -> list[str]:
    """Hand-maintained entries: one IP/CIDR per line, '#' starts a comment."""
    if not path.exists():
        return []
    entries = []
    for line in path.read_text(encoding="utf-8").splitlines():
        entry = line.split("#", 1)[0].strip()
        if entry:
            entries.append(entry)
    return entries


def service_tag(tags: dict, name: str) -> list[str]:
    for value in tags["values"]:
        if value["name"] == name:
            return ipv4_only(value["properties"]["addressPrefixes"])
    raise RuntimeError(f"Service tag {name!r} not found")


def main() -> int:
    github = ipv4_only(json.loads(fetch("https://api.github.com/meta"))["hooks"])

    page = fetch(SERVICE_TAGS_PAGE).decode("utf-8", "replace")
    match = SERVICE_TAGS_RE.search(page)
    if not match:
        raise RuntimeError("Could not find the Azure Service Tags download URL")
    tags = json.loads(fetch(match.group(0)))

    lists = {
        "github-hooks": github,
        "azure-devops": service_tag(tags, "AzureDevOps"),
        "business-central": service_tag(tags, "Dynamics365BusinessCentral"),
    }
    for name, ranges in lists.items():
        if len(ranges) < MIN_COUNTS[name]:
            raise RuntimeError(f"{name}: only {len(ranges)} ranges, refusing to write")

    root = Path(__file__).resolve().parent
    extra = ipv4_only(read_extra(root / "extra-ipv4.txt"))

    combined = ipv4_only([r for ranges in lists.values() for r in ranges] + extra)
    lists["webhooks"] = combined

    for name, ranges in lists.items():
        (root / f"{name}.txt").write_text("\n".join(ranges) + "\n", encoding="utf-8", newline="\n")

    summary = ", ".join(f"{k}={len(v)}" for k, v in lists.items())
    print(f"{summary} (source: {match.group(0).rsplit('/', 1)[-1]})")
    return 0


if __name__ == "__main__":
    try:
        sys.exit(main())
    except Exception as exc:  # noqa: BLE001
        print(f"ERROR: {exc}", file=sys.stderr)
        sys.exit(1)
