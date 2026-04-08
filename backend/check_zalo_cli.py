#!/usr/bin/env python3
"""
Diagnostic script to check zalo-agent-cli installation and configuration
Run this to troubleshoot Zalo integration issues
"""

import subprocess
import shutil
import os
import sys

def print_header(text):
    print("\n" + "="*60)
    print(f"  {text}")
    print("="*60)

def check_command(cmd, description):
    """Check if a command is available"""
    print(f"\n🔍 Checking {description}...")
    
    if isinstance(cmd, str):
        cmd_parts = cmd.split()
    else:
        cmd_parts = cmd
    
    # On Windows, try with .cmd extension
    if os.name == 'nt' and not cmd_parts[0].endswith('.cmd'):
        cmd_variants = [cmd_parts[0], cmd_parts[0] + '.cmd']
    else:
        cmd_variants = [cmd_parts[0]]
    
    for cmd_variant in cmd_variants:
        try:
            test_cmd = [cmd_variant] + cmd_parts[1:] + ["--version"]
            result = subprocess.run(
                test_cmd,
                capture_output=True,
                text=True,
                timeout=5
            )
            
            if result.returncode == 0:
                print(f"✅ {description} found!")
                print(f"   Path: {shutil.which(cmd_variant) or 'unknown'}")
                print(f"   Version: {result.stdout.strip()}")
                return True
        except FileNotFoundError:
            continue
        except subprocess.TimeoutExpired:
            print(f"⚠️ {description} timed out")
            return False
        except Exception as e:
            continue
    
    print(f"❌ {description} not found in PATH")
    return False

def check_path_locations():
    """Check common installation locations"""
    print("\n🔍 Checking common installation locations...")
    
    locations = [
        ("Global npm bin", os.path.expanduser("~/.npm-global/bin/zalo-agent")),
        ("Local npm bin", os.path.expanduser("~/node_modules/.bin/zalo-agent")),
        ("Current dir", "./node_modules/.bin/zalo-agent"),
        ("System bin", "/usr/local/bin/zalo-agent"),
    ]
    
    found_any = False
    for name, path in locations:
        if os.path.exists(path):
            print(f"✅ Found at {name}: {path}")
            found_any = True
        else:
            print(f"❌ Not found at {name}: {path}")
    
    if not found_any:
        print("\n⚠️ zalo-agent not found in any common location")
    
    return found_any

def check_npm_config():
    """Check npm configuration"""
    print("\n🔍 Checking npm configuration...")
    
    try:
        result = subprocess.run(
            ["npm", "bin", "-g"],
            capture_output=True,
            text=True,
            timeout=5
        )
        
        if result.returncode == 0:
            npm_bin = result.stdout.strip()
            print(f"✅ Global npm bin: {npm_bin}")
            
            # Check if it's in PATH
            path_env = os.environ.get("PATH", "")
            if npm_bin in path_env:
                print(f"✅ npm bin is in PATH")
            else:
                print(f"⚠️ npm bin NOT in PATH")
                print(f"   Add to PATH: export PATH=\"$PATH:{npm_bin}\"")
            
            return True
        else:
            print(f"❌ npm not working")
            return False
    except Exception as e:
        print(f"❌ Error checking npm: {e}")
        return False

def check_zalo_login():
    """Check if zalo-agent is logged in"""
    print("\n🔍 Checking Zalo login status...")
    
    # Try to find zalo-agent
    zalo_path = shutil.which("zalo-agent")
    if not zalo_path:
        print("❌ Cannot check login status (zalo-agent not found)")
        return False
    
    try:
        # Try a simple command that requires login
        result = subprocess.run(
            [zalo_path, "whoami"],
            capture_output=True,
            text=True,
            timeout=5
        )
        
        if result.returncode == 0:
            print(f"✅ Logged in as: {result.stdout.strip()}")
            return True
        else:
            print(f"⚠️ Not logged in or login expired")
            print(f"   Run: zalo-agent login")
            return False
    except Exception as e:
        print(f"⚠️ Could not check login status: {e}")
        return False

def main():
    print_header("Zalo Agent CLI Diagnostic Tool")
    
    print("\n📋 System Information:")
    print(f"   OS: {os.name}")
    print(f"   Python: {sys.version.split()[0]}")
    print(f"   Working Directory: {os.getcwd()}")
    
    # Check Node.js and npm
    has_node = check_command("node", "Node.js")
    has_npm = check_command("npm", "npm")
    
    if not has_node or not has_npm:
        print("\n❌ Node.js and npm are required for zalo-agent-cli")
        print("   Install from: https://nodejs.org/")
        return
    
    # Check zalo-agent
    has_zalo = check_command("zalo-agent", "zalo-agent")
    
    # Check alternative methods
    if not has_zalo:
        print("\n🔍 Trying alternative methods...")
        has_npx = check_command("npx", "npx")
        if has_npx:
            has_zalo_npx = check_command("npx zalo-agent", "zalo-agent via npx")
            if has_zalo_npx:
                print("\n💡 Tip: You can use 'npx zalo-agent' instead of 'zalo-agent'")
    
    # Check installation locations
    check_path_locations()
    
    # Check npm config
    check_npm_config()
    
    # Check login status
    if has_zalo:
        check_zalo_login()
    
    # Summary
    print_header("Summary")
    
    if has_zalo:
        print("\n✅ zalo-agent-cli is properly installed!")
        print("\n📝 Next steps:")
        print("   1. Make sure you're logged in: zalo-agent login")
        print("   2. Restart your backend server")
        print("   3. Try creating a Zalo group again")
    else:
        print("\n❌ zalo-agent-cli is NOT properly installed")
        print("\n📝 Installation steps:")
        print("   1. Clone: git clone https://github.com/PhucMPham/zalo-agent-cli.git")
        print("   2. Install: cd zalo-agent-cli && npm install")
        print("   3. Build: npm run build")
        print("   4. Link: npm link")
        print("   5. Login: zalo-agent login")
        print("   6. Restart backend server")
    
    print("\n📖 For more help, see: ZALO_CLI_TROUBLESHOOTING.md")
    print()

if __name__ == "__main__":
    main()
