# 📸 Photo Rescue

**Get deleted photos back from a memory card, filtered by the date they were taken, in a few clicks.**

Photo Rescue puts a clean, simple interface on top of [PhotoRec](https://www.cgsecurity.org/wiki/PhotoRec), a powerful open-source recovery tool that is hard to use. No partitions, no command line, no folder full of everything you ever deleted.

[**▶ Open the website**](https://YOUR-SITE.vercel.app) · [**⬇ Download PhotoRescue for Windows**](https://github.com/meerkh4n/photo-rescue/releases/latest) · Made by **Meer Khan**

> New here? Click \*\*Try the demo\*\* on the website. It runs a fake scan with sample pictures, with nothing to download.

<p align="center"><img src="docs/home.png" alt="Photo Rescue home page" width="780"></p>

## Why I built it

I lost photos from an SD card after an incomplete transfer. The free fix, PhotoRec, is a text-mode tool with no date filter that dumps every file you have ever deleted. Photo Rescue fixes that:

* **Pick a card and click scan.** No technical words.
* **Choose a date range**, or show everything (useful when the camera's clock was wrong).
* **Watch photos appear** while the scan runs, then **download one zip**.

<p align="center"><img src="docs/scanning.png" alt="Scanning screen with live photo previews" width="780"></p>
<p align="center"><img src="docs/results.png" alt="Results screen with date filter and download button" width="780"></p>

## How it works

A website cannot read deleted data from a memory card, because browsers block raw access to storage. So the project has two parts that talk to each other:

```mermaid
flowchart LR
    A\["Website (Vercel)"] -- "http://127.0.0.1" --> B\["PhotoRescue.exe helper"]
    B -- "runs, read-only" --> C\["PhotoRec"]
    C --> D\[("Temp folder")]
    B -- "dates, previews, zip" --> D
```

|Part|Language|Job|
|-|-|-|
|Website|HTML, CSS, JavaScript|Shows the screens, sends requests, checks progress every 2 seconds|
|Helper|Python (Flask)|Checks requests, starts PhotoRec in a background thread, reads EXIF dates, makes previews and the zip|
|Recovery engine|PhotoRec (C)|Searches the whole card for photo signatures and saves what it finds|
|Build|GitHub Actions (YAML)|Bundles Python, the helper and PhotoRec into one `.exe`|

**One scan:**

1. The page gets a random token from the helper, then asks for removable drives.
2. On **Scan**, the helper validates the drive, then starts PhotoRec on the physical disk in a background thread.
3. Progress comes from PhotoRec's own file names, which contain the position on the card where each photo was found.
4. Photos found so far are listed live. Each file's EXIF *Date taken* is read when you filter by date.
5. **Download** builds a zip of the chosen photos.

**Nothing is uploaded.** Photos never leave the computer.

## Features

* Detects removable drives and never offers the drive it saves to
* Hidden PhotoRec scan with progress, elapsed time and time left
* Live thumbnails while scanning
* Date-range filter, or "Show all photos"
* Ignores PhotoRec's tiny embedded thumbnails, so counts are real photos
* Clear message when no photos are found
* One-click zip download
* Built-in demo mode with generated sample photos

## Safety

* The card is opened read-only. Recovered files are never written back to it.
* The helper only accepts requests from this project's website, and needs a random token for actions that change anything.
* It only lists removable drives, so it won't scan the system disk by mistake.

## Honest limits

* Windows only, JPEG only (for now).
* Photos that were **overwritten** by new data cannot be recovered.
* Photos deleted from a laptop's internal SSD are usually gone, because of TRIM.
* Photos with missing or wrong dates only appear under **Show all photos**.
* Scan time depends mostly on the card and USB reader, because PhotoRec reads the whole card.
* The `.exe` is not code-signed yet, so Windows shows an "unknown publisher" warning. Click *More info → Run anyway*. The full source is here to read.
* Use Chrome or Edge. The browser may ask permission to connect to the helper on your computer.

## Project layout

```
app.py                      the helper: drives, PhotoRec, dates, previews, zip
web/index.html              the website, including demo mode
site.txt                    the website address the helper trusts
.github/workflows/build.yml builds PhotoRescue.exe with PhotoRec inside
docs/                       screenshots
```

## Run it from source (Windows)

1. Install Python 3.10 or newer.
2. Download [PhotoRec 7.2](https://www.cgsecurity.org/wiki/TestDisk_Download) and put its files in a folder named `testdisk` next to `app.py`.
3. Put your website address in `site.txt`.
4. Open a terminal **as administrator** and run:

```
pip install -r requirements.txt
python app.py
```

## Roadmap

* \[ ] Videos and RAW photo formats
* \[ ] "Show me only the photos I'm missing", by comparing against a folder you already have
* \[ ] Detect damaged photos and label them
* \[ ] Automated tests
* \[ ] Code signing for the installer
* \[ ] Hindi and Telugu

## Built with AI assistance

I built this with help from Claude (Anthropic), working step by step: designing the architecture, debugging real problems on my own computer (drive access, progress tracking, hosting), and testing with a real memory card. I can explain how each part works.

## Credits and licence

Recovery is done by [**PhotoRec**](https://www.cgsecurity.org/wiki/PhotoRec) by Christophe Grenier, licensed under GPL v2 or later. PhotoRescue.exe runs it as a separate, unmodified program. Its licence and source code are attached to each release.

The code in this repository is under the [MIT licence](LICENSE).

\---

Made by [**Meer Khan**](https://github.com/meerkh4n).

