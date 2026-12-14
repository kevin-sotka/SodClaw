#!/usr/bin/env python3
"""
Regression test: the dashboard build must survive the stubs the sweep creates.

The portfolio-sweep skill adds new folders as status:"unknown" stubs with blank
scores pending Kevin's ratings. Before 2026-12-09 that crashed build_dashboard.py
(AttributeError on None.values()), and the live index.html rendered a blank page.

Each scenario copies the real portfolio into a temp dir, appends one stub shape,
runs the builder, and checks it exits 0 and the stub made it into dashboard.html.
The browser half (index.html) is checked by hand with Playwright; see the PR.

Run: python3 scripts/test_build_dashboard.py   (or pytest)
"""
import json
import os
import shutil
import subprocess
import sys
import tempfile

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

VALUE_KEYS = ["consumer_potential", "personal_satisfaction", "reach", "profitability"]
CX_KEYS = ["engineering", "review_frequency", "integrations", "manual_burden"]

STUBS = {
    "null scores": {"id": "stub_a", "name": "Stub Null Scores", "tier": "exploratory",
                    "status": "unknown", "progress": 0, "value": None, "complexity": None,
                    "next_action": "Kevin to classify", "decision": None},
    "dict of nulls": {"id": "stub_b", "name": "Stub Null Dict", "tier": "exploratory",
                      "status": "unknown", "progress": 0,
                      "value": {k: None for k in VALUE_KEYS},
                      "complexity": {k: None for k in CX_KEYS},
                      "next_action": "Kevin to classify", "decision": None},
    "bare stub": {"id": "stub_c", "name": "Stub Bare", "tier": "exploratory"},
    "unknown tier": {"id": "stub_d", "name": "Stub Odd Tier", "tier": "mystery",
                     "status": "unknown", "progress": None,
                     "value": {k: 3 for k in VALUE_KEYS}, "complexity": {k: 2 for k in CX_KEYS}},
}


def _build_with(extra_projects, drop_all_scores=False):
    tmp = tempfile.mkdtemp(prefix="sodclaw-dash-")
    try:
        shutil.copy(os.path.join(ROOT, "build_dashboard.py"), tmp)
        shutil.copytree(os.path.join(ROOT, "projects"), os.path.join(tmp, "projects"))
        if os.path.isdir(os.path.join(ROOT, "assets")):
            shutil.copytree(os.path.join(ROOT, "assets"), os.path.join(tmp, "assets"))
        pf_path = os.path.join(tmp, "projects", "portfolio.json")
        with open(pf_path) as f:
            pf = json.load(f)
        if drop_all_scores:
            for p in pf["projects"]:
                p["value"] = None
                p["complexity"] = None
        pf["projects"].extend(extra_projects)
        with open(pf_path, "w") as f:
            json.dump(pf, f)
        proc = subprocess.run([sys.executable, "build_dashboard.py"], cwd=tmp,
                              capture_output=True, text=True, timeout=120)
        html = ""
        out = os.path.join(tmp, "dashboard.html")
        if os.path.exists(out):
            with open(out) as f:
                html = f.read()
        return proc, html
    finally:
        shutil.rmtree(tmp, ignore_errors=True)


def test_each_stub_shape_builds():
    for label, stub in STUBS.items():
        proc, html = _build_with([dict(stub)])
        assert proc.returncode == 0, f"{label}: build failed\n{proc.stderr}"
        assert stub["name"] in html, f"{label}: stub missing from dashboard.html"
        print(f"PASS  {label}")


def test_nothing_scored_still_builds():
    # Every project unscored: the scatter has nothing to autoscale against.
    proc, html = _build_with([], drop_all_scores=True)
    assert proc.returncode == 0, f"all-unscored: build failed\n{proc.stderr}"
    assert "No scored projects to plot yet." in html
    print("PASS  nothing scored")


if __name__ == "__main__":
    test_each_stub_shape_builds()
    test_nothing_scored_still_builds()
    print("RESULT: dashboard build survives every sweep stub shape.")
