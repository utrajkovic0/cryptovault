# 🔐 CryptoVault

A local-first password manager for Windows, written in Python. Your vault is a single encrypted file that never leaves your device — no server, no account, no sync.

> Final exam project — University Singidunum, Niš (2026).

## Features

- **Local encrypted vault** — all data lives in one AES-256 encrypted file (`vault.json`)
- **Master-password unlock** — one password to open the vault; nothing else to remember
- **Strong password generator** — 20-character passwords from an 88-character set (~129 bits of entropy), using a cryptographically secure RNG
- **Breach checking (HIBP)** — generated passwords are checked against Have I Been Pwned using *k-anonymity*, so the password itself never leaves your machine
- **Password strength indicator**
- **Search, add, view, copy and delete** entries
- **Auto-lock** after 5 minutes of inactivity
- **System tray** — runs in the background; copy a password straight from the tray menu

## Security design

| Layer | Choice |
|---|---|
| Key derivation | PBKDF2-HMAC-SHA256, **600,000 iterations** (OWASP recommendation) |
| Key / salt | 256-bit key, **32-byte random salt** (new on every save) |
| Encryption | **AES-256-CBC**, 16-byte random IV (new on every save), PKCS#7 padding |
| Master password | **Never stored** — not in plaintext, not as a hash. The key is derived on every unlock and lives only in memory |
| Breach check | HIBP **k-anonymity** — only the first 5 characters of the SHA-1 hash are sent; comparison happens locally |

**What the vault file holds:** only `salt`, `iv` and `ciphertext` (all Base64). Without the correct master password it is an unreadable sequence of bytes.

**Unlocking:** the master password is never compared against anything stored. It is used to *derive* the key, and the key is used to *attempt* decryption — a wrong password yields invalid data and is rejected.

## Threat model

The vault is designed to stay **entirely on the user's device**. The assumed threat is an attacker who obtains the encrypted vault file and attempts an **offline attack**. Under this model security rests on two things: the strength of the master password, and the cost of deriving the key (the 600,000 PBKDF2 iterations). A breach of someone else's infrastructure cannot expose a vault that never left the device.

## Tech stack

- **Python** + **Tkinter** (GUI)
- [`cryptography`](https://cryptography.io) — PBKDF2, AES
- `requests` — HIBP API
- `pystray`, `Pillow` — system tray icon
- `win10toast` — Windows notifications

## Getting started

```bash
pip install cryptography requests pystray Pillow win10toast
python gui.py
```

> Windows-targeted (uses `win10toast` for notifications).

On first run, choose **Novi trezor** (New vault) and set a master password.

## Project structure

```
crypto.py   # key derivation, encryption/decryption, password generator, HIBP check
vault.py    # serializes entries and reads/writes the encrypted vault.json
gui.py      # Tkinter UI — the only module the user interacts with
```

## Design notes & future work

The vault uses **AES-256-CBC**, which provides confidentiality. For the local-only threat model above this is sufficient, but a production version would move to **authenticated encryption (AES-GCM)** to also guarantee integrity and tamper-detection, and could adopt **Argon2** as the key-derivation function. The cryptographic layer is isolated in `crypto.py`, so it can be swapped without touching the UI.
