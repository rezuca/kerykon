import json, os, platform, statistics, subprocess, sys

N = 5
CODE = """
import json, resource, time
t0 = time.perf_counter()
import kerykon.cli, kerykon.core, kerykon.tools, kerykon.vault, kerykon.skills, kerykon.tui
ms = (time.perf_counter() - t0) * 1000
rss = resource.getrusage(resource.RUSAGE_SELF).ru_maxrss / 1024
print(json.dumps({"ms": round(ms, 1), "rss_mb": round(rss, 1), "tools": len(kerykon.tools.TOOLS)}))
"""
runs = [json.loads(subprocess.check_output([sys.executable, "-c", CODE], text=True)) for _ in range(N)]
ms = [r["ms"] for r in runs]
rss = [r["rss_mb"] for r in runs]
print(f"Platform: {platform.platform()} | Python {platform.python_version()} | CPUs: {os.cpu_count()}")
print(f"Startup ({N} runs): min={min(ms):.1f}ms median={statistics.median(ms):.1f}ms max={max(ms):.1f}ms")
print(f"Peak RSS ({N} runs): min={min(rss):.1f}MB median={statistics.median(rss):.1f}MB max={max(rss):.1f}MB")
print(f"Tools: {runs[0]['tools']} | Raw: {runs}")
