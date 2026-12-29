#!/usr/bin/env python3
"""Auto-generate documentation tables between <!-- BEGIN_AUTO:* --> markers.

Zero external dependencies (stdlib only). Supports --check for CI drift gating.
Scans:
  - kubernetes/apps/** and kubernetes/platform/** for workloads, images, hosts, storage classes
  - docs/runbooks/** for runbooks & DR scenarios
  - docs/incidents/** for templates & post-mortems
"""

from __future__ import annotations

import argparse
import pathlib
import re
import sys

REPO_ROOT = pathlib.Path(__file__).resolve().parents[1]

IMAGE_RE = re.compile(r"^\s*-?\s*image:\s*([^\s#]+)", re.MULTILINE)
HOST_RE = re.compile(r"^\s*-\s*host:\s*([^\s#]+)", re.MULTILINE)
SC_RE = re.compile(r"storageClassName:\s*([^\s#]+)", re.MULTILINE)
NS_RE = re.compile(r"^\s*namespace:\s*([^\s#]+)", re.MULTILINE)
TITLE_RE = re.compile(r"^#\s+(.+)$", re.MULTILINE)


def collect_workloads() -> list[tuple[str, str, str, str, str]]:
    """Return (component, namespace, image, host, storage) rows sorted by layer/name."""
    rows: list[tuple[str, str, str, str, str]] = []
    targets = [
        ("apps", REPO_ROOT / "kubernetes" / "apps"),
        ("platform", REPO_ROOT / "kubernetes" / "platform"),
    ]
    for layer, base in targets:
        if not base.exists():
            continue
        for entry in sorted(base.iterdir()):
            if not entry.is_dir() or entry.name in {"storage", "traefik"}:
                continue
            texts = []
            for yml in sorted(entry.rglob("*.yaml")):
                if yml.name.endswith(".enc.yaml") or "config/" in yml.as_posix():
                    continue
                texts.append(yml.read_text(encoding="utf-8", errors="replace"))
            if not texts:
                continue
            blob = "\n".join(texts)
            imgs = sorted(
                {
                    i.strip("\"'")
                    for i in IMAGE_RE.findall(blob)
                    if "busybox" not in i
                }
            )
            hosts = sorted({h.strip("\"'") for h in HOST_RE.findall(blob)})
            scs = sorted({s.strip("\"'") for s in SC_RE.findall(blob) if s.strip("\"'")})
            if "nfs:" in blob and "static-nfs" not in scs:
                scs.append("static-nfs")
            nss = sorted({n.strip("\"'") for n in NS_RE.findall(blob)})
            # Compact digest display while preserving pinned tag
            short_imgs = [re.sub(r"@sha256:([0-9a-f]{12})[0-9a-f]+", r"@sha256:\1…", i) for i in imgs]
            rows.append(
                (
                    f"`{layer}/{entry.name}`",
                    ", ".join(f"`{n}`" for n in nss[:2]) or "—",
                    "<br>".join(f"`{i}`" for i in short_imgs[:2]) or "*(Helm/CRD)*",
                    ", ".join(f"`{h}`" for h in hosts) or "—",
                    ", ".join(f"`{s}`" for s in scs) or "—",
                )
            )
    return rows


def render_app_fleet_table() -> str:
    lines = [
        "| Component | Namespace | Pinned Image | Public Hostname | StorageClass |",
        "| :--- | :--- | :--- | :--- | :--- |",
    ]
    for row in collect_workloads():
        lines.append("| " + " | ".join(row) + " |")
    return "\n".join(lines)


def render_runbook_index() -> str:
    lines = [
        "| Document | Path |",
        "| :--- | :--- |",
    ]
    for folder in (REPO_ROOT / "docs" / "runbooks", REPO_ROOT / "docs" / "incidents"):
        if not folder.exists():
            continue
        for md in sorted(folder.rglob("*.md")):
            text = md.read_text(encoding="utf-8", errors="replace")
            m = TITLE_RE.search(text)
            title = m.group(1).strip() if m else md.stem
            rel = md.relative_to(REPO_ROOT).as_posix()
            lines.append(f"| {title} | [`{rel}`]({rel}) |")
    return "\n".join(lines)


BLOCK_GENERATORS = {
    "APP_FLEET": render_app_fleet_table,
    "RUNBOOK_INDEX": render_runbook_index,
}


def update_file(path: pathlib.Path, check_only: bool) -> bool:
    """Update all <!-- BEGIN_AUTO:NAME --> ... <!-- END_AUTO:NAME --> blocks. Returns True if drifted."""
    original = path.read_text(encoding="utf-8")
    updated = original
    drifted = False
    for name, fn in BLOCK_GENERATORS.items():
        pattern = re.compile(
            rf"(<!-- BEGIN_AUTO:{name} -->\n)(.*?)(<!-- END_AUTO:{name} -->)",
            re.DOTALL,
        )
        if not pattern.search(updated):
            continue
        generated = fn() + "\n"
        new_text = pattern.sub(rf"\1{generated}\3", updated)
        if new_text != updated:
            drifted = True
            updated = new_text
    if drifted and not check_only:
        path.write_text(updated, encoding="utf-8")
    return drifted


def main() -> int:
    parser = argparse.ArgumentParser(description="Generate repo documentation tables from manifests")
    parser.add_argument("--check", action="store_true", help="Exit 1 if any generated block is out of date")
    args = parser.parse_args()

    targets = [
        REPO_ROOT / "README.md",
        REPO_ROOT / "docs" / "index.md",
        REPO_ROOT / "docs" / "architecture" / "03-kubernetes-k3s-cluster.md",
    ]
    any_drift = False
    for target in targets:
        if not target.exists():
            continue
        if update_file(target, args.check):
            any_drift = True
            action = "DRIFT" if args.check else "UPDATED"
            print(f"{action}: {target.relative_to(REPO_ROOT)}")

    if args.check and any_drift:
        print("Run `python3 scripts/generate-repo-docs.py` to refresh generated blocks.", file=sys.stderr)
        return 1
    if not any_drift:
        print("OK: all auto-generated doc blocks are up to date.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
