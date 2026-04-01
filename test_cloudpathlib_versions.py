#!/usr/bin/env python
"""Investigate the cloudpathlib version compatibility issue."""

import sys
import subprocess

print("=" * 70)
print("Investigating cloudpathlib 0.23 vs 0.22 - pathlib._local Issue")
print("=" * 70)

print(f"\nPython version: {sys.version.split()[0]}")
print(f"Python implementation: {sys.implementation.name}")

# Current state
print("\n" + "-" * 70)
print("CURRENT STATE (cloudpathlib 0.22.0)")
print("-" * 70)

try:
    import cloudpathlib
    print(f"✅ cloudpathlib: {cloudpathlib.__version__}")
except Exception as e:
    print(f"❌ cloudpathlib import failed: {e}")

try:
    from firecrawl import FirecrawlApp
    print(f"✅ Firecrawl: Can import FirecrawlApp")
except Exception as e:
    print(f"❌ Firecrawl import failed: {type(e).__name__}: {e}")

try:
    from utils.news_fetcher import AgenticNewsFetcher
    print(f"✅ AgenticNewsFetcher: Can import")
except Exception as e:
    print(f"❌ AgenticNewsFetcher import failed: {type(e).__name__}: {e}")

# Now test upgrade to 0.23
print("\n" + "-" * 70)
print("TESTING UPGRADE: cloudpathlib 0.23.0")
print("-" * 70)

result = subprocess.run(
    [sys.executable, "-m", "pip", "install", "cloudpathlib==0.23.0", "-q"],
    capture_output=True,
    text=True
)

if result.returncode == 0:
    print("✅ Installed cloudpathlib 0.23.0")
    
    # Reload and test
    import importlib
    if 'cloudpathlib' in sys.modules:
        del sys.modules['cloudpathlib']
    
    try:
        import cloudpathlib
        print(f"✅ cloudpathlib: {cloudpathlib.__version__}")
    except Exception as e:
        print(f"❌ cloudpathlib import failed: {type(e).__name__}: {e}")
    
    try:
        if 'firecrawl' in sys.modules:
            del sys.modules['firecrawl']
        from firecrawl import FirecrawlApp
        print(f"✅ Firecrawl: Can import FirecrawlApp")
    except Exception as e:
        print(f"❌ Firecrawl import FAILED: {type(e).__name__}")
        print(f"   Error: {str(e)[:200]}")
    
    # Downgrade back
    print("\n" + "-" * 70)
    print("DOWNGRADING: cloudpathlib back to 0.22.0")
    print("-" * 70)
    
    subprocess.run(
        [sys.executable, "-m", "pip", "install", "cloudpathlib==0.22.0", "-q"],
        capture_output=True
    )
    print("✅ Downgraded to cloudpathlib 0.22.0")
else:
    print(f"❌ Failed to install: {result.stderr}")

print("\n" + "=" * 70)
