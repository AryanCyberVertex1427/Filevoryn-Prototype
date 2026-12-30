<p align="center"><img src="assets/shield.png" width="80" alt="Filevoryn shield"></p>

# Filevoryn

**Windows desktop prototype · v0.1.0 · Python**

Filevoryn answers a simple question. Has a file changed since you registered it?

Register a trusted file to save its SHA-256 fingerprint in a local SQLite database. Later, choose **Verify integrity** to compare the current fingerprint with the stored one. The dashboard shows the two fingerprints when available, with a copy button for each.

## Application preview

### Dashboard

The main dashboard displays the selected file, security status,
registered file count and verification results.

![Filevoryn dashboard](docs/screenshots/dashboard.png)

### Integrity verification — Unchanged

The current SHA-256 fingerprint matches the registered fingerprint,
and the stored baseline passes authentication.

![Unchanged file verification](docs/screenshots/verification-unchanged.png)

### Integrity verification — Modified

Filevoryn detects a change in file contents even when the file size
remains the same. The original and current fingerprints differ,
while the stored baseline remains authenticated.

![Modified file detection](docs/screenshots/verification-modified.png)

## Run on Windows



Use Python with Tkinter and a writable project folder. The development setup used Python 3.15.2 on Windows 11. Open PowerShell in the folder containing `main.py` and `requirements.txt`.

```powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe main.py
```

For later launches, run just the last command. Keep the `assets`, `core` and `ui` folders alongside `main.py`.

<details>
<summary>Dependency versions for this prototype</summary>

| Package | Version |
| --- | --- |
| customtkinter | 6.0.0 |
| darkdetect | 0.8.0 |
| packaging | 26.4 |
| pillow | 13.0.0 |
| pywin32 | 312 |

The installer reads [requirements.txt](requirements.txt). If installation fails, check the Python version and package availability in the same environment.

</details>

## Try it with a disposable file

1. Create a text file containing `Version one` and save it.
2. Choose **Select file**, open the file and click **Register file**.
3. Click **Verify integrity**. Expect **Unchanged** and matching fingerprints.
4. Add a character, save the same file and verify again. Expect **Modified** and different fingerprints.

The dashboard can show **Modified** alongside **Baseline authentication • Verified**. The saved reference passed authentication, and the current file differs from that reference.

## Interpret the results

| Result | What to do |
| --- | --- |
| Registered | Keep the saved fingerprint as the reference for future checks. |
| Already registered | Choose **Verify integrity** to compare against the existing reference. |
| Unchanged | The file matches the registered fingerprint at the time of the check. |
| Modified | Investigate the change before relying on the file. |
| Not registered | Confirm the file is trustworthy before registering it. |
| Authentication failed | Treat the stored fingerprint as untrusted. Consult the [security notes](SECURITY.md). |
| Key unavailable or database error | Resolve the access problem before drawing a conclusion. |

## Development

Run the unit tests from the project root.

```powershell
.\.venv\Scripts\python.exe -m unittest discover -s tests -v
```

The entry point is `main.py`. The dashboard lives in `ui/dashboard.py`. The `core` package handles hashing, verification, key management and local storage.

## Scope

Verification runs on demand. A match cannot establish who created a file, whether it contains malware or whether it was trustworthy at registration. See [SECURITY.md](SECURITY.md) for privacy guidance and limitations.
