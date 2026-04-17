# Security Analysis of Test Task Files

I received a test task as a .zip archive from an external source. Before I start working on the actual challenge, I need you to perform a thorough security analysis of all files in this directory. Do NOT execute any code, install any dependencies, or open any external URLs during this analysis — only inspect statically.

## Files to analyze

The project folder contains:
- `README.md` — task description
- `welcome_packet.pdf` — orientation document containing a QR code
- `facility_exterior.png` — an image file (note: the extension may not match the actual format)
- `quarterly_output_tar.gz` — compressed archive with the data to be processed

## Analysis checklist

Please go through the following steps and report findings for each:

### 1. Archive inspection (without full extraction first)
- List the contents of `quarterly_output_tar.gz` using `tar -tzf` before extracting
- Check for path traversal attempts (entries containing `../` or absolute paths)
- Check for symlinks inside the archive
- Check for unexpected file types (executables, shell scripts, binaries)
- Only after confirming it's safe, extract into a dedicated subfolder like `./inspect/`

### 2. File type verification
- Run `file` on every extracted file to verify actual types match their extensions
- Flag any mismatches (e.g., a `.png` that is actually a JPEG, or a `.txt` that is actually a binary)
- Flag any executable permissions set on data files

### 3. PDF security analysis
For `welcome_packet.pdf`, check for:
- JavaScript (`/JS`, `/JavaScript` keys)
- Auto-actions (`/OpenAction`, `/AA`)
- Embedded files or attachments (`/EmbeddedFile`, `/Names` tree)
- External URIs and launch actions (`/URI`, `/Launch`)
- Suspicious metadata
- Use `pypdf` or `pdfid`-style inspection; also do a `strings` pass for quick sanity check

Additionally, decode any QR codes present in the PDF **offline** (render the PDF to image with `pdf2image`, then decode with `pyzbar`). Report the decoded URL(s) but do NOT fetch them.

### 4. Image analysis
For `facility_exterior.png`:
- Verify actual format vs extension
- Dump EXIF/metadata via PIL or `exiftool`-style inspection
- Check for appended data after the image end marker (common steganography vector)
- Report dimensions, color profile, and any unusual chunks

### 5. Data files content scan
For all extracted data files (.mdr, .csv, .txt, or whatever formats are present):
- Confirm they parse as their claimed format (JSON validates as JSON, CSV is well-formed, etc.)
- Grep for suspicious patterns across all data files:
  - URLs: `grep -rE 'https?://' .`
  - Shell-like strings: `grep -rE 'curl |wget |bash |eval\(|exec\(' .`
  - Base64-looking blobs (long unbroken strings of `[A-Za-z0-9+/=]{100,}`)
  - Reference to local filesystem paths, IP addresses, or credentials
- Report any findings

### 6. Summary of findings
Produce a final report with:
- Overall risk assessment (low / medium / high) with justification
- List of any external URLs discovered (from QR codes, PDFs, or data files) — do not fetch them, just list
- Any anomalies that are likely part of the challenge vs. genuinely suspicious
- Recommended next steps before I start working on the actual task

## Constraints

- Do not run `npm install`, `pip install`, or any package manager for the project itself
- Do not execute any script found in the archive
- Do not open or fetch any external URL discovered during analysis
- If a tool you need for analysis (`pypdf`, `pdf2image`, `pyzbar`, `Pillow`) is not installed, install only those inspection tools (not project dependencies) and proceed
- Work in a dedicated `./inspect/` subfolder so nothing is mixed with my future working directory

Start by listing the files in the current directory and proceed step by step.