"""security/sbom/generate_sbom.py — generate the SBOM + vuln report.

Writes, next to this script:
  sbom.json                  CycloneDX 1.5 JSON bill of materials
  sbom.xml                   same components, CycloneDX XML
  vulnerability-report.json  pip-audit results if available,
                             labelled "not run" otherwise — never
                             a fake clean bill of health

Components come from the installed environment (importlib.metadata),
so the SBOM describes what actually runs, not what requirements.txt
hopes for. Stdlib only; pip-audit is used when installed.

Usage:  python security/sbom/generate_sbom.py
"""
from __future__ import annotations

import json
import subprocess
import sys
import xml.etree.ElementTree as ET
from datetime import datetime, timezone
from importlib import metadata
from pathlib import Path

HERE = Path(__file__).resolve().parent


def components() -> list[dict]:
    comps = []
    for dist in metadata.distributions():
        name = dist.metadata["Name"]
        if not name:
            continue
        comps.append({
            "type": "library",
            "name": name,
            "version": dist.version,
            "purl": f"pkg:pypi/{name.lower()}@{dist.version}",
            "licenses": [{"license": {"name":
                          dist.metadata.get("License") or "UNKNOWN"}}],
        })
    return sorted(comps, key=lambda c: c["name"].lower())


def write_json(comps: list[dict]) -> Path:
    doc = {
        "bomFormat": "CycloneDX",
        "specVersion": "1.5",
        "version": 1,
        "metadata": {
            "timestamp": datetime.now(timezone.utc).isoformat(),
            "tools": [{"vendor": "self-improving-coding-agent",
                       "name": "generate_sbom.py", "version": "0.1.0"}],
            "component": {"type": "application",
                          "name": "self-improving-coding-agent",
                          "version": "0.1.0"},
        },
        "components": comps,
    }
    out = HERE / "sbom.json"
    out.write_text(json.dumps(doc, indent=2), encoding="utf-8")
    return out


def write_xml(comps: list[dict]) -> Path:
    ns = "http://cyclonedx.org/schema/bom/1.5"
    ET.register_namespace("", ns)
    bom = ET.Element(f"{{{ns}}}bom", {"version": "1"})
    comps_el = ET.SubElement(bom, f"{{{ns}}}components")
    for c in comps:
        el = ET.SubElement(comps_el, f"{{{ns}}}component",
                           {"type": c["type"]})
        ET.SubElement(el, f"{{{ns}}}name").text = c["name"]
        ET.SubElement(el, f"{{{ns}}}version").text = c["version"]
        ET.SubElement(el, f"{{{ns}}}purl").text = c["purl"]
    out = HERE / "sbom.xml"
    ET.ElementTree(bom).write(out, encoding="utf-8", xml_declaration=True)
    return out


def vulnerability_report() -> Path:
    out = HERE / "vulnerability-report.json"
    try:
        r = subprocess.run(
            [sys.executable, "-m", "pip_audit", "--format", "json"],
            capture_output=True, text=True, timeout=300)
        if not r.stdout.strip():
            raise RuntimeError(r.stderr.strip() or
                               f"pip-audit exited {r.returncode}")
        report = json.loads(r.stdout)
        report["tool"] = "pip-audit"
    except Exception as exc:  # not installed / offline / timeout
        report = {"tool": "pip-audit", "status": "not run",
                  "reason": str(exc),
                  "note": "No vulnerability claim is made. Install "
                          "pip-audit and re-run, or rely on the "
                          "security.yml workflow artifact."}
    out.write_text(json.dumps(report, indent=2), encoding="utf-8")
    return out


def main() -> int:
    comps = components()
    for path in (write_json(comps), write_xml(comps),
                 vulnerability_report()):
        print(f"wrote {path.name}")
    print(f"{len(comps)} components in SBOM")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
