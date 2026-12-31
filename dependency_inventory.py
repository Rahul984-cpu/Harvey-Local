"""Inventory this installation's active runtime dependency tree with license metadata."""
import importlib.metadata as metadata
import json
from pathlib import Path
from packaging.requirements import Requirement
from packaging.utils import canonicalize_name

def inventory(roots):
    pending=[Requirement(line) for line in roots if line.strip() and not line.startswith("#")]
    rows={}
    visited=set()
    while pending:
        requirement=pending.pop()
        name=canonicalize_name(requirement.name)
        extras=tuple(sorted(requirement.extras))
        if (name,extras) in visited:
            continue
        visited.add((name,extras))
        dist=metadata.distribution(name)
        meta=dist.metadata
        classifiers=[s for s in meta.get_all("Classifier",[]) if s.startswith("License ::")]
        declared=meta.get("License-Expression") or meta.get("License") or "; ".join(classifiers)
        rows[name]={"name":meta["Name"],"version":dist.version,"license":declared or "See distribution license files",
                    "license_files":[str(f) for f in dist.files or [] if "license" in f.name.lower()]}
        for spec in dist.requires or []:
            child=Requirement(spec)
            if not child.marker or any(child.marker.evaluate({"extra":extra}) for extra in ("",*extras)):
                pending.append(child)
    return [rows[name] for name in sorted(rows)]

if __name__=="__main__":
    rows=inventory(Path("requirements.txt").read_text().splitlines())
    Path("evidence/dependency-inventory.json").write_text(json.dumps(rows,indent=2),encoding="utf8")
    print(f"{len(rows)} runtime distributions")
