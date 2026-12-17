import json
import os
import base64
from crypto import derive_key, encrypt, decrypt

VAULT_FILE = "vault.json"
SALT_LENGTH = 32

def save_vault(entries: list, master_password: str):
    salt = os.urandom(SALT_LENGTH)
    key = derive_key(master_password, salt)
    
    plaintext = json.dumps(entries, ensure_ascii=False)
    iv, ciphertext = encrypt(plaintext, key)
    
    vault = {
        "salt": base64.b64encode(salt).decode(),
        "iv": base64.b64encode(iv).decode(),
        "ct": base64.b64encode(ciphertext).decode()
    }
    
    with open(VAULT_FILE, "w", encoding="utf-8") as f:
        json.dump(vault, f, indent=2)

def load_vault(master_password: str) -> list:
    with open(VAULT_FILE, "r", encoding="utf-8") as f:
        vault = json.load(f)
    
    salt = base64.b64decode(vault["salt"])
    iv = base64.b64decode(vault["iv"])
    ciphertext = base64.b64decode(vault["ct"])
    
    key = derive_key(master_password, salt)
    
    try:
        plaintext = decrypt(iv, ciphertext, key)
        return json.loads(plaintext)
    except:
        raise ValueError("Pogresna master lozinka!")