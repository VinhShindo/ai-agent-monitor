#!/usr/bin/env python3
"""
Quick Health Check Utility for AI Agent System
Checks all components and reports status
"""
import sys
import requests
from typing import Dict
from datetime import datetime

# Backend URL (adjust if needed)
BACKEND_URL = "http://localhost:8000"


def print_colored(message: str, color: str = "blue"):
    """Print colored message"""
    colors = {
        "blue": "\033[94m",
        "green": "\033[92m",
        "red": "\033[91m",
        "yellow": "\033[93m",
    }
    reset = "\033[0m"
    print(f"{colors.get(color, '')}{message}{reset}")


def check_backend_running() -> bool:
    """Check if backend is running"""
    try:
        response = requests.get(f"{BACKEND_URL}/", timeout=5)
        return response.status_code == 200
    except:
        return False


def check_health_endpoint() -> Dict:
    """Check agent system health endpoint"""
    try:
        response = requests.get(f"{BACKEND_URL}/api/agent/monitor/health", timeout=5)
        if response.status_code == 200:
            return response.json()
        return {"error": f"Status code: {response.status_code}"}
    except Exception as e:
        return {"error": str(e)}


def check_tools_endpoint() -> Dict:
    """Check tools endpoint"""
    try:
        response = requests.get(f"{BACKEND_URL}/api/agent/monitor/tools", timeout=5)
        if response.status_code == 200:
            return response.json()
        return {"error": f"Status code: {response.status_code}"}
    except Exception as e:
        return {"error": str(e)}


def check_google_api_usage() -> Dict:
    """Check Google API usage"""
    try:
        response = requests.get(f"{BACKEND_URL}/api/agent/monitor/google-api/usage", timeout=5)
        if response.status_code == 200:
            return response.json()
        return {"error": f"Status code: {response.status_code}"}
    except Exception as e:
        return {"error": str(e)}


def check_version() -> Dict:
    """Check agent system version"""
    try:
        response = requests.get(f"{BACKEND_URL}/api/agent/monitor/version", timeout=5)
        if response.status_code == 200:
            return response.json()
        return {"error": f"Status code: {response.status_code}"}
    except Exception as e:
        return {"error": str(e)}


def main():
    """Run health checks"""
    print_colored("\n" + "="*60, "blue")
    print_colored("🏥 AI AGENT SYSTEM HEALTH CHECK", "blue")
    print_colored("="*60, "blue")
    print_colored(f"Time: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}", "blue")
    print_colored(f"Backend URL: {BACKEND_URL}\n", "blue")
    
    all_passed = True
    
    # Check 1: Backend running
    print_colored("[1/5] Checking backend...", "blue")
    if check_backend_running():
        print_colored("✅ Backend is running", "green")
    else:
        print_colored("❌ Backend is NOT running", "red")
        print_colored("   → Start backend with: cd backend && python main.py", "yellow")
        all_passed = False
        return
    
    # Check 2: Health endpoint
    print_colored("\n[2/5] Checking agent system health...", "blue")
    health = check_health_endpoint()
    if "error" in health:
        print_colored(f"❌ Health check failed: {health['error']}", "red")
        all_passed = False
    else:
        status = health.get("status", "unknown")
        if status == "healthy":
            print_colored(f"✅ System status: {status}", "green")
        else:
            print_colored(f"⚠️  System status: {status}", "yellow")
        
        # Print component status
        for comp_name, comp_data in health.get("components", {}).items():
            comp_status = comp_data.get("status", "unknown")
            if comp_status == "healthy":
                print_colored(f"   ✅ {comp_name}: {comp_status}", "green")
            else:
                print_colored(f"   ⚠️  {comp_name}: {comp_status}", "yellow")
    
    # Check 3: Tools
    print_colored("\n[3/5] Checking tools...", "blue")
    tools = check_tools_endpoint()
    if "error" in tools:
        print_colored(f"❌ Tools check failed: {tools['error']}", "red")
        all_passed = False
    else:
        total = tools.get("total_tools", 0)
        categories = tools.get("categories", [])
        print_colored(f"✅ {total} tools registered across {len(categories)} categories", "green")
        for cat in categories:
            count = len(tools.get("tools_by_category", {}).get(cat, []))
            print_colored(f"   - {cat}: {count} tools", "blue")
    
    # Check 4: Google API Usage
    print_colored("\n[4/5] Checking Google API usage...", "blue")
    google_usage = check_google_api_usage()
    if "error" in google_usage:
        print_colored(f"⚠️  Google API usage check failed: {google_usage['error']}", "yellow")
    else:
        summary = google_usage.get("summary", {})
        total_requests = summary.get("total_requests", 0)
        total_errors = summary.get("total_errors", 0)
        error_rate = summary.get("error_rate", 0)
        
        print_colored(f"✅ Total API requests: {total_requests}", "green")
        print_colored(f"   Errors: {total_errors} ({error_rate:.1%})", "green" if error_rate < 0.05 else "yellow")
        
        # Check warnings
        warnings = google_usage.get("warnings", [])
        if warnings:
            print_colored(f"   ⚠️  {len(warnings)} quota warnings:", "yellow")
            for warn in warnings[:3]:  # Show first 3
                print_colored(f"      - {warn['message']}", "yellow")
    
    # Check 5: Version
    print_colored("\n[5/5] Checking version...", "blue")
    version = check_version()
    if "error" in version:
        print_colored(f"⚠️  Version check failed: {version['error']}", "yellow")
    else:
        ver = version.get("version", "unknown")
        phase = version.get("phase", "unknown")
        print_colored(f"✅ Version: {ver} ({phase})", "green")
        
        # Print enabled features
        features = version.get("features", {})
        enabled_count = sum(1 for f in features.values() if f.get("enabled", False))
        print_colored(f"   {enabled_count}/{len(features)} features enabled", "blue")
    
    # Summary
    print_colored("\n" + "="*60, "blue")
    if all_passed:
        print_colored("🎉 ALL CHECKS PASSED - System is healthy!", "green")
    else:
        print_colored("⚠️  SOME CHECKS FAILED - Review above", "yellow")
    print_colored("="*60 + "\n", "blue")
    
    sys.exit(0 if all_passed else 1)


if __name__ == "__main__":
    try:
        main()
    except KeyboardInterrupt:
        print("\n\n⚠️  Health check interrupted")
        sys.exit(1)
