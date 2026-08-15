#!/usr/bin/env python3
"""Decrypt Chromium v10/v11 cookies (AES-GCM + DPAPI master key)."""
import json, base64, ctypes, ctypes.wintypes, sys, os, struct
from cryptography.hazmat.primitives.ciphers import Cipher, algorithms, modes

class DATA_BLOB(ctypes.Structure):
    _fields_ = [("cbData", ctypes.wintypes.DWORD), ("pbData", ctypes.c_char_p)]

crypt32 = ctypes.windll.crypt32
CryptUnprotectData = crypt32.CryptUnprotectData
CryptUnprotectData.argtypes = [
    ctypes.POINTER(DATA_BLOB), ctypes.c_wchar_p,
    ctypes.POINTER(DATA_BLOB), ctypes.c_void_p,
    ctypes.c_void_p, ctypes.c_uint32, ctypes.POINTER(DATA_BLOB)]
CryptUnprotectData.restype = ctypes.wintypes.BOOL

kernel32 = ctypes.windll.kernel32

def dpapi_decrypt(data):
    """Decrypt DPAPI blob. Returns None on failure."""
    if not data or len(data) < 5:
        return None
    # Remove "DPAPI" prefix if present
    if data[:5] == b'DPAPI':
        data = data[5:]
    data_in = DATA_BLOB(len(data), data)
    data_out = DATA_BLOB(0, None)
    ok = CryptUnprotectData(ctypes.byref(data_in), None, None, None, None, 0, ctypes.byref(data_out))
    if not ok:
        return None
    result = ctypes.string_at(data_out.pbData, data_out.cbData)
    kernel32.LocalFree(data_out.pbData)
    return result

def aes_gcm_decrypt(key, encrypted_value):
    """Decrypt Chrome v10/v11 encrypted cookie value with AES-256-GCM."""
    # Format: "v10" (3 bytes) + nonce (12 bytes) + ciphertext (includes 16-byte GCM tag)
    if len(encrypted_value) < 15:
        return None
    version = encrypted_value[:3]
    if version not in [b'v10', b'v11']:
        return None
    nonce = encrypted_value[3:15]
    ciphertext = encrypted_value[15:]
    if len(ciphertext) < 16:
        return None
    tag = ciphertext[-16:]
    payload = ciphertext[:-16]
    try:
        decryptor = Cipher(algorithms.AES(key), modes.GCM(nonce, tag)).decryptor()
        return decryptor.update(payload) + decryptor.finalize()
    except Exception as e:
        return None

# --- MAIN ---
appdata = os.environ.get('LOCALAPPDATA', os.path.expandvars(r'%LOCALAPPDATA%'))
local_state_path = os.path.join(appdata, '..', 'Roaming', 'secoresdk', '360se6', 'User Data', 'Local State')
local_state_path = os.path.normpath(local_state_path)
cookie_db = os.path.join(os.path.dirname(local_state_path), 'Default', 'Network', 'Cookies')

# Read local state
with open(local_state_path) as f:
    state = json.load(f)
encrypted_key_b64 = state.get('os_crypt', {}).get('encrypted_key', '')
if not encrypted_key_b64:
    print("ERROR: No encrypted_key in Local State")

encrypted_key = base64.b64decode(encrypted_key_b64)
if encrypted_key[:5] != b'DPAPI':
    print("ERROR: encrypted_key not DPAPI format")

print(f"Local State: {local_state_path}")
print(f"Cookie DB: {cookie_db}")
print(f"Encrypted key: {len(encrypted_key)} bytes (DPAPI)")

# Decrypt master key
master_key = dpapi_decrypt(encrypted_key)
if master_key is None:
    print("ERROR: Failed to decrypt master key")

print(f"Master key: {len(master_key)} bytes")
print(f"Master key hex (first 16): {master_key[:16].hex()}")

# Read cookies from DB
import sqlite3, shutil
tmp_db = os.path.join(os.environ['TEMP'], 'cookies_read.db')
try:
    shutil.copy2(cookie_db, tmp_db)
except:
    tmp_db = cookie_db

conn = sqlite3.connect(tmp_db)
cursor = conn.cursor()
cursor.execute("SELECT name, encrypted_value FROM cookies WHERE host_key LIKE '%mp.weixin.qq.com'")
rows = cursor.fetchall()
conn.close()
if tmp_db != cookie_db:
    try:
        os.remove(tmp_db)
    except:
        pass

print(f"\nFound {len(rows)} cookies")

# Decrypt each cookie
cookies = {}
for name, enc_val in rows:
    if not enc_val or len(enc_val) < 15:
        print(f"  SKIP {name}: too short ({len(enc_val) if enc_val else 0})")
        continue
    decrypted = aes_gcm_decrypt(master_key, enc_val)
    if decrypted:
        val = decrypted.decode('utf-8')
        cookies[name] = val
        print(f"  OK {name} = {val[:40]}...")
    else:
        print(f"  FAIL {name}: AES decryption failed (len={len(enc_val)}, ver={enc_val[:3]})")

# Save
out_dir = os.path.expanduser("~/.hermes")
os.makedirs(out_dir, exist_ok=True)
out_path = os.path.join(out_dir, "wechat_cookies.json")
with open(out_path, 'w', encoding='utf-8') as f:
    json.dump(cookies, f, ensure_ascii=False, indent=2)

print(f"\nOK. Saved {len(cookies)} cookies to {out_path}")
for key in ['slave_sid', 'slave_user', 'token', 'bizuin', 'data_ticket', 'rand_info']:
    if key in cookies and len(cookies[key]) > 3:
        print(f"  OK {key}: {cookies[key][:30]}...")
    else:
        print(f"  MISS {key}")

# Print cookie string
pairs = [f"{k}={v}" for k, v in cookies.items() if v]
print(f"\n=== COOKIE STRING ({len(pairs)} items) ===")
print("; ".join(pairs))
