"""Interface web de l'agrégateur.

Lancer :  python app.py   puis ouvrir http://127.0.0.1:5000
"""

import socket
import threading
import time
from datetime import datetime

from flask import Flask, redirect, render_template, request, url_for

from collecte import TIMEOUT, connect, fetch_all
from feeds import FEEDS

REFRESH_EVERY = 30 * 60  # rafraîchissement automatique toutes les 30 min
PAGE_SIZE = 100

socket.setdefaulttimeout(TIMEOUT)
app = Flask(__name__)
_lock = threading.Lock()


def refresh(force=False):
    if not _lock.acquire(blocking=False):
        return  # une collecte est déjà en cours
    try:
        fetch_all(force=force)
    finally:
        _lock.release()


def background_loop():
    while True:
        refresh()
        time.sleep(REFRESH_EVERY)


@app.template_filter("date")
def format_date(ts):
    if not ts:
        return ""
    d = datetime.fromtimestamp(ts)
    today = datetime.now().date()
    if d.date() == today:
        return d.strftime("%H:%M")
    return d.strftime("%d/%m %H:%M")


@app.route("/")
def index():
    source = request.args.get("source", "")
    hide_paid = request.args.get("gratuit") == "1"
    unread = request.args.get("nonlus") == "1"

    sql = "SELECT * FROM articles WHERE 1=1"
    params = []
    if source:
        sql += " AND source = ?"
        params.append(source)
    if hide_paid:
        sql += " AND access = 'free'"
    if unread:
        sql += " AND read = 0"
    sql += " ORDER BY published DESC LIMIT ?"
    params.append(PAGE_SIZE)

    conn = connect()
    try:
        articles = conn.execute(sql, params).fetchall()
        errors = conn.execute("SELECT url, message FROM feed_status WHERE ok = 0").fetchall()
        last = conn.execute("SELECT MAX(last_fetch) FROM feed_status").fetchone()[0]
    finally:
        conn.close()

    sources = sorted({f[0] for f in FEEDS})
    return render_template(
        "index.html", articles=articles, sources=sources, source=source,
        hide_paid=hide_paid, unread=unread, errors=errors, last=last,
        refreshing=_lock.locked(),
    )


@app.post("/lu")
def mark_read():
    link = request.form.get("link", "")
    conn = connect()
    try:
        conn.execute("UPDATE articles SET read = 1 WHERE link = ?", (link,))
        conn.commit()
    finally:
        conn.close()
    return ("", 204)


@app.post("/rafraichir")
def manual_refresh():
    threading.Thread(target=refresh, kwargs={"force": True}, daemon=True).start()
    return redirect(request.referrer or url_for("index"))


if __name__ == "__main__":
    threading.Thread(target=background_loop, daemon=True).start()
    # 127.0.0.1 : accessible uniquement depuis ta machine
    app.run(host="127.0.0.1", port=5000)
