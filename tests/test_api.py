"""
PRAJNA - Comprehensive API Test Suite
Run with: python tests/test_api.py
"""
import sys
import time

try:
    import requests
except ImportError:
    import subprocess
    subprocess.check_call([sys.executable, "-m", "pip", "install", "requests", "-q"])
    import requests

BASE = "http://localhost:8000"
passed = 0
failed = 0

def test(name, url, method="GET", json_body=None, params=None, check=None):
    global passed, failed
    try:
        start = time.time()
        if method == "GET":
            r = requests.get(url, params=params, timeout=30)
        else:
            r = requests.post(url, json=json_body, params=params, timeout=30)
        elapsed = (time.time() - start) * 1000

        if r.status_code != 200:
            print(f"  [FAIL] {name}: HTTP {r.status_code}")
            failed += 1
            return None

        data = r.json()
        detail = ""
        if check:
            detail = check(data)

        print(f"  [PASS] {name} ({elapsed:.0f}ms) {detail}")
        passed += 1
        return data
    except Exception as e:
        print(f"  [FAIL] {name}: {e}")
        failed += 1
        return None

def main():
    print("=" * 60)
    print("  PRAJNA API Test Suite")
    print("=" * 60)

    # Health
    test("Health Check", f"{BASE}/health",
         check=lambda d: f"status={d['status']}")

    # Stats
    test("Stats Overview", f"{BASE}/v1/stats/overview",
         check=lambda d: f"cases={d['total_cases']}, accused={d['total_accused']}, districts={d['total_districts']}")

    # NL Queries
    queries = [
        "How many cases by district?",
        "Top 10 crime types",
        "Monthly crime trend",
        "Cases of theft",
        "Repeat offenders",
    ]
    for q in queries:
        test(f"NL: '{q}'", f"{BASE}/v1/ask", method="POST",
             json_body={"query": q, "lang": "en"},
             check=lambda d: f"type={d.get('query_type')}, conf={d.get('confidence')}, ans_len={len(d.get('answer',''))}")

    # Graph Analytics
    test("NL: 'Most influential accused'", f"{BASE}/v1/ask", method="POST",
         json_body={"query": "Most influential accused", "lang": "en"},
         check=lambda d: f"type={d.get('query_type')}, conf={d.get('confidence')}")

    test("NL: 'Show criminal networks'", f"{BASE}/v1/ask", method="POST",
         json_body={"query": "Show criminal networks", "lang": "en"},
         check=lambda d: f"type={d.get('query_type')}, conf={d.get('confidence')}")

    # Graph API
    test("Graph Networks", f"{BASE}/v1/graph/networks", params={"min_members": 3},
         check=lambda d: f"{d.get('count',0)} networks")

    test("Graph Stats", f"{BASE}/v1/graph/stats",
         check=lambda d: f"{d['total_nodes']} nodes, {d['total_edges']} edges")

    # Geo
    test("Heatmap Points", f"{BASE}/v1/geo/heatmap",
         check=lambda d: f"{len(d.get('points',[]))} points")

    test("Hotspot Zones", f"{BASE}/v1/geo/hotspots",
         check=lambda d: f"{len(d.get('zones',[]))} zones")

    # Cases
    test("Case Listing", f"{BASE}/v1/cases", params={"page": 1, "per_page": 5},
         check=lambda d: f"{d.get('total',0)} total, page has {len(d.get('cases',[]))} rows")

    print()
    print("=" * 60)
    print(f"  Results: {passed} passed, {failed} failed out of {passed+failed}")
    print("=" * 60)

if __name__ == "__main__":
    main()
