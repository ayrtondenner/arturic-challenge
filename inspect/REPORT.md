# Security Analysis — Arturic Challenge Task Files

**Target:** `macro_data_refinement/` (README.md, welcome_packet.pdf, facility_exterior.png, quarterly_output/) + the Employee Portal site linked from the QR code.
**Analyst approach:** fully offline for local artifacts; remote portal fetched to disk with `curl` and inspected statically — no browser rendering, no script execution, no form submission.
**Analysis date:** 2026-04-16.

---

## 1. Overall risk: **LOW**

All artifacts are exactly what they claim to be. No executable payloads, no path-traversal residue, no credentials, no shell commands, no steganographic trailers, no scripted PDF actions. Every byte of every file is consistent with a benign data-refinement exercise. Original SHA-256 hashes of 3 top-level files + 415 data files were re-verified at the end of the inspection; nothing was mutated.

The Employee Portal, fetched after the initial analysis, is a 5-file static site (4 HTML + 1 CSS) on S3/CloudFront. It contains one piece of client-side JavaScript (an in-browser SHA-256 access-code gate on `compliance.html`). That script is benign — it never calls the network, never submits the code anywhere, and only redirects `window.location.href` to a path whose name is a hex digest of the entered code. No trackers, no external fonts, no iframes, no forms that POST.

---

## 2. External URLs discovered

### From the QR code (decoded offline via `jsqr`)
| Source | URL | Status |
|---|---|---|
| QR code inside `welcome_packet.pdf` (page 1, embedded 370×370 PNG) | `https://d1ihdmbljgo2cz.cloudfront.net` | Fetched and inspected (see §4). |

### From the fetched portal HTML
| Where | Target | Type |
|---|---|---|
| `index.html`, nav + body | `index.html`, `directory.html`, `manual.html`, `compliance.html` | Relative links, same origin |
| all pages `<link rel="stylesheet">` | `style.css` | Relative link, same origin |
| `compliance.html` script | `window.location.href = <sha256hex>.html` (client-computed) | Same origin, dynamic |

No external URLs (no CDN fonts, no analytics, no tracking pixels, no third-party scripts). No references anywhere in the 415 data files.

---

## 3. Per-step findings

### Step 1 — Post-hoc archive checks
`quarterly_output_tar.gz` was already extracted and deleted by you before the analysis, so pre-extraction `tar -tzf` inspection wasn't possible. As substitutes:

- **Symlinks:** none.
- **Out-of-tree entries:** none — every file lives under `quarterly_output/sessions/{MDR,SA,WB}/`.
- **Executable bits / world-writable:** none on any data file.
- **Leftover archives:** none.
- **File counts:** MDR=261, SA=99, WB=55, total=415. Extension mix per dept: MDR = 247 .mdr + 10 .csv + 4 .txt; SA = 90 .csv + 8 .mdr + 1 .txt; WB = 46 .txt + 8 .mdr + 1 .csv.

Had the archive contained path-traversal entries (`../`), absolute paths, symlinks, or exec bits, they would have left tell-tale residue; there is none.

### Step 2 — File-type verification (`file(1)` on all 418 artifacts)
- `README.md` → ASCII text ✓
- `welcome_packet.pdf` → PDF 1.7, 15 111 bytes ✓
- `facility_exterior.png` → PNG 1920×1280, 8-bit RGB, non-interlaced ✓ (4.6 MB is consistent with an uncompressed-ish RGB image at that resolution)
- All 247 `*.mdr` → JSON text data ✓
- All 100 `*.csv` → CSV ASCII text ✓
- All 51 `*.txt` → ASCII text ✓
- No mismatches. No binary blobs hiding under data extensions.

### Step 3 — PDF analysis (`welcome_packet.pdf`)
- `pdfinfo` confirms: WeasyPrint 68.1 producer, 1 page, no JavaScript, no form, not encrypted.
- `pdfdetach` reports **0 embedded files**.
- `strings` + grep for `/JS`, `/JavaScript`, `/OpenAction`, `/AA`, `/Launch`, `/EmbeddedFile`, `/URI`, `/SubmitForm`, `/GoToR`, `/ImportData` → **no matches**.
- `strings` for `http://`, `https://`, `file://`, `ftp://` → **no matches** (the portal URL is only inside the QR image, not as PDF-level text).
- `pdftotext` extraction: standard welcome-packet copy. No obfuscated instructions.
- `pdfimages -list` shows **1 embedded image**: 370×370 RGB, 1806 bytes, at object 25. That's the QR code — decoded above.

### Step 4 — Image analysis (`facility_exterior.png`)
Static chunk walk via custom Node script (pngjs):
- Valid PNG signature; IEND at end-of-file; **0 bytes of trailing data** after IEND (no appended-payload steganography).
- Chunks: 1× IHDR, 1× iCCP, 1× eXIf, 71× IDAT, 1× IEND. **No** tEXt/iTXt/zTXt (no stashed text metadata). **No** non-standard private chunks.
- eXIf chunk: 140 bytes, GPS-only.
  - Lat: N 40° 21' 54.792"
  - Lon: W 74° 9' 50.207"
  - (~40.3652 N, −74.1640 W — central New Jersey area.)
- This matches the README's "Your facility photo serves as verification of your assigned location" — the GPS is intentional, not suspicious.

### Step 5 — Data-files content scan (415 files)
Ripgrep sweeps across `quarterly_output/`:

| Pattern | Hits |
|---|---|
| `https?://` | 0 |
| `curl/wget/bash/eval/exec/system/subprocess/popen/spawn\s*[\s(]` (case-insensitive) | 0 |
| IPv4 `\b\d{1,3}\.\d{1,3}\.\d{1,3}\.\d{1,3}\b` | 0 |
| `(password|secret|api_key|token|bearer|authorization|credential)\s*[:=]` (case-insensitive) | 0 |
| Absolute paths (`/etc/`, `/root/`, `/home/`, `/tmp/`, `C:\`, `\\`) | 0 |
| Long alnum runs `[A-Za-z0-9+/]{100,}={0,2}` | 1 file (`MDR/MDR-0156.mdr`) — false positive: single long JSON line with consecutive short `ref`/`category` fields, no base64 payload. |

Sample-parsed `.mdr` files as JSON, `.csv` files as CSV: every file parses cleanly. Schemas are uniform:
- **`.mdr`:** `{session_id, processor, department, timestamp, entries:[{ref, bin, value, category}]}`
- **`.csv`:** `session_id, processor, department, timestamp, ref, bin, output_metric, classification`
- **`.txt`:** simple `KEY: value` lines (SESSION, PROCESSOR, DEPARTMENT, …).

### Step 6 — Integrity verification
- All 3 top-level files: SHA-256 unchanged (`inspect/hashes/top_level.sha256` re-checked OK).
- All 415 files under `quarterly_output/`: SHA-256 unchanged (`inspect/hashes/quarterly_output.sha256` re-checked OK, quiet mode).
- `git status -- macro_data_refinement/` reports only `?? macro_data_refinement/` (never committed), meaning no file inside was modified during inspection.

---

## 4. Portal fetch & static analysis

After the initial offline pass cleared the local files, the QR-derived URL was fetched with `curl -sSL -o <file>` (no browser rendering, no redirects to external hosts, no script execution). Responses were written to `inspect/portal/` and inspected statically.

### Transport
- All 5 files returned **HTTP 200** from CloudFront in front of `AmazonS3` (headers in `inspect/portal/headers.txt`).
- `x-amz-server-side-encryption: AES256`, `cache-control: max-age=300`, `last-modified: Mon, 23 Feb 2026 05:05:24 GMT`. No redirects.
- Two intermittent `curl: (35) Recv failure: Connection reset by peer` errors during download; resolved on retry. Looks like transient TLS flakiness on the WSL side, not an attack.

### Files retrieved
| File | Size | SHA-256 |
|---|---|---|
| `index.html` | 2 796 B | `b84abdd3faa501130fe51a04b55edaee91cbc32929adc4c60744f36fa86b742e` |
| `directory.html` | 3 732 B | `c4c2e4090ced15438a4e52560bae9bd19ba8befc08c204e66db1091956c41802` |
| `manual.html` | 3 481 B | `7d9f77bd291f89a0f8ffb4b03c14a578fc4a0f8de7ab9ffa39f95543c8946dce` |
| `compliance.html` | 3 683 B | `f8c7f5247eaf41fece63d996ba5e8d1ef0c3b2ec964634fb44a33d8f6cf66b1f` |
| `style.css` | 10 216 B | `8a2288ec8b577b2fc4375294fc3b9dadbb72b26f1bac24da3e205f38f0322147` |

### Static scan results
- `<script>` tags: **1** — only inside `compliance.html` (analysed below).
- `<iframe>`, `<object>`, `<embed>`, `on*=` event handlers, `javascript:` URLs, `data:*;base64` inlines: **0**.
- `<form>`, `<input>`, `<button>`: **2** — the access-code input + submit button on `compliance.html` (client-only, described below).
- CSS `url(` / `@import` / `expression(` / `behavior:`: **0** (one hit for `scroll-behavior: smooth`, which is a safe CSS3 property, not IE's legacy behavior binding).
- External URLs in any portal file (excluding relative links): **0**. No fonts/CDN/analytics/trackers.

### `compliance.html` script analysis
Full source in `inspect/portal/compliance.html`, lines 49–93. Behaviour:
1. User types an access code into `#access-code`, hits Submit (or Enter).
2. Script uppercases + trims the input, computes `SHA-256(input)` via WebCrypto.
3. Compares the resulting hex digest **in constant time** to a baked-in hash `H = 38b19f2e76c9fa1e3ab74c80fb3e95b3cd761ce39b0e2359b6ac15e012220907`.
4. On match, computes `SHA-256(input + "arturic")` and **navigates to** `<pathHex>.html` via `window.location.href`. On mismatch, shows an error message.

Security assessment:
- **Pure client-side** — no `fetch`, no `XMLHttpRequest`, no form submission, no beacon. The code never leaves the browser.
- **No XSS surface** — the target URL is always a 64-char hex digest + `.html`, which is structurally safe and cannot inject markup.
- **Same-origin navigation** — it can only redirect to a sibling file on `d1ihdmbljgo2cz.cloudfront.net`.
- **No risk of code injection from user input** — input is only fed into WebCrypto, never into `eval` / `innerHTML` / template literals.
- Implementation detail: constant-time compare is a (minor) nice touch even though the hash itself isn't a secret; the real gate is *finding* the preimage. This is a challenge puzzle, not an auth mechanism.

**Conclusion:** the gate is safe to let a browser execute. The hidden page it redirects to will be served from the same S3 bucket — if/when you reach it, treat it with the same `curl`-first protocol as the rest of the site.

### Content summary of the portal (useful context for the real task)
- `directory.html` lists authoritative **departments** (MDR, SA, WB), **processors** (James.L, Nora.K, Arthur.B, Lena.P, Felix.G, Dr.Voss, Clara.M), **bins** (GR=Grief, BL=Bliss, AX=Anxiety, SP=Spite), and **categories** (alpha, beta, gamma, delta).
- `manual.html` spells out the six validation rules: department ∈ {MDR, SA, WB}; processor in the authorised list; bin ∈ {GR, BL, AX, SP}; category ∈ {alpha, beta, gamma, delta} (case-sensitive); value must be positive; timestamp must fall in Q4 2025 (2025-10-01 … 2025-12-31 inclusive).
- `compliance.html` hints: "Your facility access code corresponds to your assigned location. Consult your facility photograph for orientation." — i.e. the access code is derivable from the EXIF GPS in `facility_exterior.png`. Solving that puzzle is your job, not the security analyst's.

---

## 5. Anomalies — challenge quirk vs. genuinely suspicious

Everything in this section is **challenge-quirk, not a security issue**. I'm calling it out because the task objective is "sum of all **valid** entry values", which implies a validation rulebook probably keyed off these quirks.

- **Cross-department file placement.** Files with one department prefix living under another department's folder — e.g. `WB-0007.txt` in `SA/`, `MDR-0207.mdr` in `WB/`, `SA-*.csv` inside `MDR/`. Every department folder has some "foreign" files.
- **Mismatched `department` field inside the file** vs. the folder and vs. the filename prefix. Observed values include `TESTING`, `HR`, `QA`, and `MR` (likely a typo of `MDR`) in files that have an `SA-*` filename sitting in `MDR/`. This is almost certainly the validation puzzle — "valid" = self-consistent filename/folder/field.
- **Three file formats** across departments (JSON in `.mdr`, CSV in `.csv`, key/value text in `.txt`) with different value-column names (`value` vs. `output_metric`). That's a parsing challenge, not a threat.

No genuinely suspicious anomalies.

---

## 6. Recommended next steps before you start the real task

1. **Greenlight to proceed.** No quarantine needed. Both the local files and the portal are benign.
2. **Portal browsing is safe.** Rendering `compliance.html` in a browser is fine — the script only does client-side SHA-256 and a same-origin redirect. If the hidden page (name = `<sha256(code + "arturic")>.html`) serves downloadable spec files, re-apply the same `curl -sSL` protocol to fetch and inspect before using them.
3. **For solving the access code**, the hint + your EXIF GPS (N 40°21'54.8", W 74°9'50.2") is the intended path. Keep all preimage attempts local — the SHA-256 check is offline; there is nothing to rate-limit.
4. **Don't gitignore `inspect/`.** It contains useful audit artifacts (hashes, QR decode, EXIF dump, portal HTML, static scans) worth keeping in the repo as provenance.
5. **Keep the Node sandbox isolated.** `inspect/.node/` has only `jsqr` + `pngjs` — neither touches the challenge dataset. No pip-based venv was created (system lacked `python3-venv`); the Node sandbox is the only external dependency footprint.
6. **For the challenge itself,** use the six validation rules on `manual.html` (department allow-list, processor allow-list, bin allow-list, case-sensitive category allow-list, strictly-positive value, Q4 2025 timestamp window) as your filter. The cross-department filename/folder/internal-field mismatches you'll find are engineered to exercise those rules.

---

## 7. Artifacts produced by this analysis

| Path | Contents |
|---|---|
| `inspect/hashes/top_level.sha256` | SHA-256 of 3 top-level files |
| `inspect/hashes/quarterly_output.sha256` | SHA-256 of all 415 data files |
| `inspect/hashes/verification.txt` | Re-check log (all OK) |
| `inspect/pdf/content.txt` | `pdftotext` extraction of welcome_packet.pdf |
| `inspect/pdf/step3_static.txt` | pdfinfo / pdfdetach / strings-grep output |
| `inspect/pdf/img-000.png` | QR image extracted from PDF |
| `inspect/pdf/qr_decoded.txt` | Decoded QR payload |
| `inspect/image/report.txt` | PNG chunk walk + EXIF dump |
| `inspect/data/step1_archive_checks.txt` | symlinks / out-of-tree / exec-bit scan |
| `inspect/data/step2_filetype.txt` | `file(1)` results |
| `inspect/data/step5_samples.txt` | Sample parses of .mdr/.csv/.txt |
| `inspect/portal/headers.txt` | HTTP HEAD response from the portal |
| `inspect/portal/{index,directory,manual,compliance}.html`, `style.css` | Fetched portal assets |
| `inspect/portal/static_scan.txt` | Script/form/iframe/URL scan of portal |
| `inspect/.node/` | Offline decode scripts (jsqr QR, static PNG analyser, Exif parser) |
| `inspect/REPORT.md` | **This document** |
