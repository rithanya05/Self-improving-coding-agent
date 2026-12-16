# SBOM — Software Bill of Materials

Every dependency the agent runs with, exact versions and licenses,
in CycloneDX format. If a library version is ever disclosed as
vulnerable, this is how you check in seconds whether you ship it.

| File | What it is |
|---|---|
| `generate_sbom.py` | Generator (stdlib only, reads the installed environment) |
| `sbom.json` | Generated CycloneDX 1.5 JSON |
| `sbom.xml` | Generated CycloneDX XML, same components |
| `vulnerability-report.json` | pip-audit output, or an honest "not run" |
| `requirements.txt` | Optional tooling for this folder |

Regenerate after any dependency change:

```
python security/sbom/generate_sbom.py
```

The `security.yml` workflow also generates an SBOM (Anchore) on
every push and uploads it as a build artifact. Generated files here
are a local snapshot — they go stale the moment dependencies change,
so regenerate rather than trusting an old copy.
