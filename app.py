"""Photo Rescue by Meer Khan: the helper that runs PhotoRec for the website. Windows only; run as administrator."""
import atexit, ctypes, io, os, secrets, shutil, re, string, subprocess, sys, tempfile, threading, time, webbrowser, zipfile
from datetime import date, datetime
from pathlib import Path

from flask import Flask, abort, jsonify, request, send_file
from PIL import Image

HERE = Path(__file__).parent
PHOTOREC = Path(os.environ.get("PHOTOREC", HERE / "testdisk" / "photorec_win.exe"))
WORK = Path(tempfile.gettempdir()) / "photo-rescue"
TOKEN = secrets.token_hex(16)
# The one website allowed to talk to this helper, e.g. https://photo-rescue.vercel.app
SITE = (HERE / "site.txt").read_text(encoding="utf-8-sig").strip().rstrip("/")

if sys.stdout is None:  # the .exe has no console to print to
    sys.stdout = sys.stderr = open(os.devnull, "w")

app = Flask(__name__)
job = {"state": "idle", "folder": None, "error": "", "proc": None, "percent": 0, "eta": "", "cancel": False}
NO_WINDOW = 0x08000000  # CREATE_NO_WINDOW: PhotoRec gets a console that is never shown



def removable_drives():
    """Removable drives only, never the drive we save to."""
    k32, found = ctypes.windll.kernel32, []
    for letter in string.ascii_uppercase:
        root = f"{letter}:\\"
        if k32.GetDriveTypeW(root) != 2 or f"{letter}:" == WORK.drive.upper():
            continue
        try:
            size = shutil.disk_usage(root).total
        except OSError:
            continue
        found.append({"letter": letter, "size": size})
    return found


def date_taken(path):
    try:
        with Image.open(path) as img:
            raw = img.getexif().get_ifd(0x8769).get(36867)  # DateTimeOriginal
        return datetime.strptime(raw, "%Y:%m:%d %H:%M:%S").date()
    except Exception:  # damaged file or no date
        return None


def recovered():
    folder = job["folder"]
    return sorted(p for p in folder.rglob("*") if p.suffix.lower() in (".jpg", ".jpeg") and not re.match(r"t\d", p.name)) if folder else []


def matching(start, end):
    if start == "all":  # everything, including photos with wrong or missing dates
        return recovered()
    try:
        start, end = date.fromisoformat(start), date.fromisoformat(end)
    except (TypeError, ValueError):
        abort(400)
    return [p for p in recovered() if (d := date_taken(p)) and start <= d <= end]


def disk_number(letter):
    """PhotoRec opens the whole disk, so turn a drive letter into its disk number."""
    out = subprocess.check_output(
        ["powershell", "-NoProfile", "-Command", f"(Get-Partition -DriveLetter {letter}).DiskNumber"], text=True,
        stdin=subprocess.DEVNULL, creationflags=NO_WINDOW)
    return int(out.strip())


def update_progress():
    """PhotoRec names each file after the sector it was found at (f0251584.jpg)."""
    found = [int(m[1]) for p in recovered() if (m := re.match(r"f(\d+)", p.name))]
    if not found or not job["sectors"]:
        return
    done = min(max(found) / job["sectors"], 0.99)
    job["percent"] = int(done * 100)
    if done >= 0.05:  # too early to guess before this
        secs = (time.time() - job["started"]) * (1 - done) / done
        job["eta"] = f"about {round(secs / 60)} min left" if secs >= 90 else "about a minute left"


def stop_photorec():
    if job["proc"] and job["proc"].poll() is None:
        job["proc"].kill()


atexit.register(stop_photorec)


def run_scan(letter, folder):
    try:
        cmd = [str(PHOTOREC), "/log", "/d", str(folder / "recup_dir"), "/cmd",
               f"\\\\.\\PhysicalDrive{disk_number(letter)}",
               "partition_none,fileopt,everything,disable,jpg,enable,search"]
        proc = job["proc"] = subprocess.Popen(cmd, cwd=folder, creationflags=NO_WINDOW)
        finished = False
        while proc.poll() is None and not finished and not job["cancel"]:
            time.sleep(2)
            update_progress()
            log = folder / "photorec.log"
            # PhotoRec may sit at a menu when done; its log tells us the search has ended.
            finished = log.exists() and "Recovery completed" in log.read_text(errors="ignore")
        stop_photorec()
        if job["cancel"]:
            job.update(state="idle")
        elif finished or proc.returncode == 0:
            job.update(state="done", percent=100)
        else:
            job.update(state="failed", error="The scan stopped unexpectedly. Reconnect the card and try again.")
    except (OSError, ValueError, subprocess.CalledProcessError) as e:
        job.update(state="failed", error=str(e))


@app.before_request
def guard():
    # This runs as administrator, so only this computer and our own website get in.
    if request.host.split(":")[0] not in ("127.0.0.1", "localhost"):
        abort(403)
    if request.headers.get("Origin") not in (None, SITE):
        abort(403)
    if request.method == "POST" and request.headers.get("X-Token") != TOKEN:
        abort(403)


@app.after_request
def allow_site(response):
    if request.headers.get("Origin") == SITE:
        response.headers["Access-Control-Allow-Origin"] = SITE
        response.headers["Access-Control-Allow-Headers"] = "Content-Type, X-Token"
        response.headers["Access-Control-Allow-Private-Network"] = "true"
    return response


@app.get("/token")
def token():
    return jsonify(token=TOKEN)


@app.post("/quit")
def quit_helper():
    stop_photorec()
    threading.Timer(0.5, os._exit, [0]).start()
    return jsonify(ok=True)


@app.get("/drives")
def drives():
    return jsonify(removable_drives())


@app.post("/scan")
def scan():
    letter = (request.get_json(silent=True) or {}).get("letter")
    if job["state"] == "scanning":
        return jsonify(error="A scan is already running."), 409
    drive = next((d for d in removable_drives() if d["letter"] == letter), None)
    if not drive:
        return jsonify(error="Choose your memory card again."), 400
    if not PHOTOREC.exists():
        return jsonify(error=f"PhotoRec not found at {PHOTOREC}"), 500
    shutil.rmtree(WORK, ignore_errors=True)
    WORK.mkdir(parents=True, exist_ok=True)
    if shutil.disk_usage(WORK).free < drive["size"]:
        return jsonify(error="Not enough free space on this computer. You need at least the card's size."), 400
    job.update(state="scanning", folder=Path(tempfile.mkdtemp(dir=WORK)), error="", percent=0, eta="", cancel=False,
               sectors=drive["size"] // 512, started=time.time())
    threading.Thread(target=run_scan, args=(letter, job["folder"]), daemon=True).start()
    return jsonify(ok=True)


@app.get("/status")
def status():
    return jsonify(state=job["state"], error=job["error"], found=len(recovered()),
                   percent=job["percent"], eta=job["eta"],
                   elapsed=int(time.time() - job.get("started", time.time())) if job["state"] == "scanning" else 0)


@app.post("/cancel")
def cancel():
    job["cancel"] = True
    return jsonify(ok=True)


@app.get("/photos")
def photos():
    if request.args.get("live"):  # photos found so far; skip files PhotoRec is still writing
        now = time.time()
        done = [p for p in recovered() if now - p.stat().st_mtime > 3]
        paths = sorted(done, key=lambda p: p.stat().st_mtime)
    else:
        paths = matching(request.args.get("start"), request.args.get("end"))
    return jsonify([p.relative_to(job["folder"]).as_posix() for p in paths] if paths else [])


@app.get("/thumb/<path:name>")
def thumb(name):
    path = next((p for p in recovered() if p.relative_to(job["folder"]).as_posix() == name), None)
    if not path:
        abort(404)
    try:
        with Image.open(path) as img:
            img.thumbnail((320, 320))
            out = io.BytesIO()
            img.convert("RGB").save(out, "JPEG")
    except Exception:
        abort(404)
    out.seek(0)
    return send_file(out, mimetype="image/jpeg")


@app.get("/download")
def download():
    start, end = request.args.get("start"), request.args.get("end")
    paths = matching(start, end)
    if not paths or job["state"] != "done":
        abort(404)
    target = job["folder"] / "download.zip"
    with zipfile.ZipFile(target, "w") as zf:
        for p in paths:
            zf.write(p, p.name)
    return send_file(target, as_attachment=True, download_name="all_photos.zip" if start == "all" else f"photos_{start}_to_{end}.zip")


if __name__ == "__main__":
    threading.Timer(1, webbrowser.open, [SITE]).start()
    app.run(host="127.0.0.1", port=5000)
