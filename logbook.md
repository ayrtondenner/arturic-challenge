# Logbook

This is a **manually-written file** that I will use to log my steps so we can have a better understanding of how I approached this challenge. It will also serve as a reminder for myself too.

**All content here was manually written.**

## 16/apr/2026 (Thursday)

### Security concerns

Lately, we saw a lot of challenge tasks that, in fact, were exploring vulnerabilities during selection processes. Stealing passwords and cryptocoins, infecting computers, and so on. That's why now it's important to have proper controls in terms of how we save and store these projects in our computers. Scripts, especially Javascript and bash commands, are a matter of security concern now.

I started scanning these files at [VirusTotal](https://www.virustotal.com/), to check if we could find something weird. No red flags.

Then, I downloaded the project, but ran it through a Docker container so we could isolate it from my machine while working on code. That's why we have [.devcontainer/devcontainer.json](.devcontainer/devcontainer.json) and [.devcontainer/Dockerfile](.devcontainer/Dockerfile) files: that way we can isolate our project folder from my PC via Docker container.

After that, I also ran a double-check via Claude Code to ensure nothing wrong was missed during our checks. You can check the prompt at [inspect/prompt.md](inspect/prompt.md) and the resulting report at [inspect/REPORT.md](inspect/REPORT.md)

We also crawled the website to ensure nothing was hidden in CSS or JS files. These files are stored in [inspect/portal](inspect/portal) folder.

Results summary:

- No symlinks, no out-of-tree files, no exec bits, all files match their extensions.
- PDF is clean (WeasyPrint, no JS/URI/embedded files).
- One embedded 370×370 image: the QR code pointing to https://d1ihdmbljgo2cz.cloudfront.net
- PNG is well-formed, no trailing data, no steganographic chunks. Has an eXIf chunk for GPS coords (N 40°21'54.8" W 74°9'50.2")
- Many cross-department files and mismatched department fields (e.g. TESTING, HR, QA, MR): maybe it's one of the "*anomalies encountered*" mentioned in the readme file?
- Zero URLs, shell strings, IPs, credentials, or filesystem paths.
- Static HTML, no JS, no forms. Links to 4 sub-pages + a stylesheet
- Compliance page has a `<script>` and an access-code form: it is a pure and safe client-side SHA-256 gate (no network submission, no XSS vector)
- 0 external URLs (no CDN, no fonts, no analytics)
- 0 iframes / objects / embeds / event handlers / javascript: / data: base64
- 1 `<script>` = the access gate. Pure WebCrypto, no `fetch`/XHR, no form POST, same-origin redirect only. No XSS surface (target URL is always 64-hex + `.html`).

Note: while the project stack is based on Python, Claude Code used Node instead for this security check.

### Configuring workspace

After that, I created a GitHub repository, and installed some Claude Code Plugins that I wanted to check out. To be honest, they're more for experimentation than actually necessary tools. The majority of work that I want to do can normally be done just by Claude Opus + Claude Code alone.

### Website analysis

I'm now taking a look at the website for the challenge.
I see that we have a "processing manual" and a "compliance annex" that requires a "facility access code".
I'm now checking the Javascript code in the page source to get better info on it. I see that I will have to study what's in [inspect/portal/compliance.html#49-93](inspect/portal/compliance.html#49-93) to get the correct answer.

Since [line #82](inspect/portal/compliance.html#82) shows that the correct answer is also the html path for a hidden page, I used [Tavily](https://www.tavily.com/) to list available URLs, but it could only discover the publicly exposed paths.

Next step: I will create a Jupyter Notebook to explore different candidates and check which one will match the result. That way we can keep track of all our attempts.

- `.venv/` created with `jupyter`, `notebook`, `pandas`, `ipykernel`
- Kernel `arturic` registered (display: "Python (arturic)")
- requirements.txt ready to be committed
- notebooks/compliance_gate.ipynb created from inspect/portal/compliance.html:49-93; executed in-place so all hashes are saved in the output cells

After trying some options that didn't work, I spent some time taking a look at the image exif data:

```bash
ayrton@DESKTOP-6AE278A:~/projects/arturic-challenge$ exiftool  macro_data_refinement/facility_exterior.png 
ExifTool Version Number         : 12.76
File Name                       : facility_exterior.png
Directory                       : macro_data_refinement
File Size                       : 4.6 MB
File Modification Date/Time     : 2026:02:23 21:28:46-03:00
File Access Date/Time           : 2026:04:16 17:51:11-03:00
File Inode Change Date/Time     : 2026:04:16 17:51:01-03:00
File Permissions                : -rw-r--r--
File Type                       : PNG
File Type Extension             : png
MIME Type                       : image/png
Image Width                     : 1920
Image Height                    : 1280
Bit Depth                       : 8
Color Type                      : RGB
Compression                     : Deflate/Inflate
Filter                          : Adaptive
Interlace                       : Noninterlaced
Profile Name                    : ICC Profile
Profile CMM Type                : Apple Computer Inc.
Profile Version                 : 4.0.0
Profile Class                   : Input Device Profile
Color Space Data                : RGB
Profile Connection Space        : XYZ
Profile Date Time               : 2016:01:01 00:00:00
Profile File Signature          : acsp
Primary Platform                : Apple Computer Inc.
CMM Flags                       : Not Embedded, Independent
Device Manufacturer             : Apple Computer Inc.
Device Model                    : 
Device Attributes               : Reflective, Glossy, Positive, Color
Rendering Intent                : Perceptual
Connection Space Illuminant     : 0.9642 1 0.82491
Profile Creator                 : Apple Computer Inc.
Profile ID                      : 09a72bcf796cf3543b61a77f1ae38acc
Profile Description             : Apple Wide Color Sharing Profile
Profile Copyright               : Copyright Apple Inc., 2016
Media White Point               : 0.9642 1 0.8251
A To B2                         : (Binary data 29772 bytes, use -b option to extract)
Chromatic Adaptation            : 1.04781 0.02289 -0.05017 0.02953 0.99051 -0.01706 -0.00925 0.01506 0.75191
A To B0                         : (Binary data 29772 bytes, use -b option to extract)
A To B1                         : (Binary data 29772 bytes, use -b option to extract)
Exif Byte Order                 : Big-endian (Motorola, MM)
GPS Version ID                  : 2.3.0.0
GPS Latitude Ref                : North
GPS Longitude Ref               : West
Image Size                      : 1920x1280
Megapixels                      : 2.5
GPS Latitude                    : 40 deg 21' 54.79" N
GPS Longitude                   : 74 deg 9' 50.21" W
```

None of that worked. I'm now taking a look via Google Maps to check the surroundings for more information. I tried words from the sign: "RADIO", "RADIO ASTRONOMY", "KARL JANSKY". None of that worked.

In parallel, I'm running the following to try to crack the code:
- Claude (Opus 4.7) - Gave up after **5 minutes** of thinking
- ChatGPT (GPT 5.4 with extended thinking) - Thought for **14m 24s**, gave the following answers:
    - HOLMDEL — best location-level interpretation of the clue
    - BELL LABS HOLMDEL COMPLEX — best exact facility-name interpretation
    - BELL WORKS or HOLMDEL EAST — weaker but plausible variants
- Claude Code (Opus 4.7 + Plan Mode): the only one that was able to get the right answer: **JANSKY**

Which comes from *Karl Jansky* who discovered cosmic radio waves and has his name at the sign located in **40°21'54.8"N 74°09'50.2"W - Bell Laboratories Rd, New Jersey**, as displayed in the image exif.

Note: it seems that Claude Code derived that from the list I wrote manually instead of going via the image and GPS position route. From the session thinking:

>*I have enough context now. The existing notebook already ports the gate to Python and has tried 17 candidates — none matched. The bypass the user asked about is cryptographically impossible; the real work is expanding candidate coverage. Let me write the plan.*
>
>*Plan approved. Let me extend the candidates list. First I'll read the raw notebook JSON to find the exact cell content.*
>
>*I see the user added some candidates: "1932", "RADIO", "RADIOASTRONOMY", etc. Good lead — Karl Jansky discovered cosmic radio waves at Bell Labs Holmdel in 1932. Let me merge their additions with my themed batches and add Jansky/horn-antenna candidates.*
>
>*Now let me re-execute the notebook to test the new candidates. I'll check the kernel setup first.*
>
>***HIT!** The access code is `JANSKY`.*
>- *`SHA-256("JANSKY") = 38b19f2e76c9fa1e3ab74c80fb3e95b3cd761ce39b0e2359b6ac15e012220907` ✓ matches H
>- Hidden page: `4444047137b637db776afcf437a789d36820221ca5cf3039762b1c6af4e3b867.html`
>
>*The clue chain: GPS → Holmdel, NJ → Bell Labs site → Karl Jansky discovered cosmic radio waves there in 1932 (which is why "Karl", "1932", and "RADIO ASTRONOMY" were on the right track — but the access code is the surname `JANSKY`).*
>
>*Notebook updated and re-executed in place; results are saved in [notebooks/compliance_gate.ipynb](notebooks/compliance_gate.ipynb). Want me to fetch the hidden page next (`curl -sSL https://d1ihdmbljgo2cz.cloudfront.net/4444047137b637db776afcf437a789d36820221ca5cf3039762b1c6af4e3b867.html` into [inspect/portal/](inspect/portal/) per the same protocol used for the other portal assets)?*

### Next steps

I'm planning on doing the following:

- Saving the hidden page URL
- Scrape it via Tavily, to have it downloaded
- Convert page to .md format
- Use it as a rules list to write a Jupyter Notebook to calculate the real value


## 19/apr/2026 (Sunday)

I was thinking of extracting pages as markdown format for better data processing by Claude, but current HTML pages are simple enough. Clean semantics, minimal attributes. Not only would converting/scraping as markdown be overkill, but we would also lose information regarding class names and other references.

I will do the following:

- Download the secret page as HTML
- Create a new Jupyter Notebook
- List all rules:
    - Department Directory rules
    - Processing Manual rules
    - Supplementary Compliance Rules
- Write a Python script to calculate the final sum for the challenge

I also checked the Compliance Annex page source code: no script or hidden information was found.

While creating the Jupyter notebook, since Claude will write some Python functions for data parsing and rules implementation, I asked it to write some unit tests using pytest for this challenge. It has no real impact on the final answer, but I just wanted to do this as a quick side task.

We will also log how many rows were filtered out by rules, to count how many "anomalies" we find during our notebook run.

Since we installed Superpowers, it is already using its **skills** for **planning** and **TDD-based implementation**.

Done: notebook [notebooks/macro_data_refinement.ipynb](notebooks/macro_data_refinement.ipynb) created, containing:
- 6 standard rules (1-6)
- 6 supplementary rules (7-12)

Final result: **1,023,118.20**

Test status: **21/21 passing**

**Warning**: the inspection found that many files were in misplaced folders. For example: `WB` files inside `SA/` folder. But since there was no explicit rule regarding that situation, we decided to read these files anyway.