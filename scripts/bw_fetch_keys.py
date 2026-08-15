#!/usr/bin/env python3
"""
Fetch API keys: Bitwarden SM → Local (.env → config.yaml)

Priority:
1. [Windows] Bitwarden Secrets Manager API (via bws CLI at /mnt/c/...)
2. [WSL] Bitwarden SM API (direct, may be blocked by Cloudflare)
3. [WSL Fallback] .env file

This script is the authoritative source of API keys for Hermes.
Key hierarchy: Bitwarden (cloud backup) > .env (local source) > config.yaml (runtime)

Usage:
    python3 ~/.hermes/scripts/bw_fetch_keys.py sync          # Update config.yaml
    python3 ~/.hermes/scripts/bw_fetch_keys.py check         # Check all keys valid
    python3 ~/.hermes/scripts/bw_fetch_keys.py --from-env    # Force .env mode
"""

import json
import os
import re
import subprocess
import sys
import urllib.request
import urllib.error
import time

# === Paths ===
BASE = os.path.expanduser("~/.hermes")
TOKEN_FILE = os.path.join(BASE, ".bw_token")
ENV_FILE = os.path.join(BASE, ".env")
CONFIG_FILE = os.path.join(BASE, "config.yaml")
BWS_WINDOWS = "/mnt/c/Program Files/Bitwarden CLI/bws.exe"  # if installed on Windows

# === Secret Mapping (Bitwarden key name → .env var name) ===
SECRET_MAP = {
    "deepseek_api_key": "DEEPSEEK_API_KEY",
    "dashscope_api_key": "DASHSCOPE_API_KEY",
    "kimi_cn_api_key": "KIMI_CN_API_KEY",
    "agnes_api_key": "AGNES_API_KEY",
}

REVERSE_MAP = {v: k for k, v in SECRET_MAP.items()}


def get_token():
    if os.path.exists(TOKEN_FILE):
        with open(TOKEN_FILE) as f:
            return f.read().strip()
    return None


def save_token(token):
    os.makedirs(os.path.dirname(TOKEN_FILE), exist_ok=True)
    with open(TOKEN_FILE, "w") as f:
        f.write(token.strip())
    os.chmod(TOKEN_FILE, 0o600)


def log(msg):
    print(f"# {msg}", file=sys.stderr)


# ============================================================
# Source 1: Windows bws CLI (via /mnt/c/)
# ============================================================
def fetch_via_windows_bws():
    """Try to use Windows bws CLI from WSL."""
    if not os.path.exists(BWS_WINDOWS):
        return None

    token = get_token()
    if not token:
        return None

    try:
        # Set access token and list secrets
        env = os.environ.copy()
        env["BWS_ACCESS_TOKEN"] = token

        result = subprocess.run(
            ["/mnt/c/Windows/System32/cmd.exe", "/c",
             f'"{BWS_WINDOWS}" secret list'],
            capture_output=True, text=True, timeout=15, env=env
        )

        if result.returncode != 0:
            return None

        secrets_raw = json.loads(result.stdout)
        secrets = {}
        for s in secrets_raw:
            key = s.get("key", "")
            if key in SECRET_MAP:
                sid = s.get("id", "")
                result2 = subprocess.run(
                    ["/mnt/c/Windows/System32/cmd.exe", "/c",
                     f'"{BWS_WINDOWS}" secret get {sid}'],
                    capture_output=True, text=True, timeout=15, env=env
                )
                if result2.returncode == 0:
                    data = json.loads(result2.stdout)
                    secrets[key] = data.get("value", "")

        return secrets if secrets else None

    except (subprocess.TimeoutExpired, subprocess.CalledProcessError,
            json.JSONDecodeError, FileNotFoundError, OSError):
        return None


# ============================================================
# Source 2: Direct Bitwarden SM API
# ============================================================
def fetch_via_api():
    """Try direct Bitwarden SM REST API."""
    token = get_token()
    if not token:
        return None

    # Try organization-based endpoint
    # First get the organization ID from the token (the first segment)
    org_id = token.split(".")[0] if "." in token else None
    if not org_id:
        return None

    headers = {
        "Authorization": f"Bearer {token}",
        "Content-Type": "application/json",
    }

    endpoints = [
        f"https://api.bitwarden.com/secrets/{org_id}",
        f"https://api.bitwarden.com/public/secrets/{org_id}",
    ]

    for url in endpoints:
        try:
            req = urllib.request.Request(url, headers=headers)
            with urllib.request.urlopen(req, timeout=10) as resp:
                data = json.loads(resp.read())

            secrets = {}
            items = data if isinstance(data, list) else data.get("data", [])
            for item in items:
                key = item.get("key", "")
                if key in SECRET_MAP:
                    sid = item.get("id", "")
                    req2 = urllib.request.Request(
                        f"{url}/{sid}", headers=headers
                    )
                    with urllib.request.urlopen(req2, timeout=10) as resp2:
                        secret_data = json.loads(resp2.read())
                        secrets[key] = secret_data.get("value", "")

            if secrets:
                return secrets

        except (urllib.error.URLError, urllib.error.HTTPError,
                json.JSONDecodeError, OSError, TimeoutError):
            continue

    return None


# ============================================================
# Source 3: .env fallback
# ============================================================
def fetch_via_env():
    """Parse .env file for API keys."""
    if not os.path.exists(ENV_FILE):
        return None

    secrets = {}
    with open(ENV_FILE) as f:
        for line in f:
            line = line.strip()
            if not line or line.startswith("#"):
                continue
            for bw_key, env_key in SECRET_MAP.items():
                if line.startswith(env_key + "="):
                    val = line.split("=", 1)[1]
                    val = val.strip().strip('"').strip("'")
                    if val and "..." not in val:  # skip redacted
                        secrets[bw_key] = val

    return secrets if secrets else None


# ============================================================
# Config sync
# ============================================================
def sync_config(secrets):
    """Update config.yaml with secret values."""
    if not os.path.exists(CONFIG_FILE):
        log(f"Config not found: {CONFIG_FILE}")
        return False

    with open(CONFIG_FILE) as f:
        content = f.read()

    changes = 0
    for env_key, bw_key in REVERSE_MAP.items():
        if bw_key not in secrets:
            continue
        val = secrets[bw_key]

        # Find the config line for this key
        pattern = re.compile(
            rf"^{re.escape(env_key)}:\s*['\"]?.*?['\"]?\s*(#.*)?$",
            re.MULTILINE
        )
        m = pattern.search(content)
        if m:
            # Preserve inline comment if any
            comment = ""
            cm = re.search(r"(#.*)$", m.group(0))
            if cm:
                comment = " " + cm.group(1)

            new_line = f"{env_key}: \"{val}\"{comment}"
            content = content[:m.start()] + new_line + content[m.end():]
            changes += 1

    if changes:
        with open(CONFIG_FILE, "w") as f:
            f.write(content)
        log(f"Updated {changes} keys in config.yaml")
        return True
    else:
        log("No keys updated in config.yaml")
        return False


# ============================================================
# Validation
# ============================================================
def check_keys():
    """Verify all 4 keys are present and non-empty."""
    keys = fetch_via_env()
    if not keys:
        log("FAIL: No keys found in .env")
        return False

    all_ok = True
    for bw_key, env_key in SECRET_MAP.items():
        val = keys.get(bw_key, "")
        if val and len(val) > 10:
            log(f"  ✓ {env_key}: present ({len(val)} chars)")
        else:
            log(f"  ✗ {env_key}: missing or too short")
            all_ok = False
    return all_ok


# ============================================================
# Main
# ============================================================
def main():
    args = set(sys.argv[1:])

    # Save token
    if "--save-token" in args:
        idx = sys.argv.index("--save-token")
        if idx + 1 < len(sys.argv):
            save_token(sys.argv[idx + 1])
            log("Token saved")
            return

    # Check only
    if "check" in args:
        ok = check_keys()
        sys.exit(0 if ok else 1)

    # Force .env mode
    use_env = "--from-env" in args

    # Try sources in order
    secrets = None
    source = ""

    if not use_env:
        secrets = fetch_via_api()
        if secrets:
            source = "Bitwarden API"
        else:
            secrets = fetch_via_windows_bws()
            if secrets:
                source = "Bitwarden (Windows CLI)"

    if not secrets:
        secrets = fetch_via_env()
        source = ".env"

    if not secrets:
        log("ERROR: No API keys found from any source")
        sys.exit(1)

    log(f"Source: {source} ({len(secrets)} keys)")

    # Output as shell env vars
    for bw_key, env_key in SECRET_MAP.items():
        val = secrets.get(bw_key, "")
        if val:
            print(f"export {env_key}={val}")

    # Sync config if requested
    if "sync" in args:
        sync_config(secrets)


if __name__ == "__main__":
    main()
