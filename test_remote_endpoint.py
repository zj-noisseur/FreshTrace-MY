#!/usr/bin/env python
"""Test the remote Coolify endpoint."""

import requests
import json
import urllib3

# Suppress SSL warnings for self-signed certs
urllib3.disable_warnings(urllib3.exceptions.InsecureRequestWarning)

coolify_url = "https://x8gsg80g8o8wo8w8ssw8kgsg.143.198.88.19.sslip.io"

print("=" * 70)
print("Testing Remote Coolify /simulate_contract Endpoint")
print("=" * 70)

try:
    print(f"\nTarget URL: {coolify_url}/simulate_contract?target_date=2025-08-04")
    print("Sending request...")
    
    response = requests.get(
        f"{coolify_url}/simulate_contract?target_date=2025-08-04",
        timeout=45,
        verify=False
    )
    
    print(f"\n✅ HTTP Status: {response.status_code}")
    
    if response.status_code == 200:
        print("✅ Success! Response received.")
        data = response.json()
        print(f"\nResponse keys: {list(data.keys())}")
        print(f"Status field: {data.get('status', 'N/A')}")
        
    elif response.status_code == 500:
        print(f"\n❌ Internal Server Error (500)")
        print(f"\nError Response ({len(response.text)} bytes):")
        
        # Try to parse as JSON if possible
        try:
            error_data = response.json()
            print(json.dumps(error_data, indent=2))
        except:
            print(response.text[:2000])
            
    else:
        print(f"\n⚠️  Status {response.status_code}")
        print(f"Response: {response.text[:500]}")
        
except requests.exceptions.Timeout:
    print(f"\n❌ Request timed out (>45s)")
except requests.exceptions.ConnectionError as e:
    print(f"\n❌ Connection error: {str(e)}")
except Exception as e:
    print(f"\n❌ Error: {type(e).__name__}: {str(e)}")

print("\n" + "=" * 70)
