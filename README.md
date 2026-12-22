# Photo Rescue

Made by Meer Khan.

Recover deleted JPEGs from a memory card, filtered by the date they were taken, and download them as one zip.
It runs as a web page on your own computer. Nothing is uploaded.

Recovery is done by [PhotoRec](https://www.cgsecurity.org/wiki/PhotoRec) (GPL v2+) by Christophe Grenier, run as a separate program.
This project adds the web interface, date filtering, previews and zip download.

## Run it (Windows)
1. Install Python 3.10 or newer.
2. Download TestDisk & PhotoRec from https://www.cgsecurity.org/wiki/TestDisk_Download and put its contents in a folder named `testdisk` here.
3. Open PowerShell **as administrator** in this folder:

       pip install -r requirements.txt
       python app.py

Put your website address in `site.txt` first. After that you can just double-click `start.bat`.

## Limits
- JPEG only, removable drives with a drive letter only.
- Overwritten photos cannot be recovered.
- Photos without a "Date taken" are not shown.
- Recovered files are held in your temp folder (`photo-rescue`) until the next scan.
- Early version: use it on a test card first.
