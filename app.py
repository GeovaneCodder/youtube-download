"""App web para baixar playlists ou vídeos avulsos do YouTube em MP3."""
import os
import shutil
import tempfile
import threading
import uuid
import zipfile

from flask import Flask, jsonify, render_template, request, send_file
import yt_dlp

app = Flask(__name__)
DOWNLOAD_ROOT = os.path.join(tempfile.gettempdir(), "yt_mp3_jobs")
os.makedirs(DOWNLOAD_ROOT, exist_ok=True)
JOBS = {}  # job_id -> estado


def video_url(video_id):
    return f"https://www.youtube.com/watch?v={video_id}"


@app.route("/")
def index():
    return render_template("index.html")


@app.post("/api/info")
def info():
    url = (request.json or {}).get("url", "").strip()
    if not url.startswith(("http://", "https://")):
        return jsonify(error="URL inválida"), 400
    opts = {"quiet": True, "extract_flat": "in_playlist", "skip_download": True}
    try:
        with yt_dlp.YoutubeDL(opts) as ydl:
            data = ydl.extract_info(url, download=False)
    except Exception as exc:  # noqa: BLE001
        return jsonify(error=str(exc)), 400

    if data.get("_type") == "playlist":
        items = [
            {"id": e["id"], "title": e.get("title") or e["id"], "duration": e.get("duration")}
            for e in data.get("entries") or [] if e and e.get("id")
        ]
        return jsonify(type="playlist", title=data.get("title"), items=items)
    return jsonify(type="video", title=data.get("title"),
                   items=[{"id": data["id"], "title": data.get("title"), "duration": data.get("duration")}])


def run_job(job_id, ids):
    job = JOBS[job_id]
    out_dir = os.path.join(DOWNLOAD_ROOT, job_id)
    os.makedirs(out_dir, exist_ok=True)

    def hook(d):
        if d["status"] == "downloading":
            total = d.get("total_bytes") or d.get("total_bytes_estimate") or 0
            job["current_pct"] = int(d.get("downloaded_bytes", 0) * 100 / total) if total else 0

    opts = {
        "quiet": True,
        "format": "bestaudio/best",
        "outtmpl": os.path.join(out_dir, "%(title)s.%(ext)s"),
        "progress_hooks": [hook],
        "postprocessors": [{"key": "FFmpegExtractAudio", "preferredcodec": "mp3", "preferredquality": "192"}],
        "noplaylist": True,
    }
    with yt_dlp.YoutubeDL(opts) as ydl:
        for i, vid in enumerate(ids):
            job["current"] = i + 1
            job["current_pct"] = 0
            try:
                ydl.download([video_url(vid)])
                job["done"] += 1
            except Exception as exc:  # noqa: BLE001
                job["errors"].append(f"{vid}: {exc}")

    mp3s = [f for f in os.listdir(out_dir) if f.endswith(".mp3")]
    if not mp3s:
        job["status"] = "error"
        return
    if len(mp3s) == 1:
        job["file"] = os.path.join(out_dir, mp3s[0])
    else:
        zip_path = os.path.join(DOWNLOAD_ROOT, f"{job_id}.zip")
        with zipfile.ZipFile(zip_path, "w") as zf:
            for f in mp3s:
                zf.write(os.path.join(out_dir, f), f)
        job["file"] = zip_path
    job["status"] = "finished"


@app.post("/api/download")
def download():
    ids = [i for i in (request.json or {}).get("ids", []) if isinstance(i, str)]
    if not ids:
        return jsonify(error="Nenhum vídeo selecionado"), 400
    job_id = uuid.uuid4().hex
    JOBS[job_id] = {"status": "running", "total": len(ids), "done": 0,
                    "current": 0, "current_pct": 0, "errors": [], "file": None}
    threading.Thread(target=run_job, args=(job_id, ids), daemon=True).start()
    return jsonify(job_id=job_id)


@app.get("/api/status/<job_id>")
def status(job_id):
    job = JOBS.get(job_id)
    if not job:
        return jsonify(error="Job não encontrado"), 404
    return jsonify({k: v for k, v in job.items() if k != "file"})


@app.get("/api/file/<job_id>")
def get_file(job_id):
    job = JOBS.get(job_id)
    if not job or not job.get("file"):
        return jsonify(error="Arquivo indisponível"), 404
    return send_file(job["file"], as_attachment=True,
                     download_name=os.path.basename(job["file"]).replace(job_id, "playlist"))


if __name__ == "__main__":
    if not shutil.which("ffmpeg"):
        print("AVISO: ffmpeg não encontrado no PATH — a conversão para MP3 vai falhar.")
    app.run(debug=True, port=5000)
