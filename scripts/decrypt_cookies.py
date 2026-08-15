#!/usr/bin/env python3
"""Decrypt Chromium cookies using Windows DPAPI (CryptUnprotectData)."""

import sqlite3
import ctypes
import ctypes.wintypes
import os
import sys
import json

# CryptUnprotectData API
class DATA_BLOB(ctypes.Structure):
    _fields_ = [("cbData", ctypes.wintypes.DWORD),
                ("pbData", ctypes.c_char_p)]

crypt32 = ctypes.windll.crypt32
CryptUnprotectData = crypt32.CryptUnprotectData
CryptUnprotectData.argtypes = [
    ctypes.POINTER(DATA_BLOB),  # pDataIn
    ctypes.c_wchar_p,           # ppszDataDescr (optional)
    ctypes.POINTER(DATA_BLOB),  # pOptionalEntropy (optional)
    ctypes.c_void_p,            # pvReserved
    ctypes.c_void_p,            # pPromptStruct
    ctypes.c_uint32,            # dwFlags
    ctypes.POINTER(DATA_BLOB),  # pDataOut
]
CryptUnprotectData.restype = ctypes.wintypes.BOOL

def decrypt_value(encrypted_blob):
    """Decrypt a DPAPI-encrypted cookie value."""
    if not encrypted_blob or len(encrypted_blob) == 0:
        return ""
    
    # Remove Chrome's 3-byte DPAPI prefix (v10/v11) if present
    # Chrome adds "DPAPI" prefix (4 bytes) to indicate the encryption method
    # Actually, Chrome just stores the raw DPAPI blob directly
    # The first 4 bytes might be a prefix or the actual blob starts right away
    
    blob_data = encrypted_blob
    
    # On Windows, CryptUnprotectData handles this
    data_in = DATA_BLOB(len(blob_data), blob_data)
    data_out = DATA_BLOB(0, None)
    
    try:
        success = CryptUnprotectData(
            ctypes.byref(data_in),  # pDataIn
            None,                   # ppszDataDescr - no description
            None,                   # pOptionalEntropy
            None,                   # pvReserved
            None,                   # pPromptStruct
            0,                      # dwFlags
            ctypes.byref(data_out)  # pDataOut
        )
        
        if not success:
            return None
        
        # Extract decrypted data
        result = ctypes.string_at(data_out.pbData, data_out.cbData)
        
        # Clean up
        crypt32.LocalFree(data_out.pbData)
        
        # Try UTF-8 first, then UTF-16LE (Chrome variants)
        try:
            return result.decode('utf-8')
        except UnicodeDecodeError:
            try:
                return result.decode('utf-16-le', errors='replace').strip('\x00')
            except:
                return result.decode('latin-1')
    except Exception as e:
        return f"<ERROR: {e}>"


def main(cookie_db=None):
    # Use argument or default to the latest 360 browser cookies
    if not cookie_db:
        # Auto-detect: if running on Windows, use Windows path; on WSL use /mnt/c
        if os.name == 'nt':
            cookie_db = r"C:\Users\P15\AppData\Roaming\secoresdk\360se6\User Data\Default\Network\Cookies"
        else:
            cookie_db = "/mnt/c/Users/P15/AppData/Roaming/secoresdk/360se6/User Data/Default/Network/Cookies"
    
    if not os.path.exists(cookie_db):
        print(f"File not found: {cookie_db}")
        return
    
    # Copy the file first (it might be locked by the browser)
    import shutil
    tmp_db = "/tmp/decrypt_cookies.db"
    try:
        shutil.copy2(cookie_db, tmp_db)
    except PermissionError:
        print("Permission denied - browser might be running. Kill 360se.exe first.")
        return
    
    conn = sqlite3.connect(tmp_db)
    cursor = conn.cursor()
    
    # Get all cookies for mp.weixin.qq.com
    cursor.execute("""
        SELECT host_key, name, encrypted_value, is_httponly, path, has_expires, 
               CASE WHEN expires_utc > 0 THEN expires_utc/1000000 - 11644473600 ELSE NULL END as expires_at
        FROM cookies 
        WHERE host_key LIKE '%mp.weixin.qq.com'
        ORDER BY name
    """)
    
    cookies = {}
    rows = cursor.fetchall()
    
    print(f"Found {len(rows)} weixin cookies\n")
    
    for host, name, enc_val, httponly, path, has_expires, expires_at in rows:
        if not enc_val or len(enc_val) == 0:
            print(f"  ❌ {host} | {name} | NO DATA")
            continue
        
        decrypted = decrypt_value(enc_val)
        
        if decrypted is None:
            print(f"  ❌ {host} | {name} | DECRYPT FAILED")
        else:
            cookies[name] = decrypted
            flag = "H" if httponly else ""
            expiry = f" | expires: {expires_at}" if expires_at and has_expires else ""
            print(f"  ✅ {name} = {decrypted[:60]}{'...' if len(decrypted) > 60 else ''} {flag}{expiry}")
    
    # Also get token from the cookie jar
    print("\n=== Additional cookies from other weixin domains ===")
    cursor.execute("""
        SELECT host_key, name, encrypted_value 
        FROM cookies 
        WHERE host_key LIKE '%weixin%' AND host_key NOT LIKE '%mp.weixin%'
        AND name IN ('token', 'wap_sid', 'sid', 'session')
    """)
    for host, name, enc_val in cursor.fetchall():
        if enc_val and len(enc_val) > 0:
            decrypted = decrypt_value(enc_val)
            if decrypted:
                print(f"  📎 {host} | {name} = {decrypted[:50]}")
                cookies[name] = decrypted
    
    conn.close()
    os.remove(tmp_db)
    
    # Export as JSON for the publish script
    if cookies:
        export_path = os.path.expanduser("~/.hermes/wechat_cookies.json")
        with open(export_path, 'w') as f:
            json.dump(cookies, f, ensure_ascii=False, indent=2)
        print(f"\n✅ 已导出 {len(cookies)} 条 cookies 到 {export_path}")
        print(f"   关键字段检查:")
        for key in ['slave_sid', 'slave_user', 'token', 'bizuin', 'data_ticket', 'rand_info']:
            val = cookies.get(key, '❌ MISSING')
            if val and len(val) > 3:
                print(f"   ✅ {key}: {val[:30]}...")
            else:
                print(f"   ❌ {key}: {val}")
    else:
        print("\n❌ 没有成功解密的 cookies")


if __name__ == "__main__":
    main(sys.argv[1] if len(sys.argv) > 1 else None)
