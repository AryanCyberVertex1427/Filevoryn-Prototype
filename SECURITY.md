# Filevoryn security notes

## Scope

Filevoryn v0.1.0 is an educational Windows prototype for on-demand file integrity checks. It has no formal support window or guaranteed security update schedule.

## What a result means

- **Registration establishes trust.** Use a copy obtained from a source you trust. A file already altered before registration can still match its baseline later.
- **Baseline authentication** concerns the saved reference. If authentication fails, the application cannot establish that the reference is trustworthy. The result alone does not establish why it failed.
- **Verification is a point-in-time check.** A file can change after verification or be changed and restored between checks. Filevoryn does not continuously monitor files, prevent edits or recover earlier versions.
- **Local access matters.** Someone who controls the application, its authentication key or the Windows environment may be able to undermine the checks. Keep independent backups of important files.

## Handling an unexpected result

If a file is **Modified**, preserve the file and compare it with an independent trusted copy. If the key is unavailable or authentication fails, preserve the existing database and key while investigating. Replacing the reference before investigating can discard useful evidence.

## Keep local data private

Treat the authentication key, local database, registered fingerprints and file paths as private. A screenshot or copied fingerprint can reveal information about your files. Use disposable test data in demonstrations.

Keep local data, credentials, logs and exports outside public releases. Review the staged changes, earlier commits and screenshots before publishing. Ignore rules alone cannot remove data already committed.

## Dashboard dependencies

The dashboard now uses Tkinter for bundled artwork. Earlier copies pinned Pillow 13.0.0 ([CVE-2026-137940](https://github.com/advisories/GHSA-rr9w-vmjp-9cg9)). Use the updated source and a fresh virtual environment when upgrading. Installing the new requirements alone leaves previously installed packages in place.

## Reporting a concern

If the repository offers **Security → Report a vulnerability**, use that private channel. Otherwise, request a private reporting channel from the maintainer in a public issue and withhold sensitive details until one is available.

Include the affected version, Windows and Python versions, expected behavior, observed behavior and steps using synthetic files. Omit authentication keys, real databases, account details and personal file paths.
