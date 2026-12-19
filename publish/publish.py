#!/usr/bin/env python3
"""Publish approved videos to YouTube, Instagram Reels and TikTok (draft to inbox).

Runs inside GitHub Actions (.github/workflows/publish.yml). Standard library only.

  python publish/publish.py run        publish everything that is approved and due
  python publish/publish.py verify     print which account each platform is connected to
  python publish/publish.py check      validate every videos/<slug>/post.json (no network)

Each video has:
  videos/<slug>/post.json       what to post and when; "approved": true only after the owner's yes
  videos/<slug>/published.json  written by this script: what has been posted (never edit by hand)
  branch media/<slug>           holds video.mp4 (kept off main so clones stay small)

Credentials come from environment variables (GitHub secrets); a platform whose
secrets are missing is skipped, not failed. See publish/README.md.
"""
from __future__ import annotations

import datetime as dt
import json
import mimetypes
import os
import subprocess
import sys
import tempfile
import time
import urllib.error
import urllib.parse
import urllib.request
from pathlib import Path
from zoneinfo import ZoneInfo

ROOT = Path(__file__).resolve().parent.parent
CONFIG = json.loads((ROOT / "publish" / "config.json").read_text())
PLATFORMS = ("youtube", "instagram", "tiktok")
MAX_ATTEMPTS = 3  # per platform per video; after that a human must look
QUOTA_RETRY = dt.timedelta(hours=2)  # YouTube's upload cap ("uploadLimitExceeded"): wait, never give up
QUOTA_STALE = dt.timedelta(hours=1)  # a held video whose publish_at passed by more than this waits for a new slot
QUOTA_MARKS = ("uploadLimitExceeded", "exceeded the number of videos they may upload", "quotaExceeded",
               "rateLimitExceeded", "userRateLimitExceeded")


def quota_limited(err) -> bool:
    """True for YouTube's daily upload cap or API quota, which lift by themselves (not a failure of the video)."""
    return bool(err) and any(m in err for m in QUOTA_MARKS)


def quota_stale(post, s, now) -> bool:
    """A video held by YouTube's limits whose publish_at passed more than QUOTA_STALE ago. Uploading it now would
    make it public at once, together with every other held video (the burst of 2026-12-06), so it is not uploaded
    until post.json gets a new publish_at (the board's check job gives it the next free slot)."""
    return quota_limited(s.get("last_error")) and now > parse_when(post["publish_at"]) + QUOTA_STALE


class PublishError(Exception):
    pass


class SetupMissing(Exception):
    """Credentials for a platform are not configured; skip it quietly."""


# --------------------------------------------------------------------------- HTTP

class Http:
    """Tiny urllib wrapper. Tests replace `send` with a fake."""

    def send(self, method, url, headers=None, body=None, timeout=300):
        req = urllib.request.Request(url, data=body, method=method, headers=headers or {})
        try:
            with urllib.request.urlopen(req, timeout=timeout) as r:
                return r.status, dict(r.headers), r.read()
        except urllib.error.HTTPError as e:
            return e.code, dict(e.headers), e.read()

    def request(self, method, url, *, headers=None, json_body=None, form=None, data=None,
                expect=(200, 201), retries=3):
        headers = dict(headers or {})
        body = data
        if json_body is not None:
            body = json.dumps(json_body).encode()
            headers.setdefault("Content-Type", "application/json; charset=UTF-8")
        elif form is not None:
            body = urllib.parse.urlencode(form).encode()
            headers.setdefault("Content-Type", "application/x-www-form-urlencoded")
        for attempt in range(retries):
            try:
                status, rh, raw = self.send(method, url, headers, body)
            except OSError as e:  # network hiccup
                status, rh, raw = 0, {}, str(e).encode()
            if status in expect:
                return status, {k.lower(): v for k, v in rh.items()}, _json(raw)
            if status in (0, 429, 500, 502, 503, 504) and attempt < retries - 1:
                time.sleep(5 * (attempt + 1))
                continue
            raise PublishError(f"{method} {_redact(url)} -> HTTP {status}: {raw[:500]!r}")
        raise AssertionError("unreachable")


def _json(raw):
    try:
        return json.loads(raw) if raw else {}
    except ValueError:
        return {"_raw": raw[:500].decode(errors="replace")}


def _redact(url):
    p = urllib.parse.urlsplit(url)
    q = [(k, "***" if "token" in k.lower() else v) for k, v in urllib.parse.parse_qsl(p.query)]
    return urllib.parse.urlunsplit(p._replace(query=urllib.parse.urlencode(q)))


def env(*names):
    vals = [os.environ.get(n, "").strip() for n in names]
    missing = [n for n, v in zip(names, vals) if not v]
    if missing:
        raise SetupMissing("missing secrets: " + ", ".join(missing))
    return vals


def set_github_secret(name, value):
    """Store a rotated token back into the repo's secrets (needs GH_SECRETS_TOKEN)."""
    token = os.environ.get("GH_SECRETS_TOKEN", "").strip()
    repo = os.environ.get("GITHUB_REPOSITORY", "")
    if not token or not repo:
        print(f"  ! cannot save rotated {name}: GH_SECRETS_TOKEN not configured")
        return False
    r = subprocess.run(["gh", "secret", "set", name, "--repo", repo, "--body", value],
                       env={**os.environ, "GH_TOKEN": token}, capture_output=True, text=True)
    if r.returncode != 0:
        print(f"  ! saving {name} failed: {r.stderr.strip()[:300]}")
        return False
    print(f"  saved rotated {name}")
    return True


# --------------------------------------------------------------------------- YouTube

class YouTube:
    name = "youtube"

    def __init__(self, http):
        self.http = http
        cid, secret, refresh = env("YT_CLIENT_ID", "YT_CLIENT_SECRET", "YT_REFRESH_TOKEN")
        _, _, tok = http.request("POST", "https://oauth2.googleapis.com/token", form={
            "client_id": cid, "client_secret": secret,
            "refresh_token": refresh, "grant_type": "refresh_token"})
        self.auth = {"Authorization": "Bearer " + tok["access_token"]}

    def identity(self):
        _, _, r = self.http.request("GET", "https://www.googleapis.com/youtube/v3/channels"
                                    "?part=snippet,contentDetails&mine=true", headers=self.auth)
        items = r.get("items") or []
        if not items:
            raise PublishError("this Google sign-in has no YouTube channel")
        ch = items[0]
        return {"id": ch["id"], "title": ch["snippet"]["title"],
                "uploads": ch["contentDetails"]["relatedPlaylists"]["uploads"]}

    def check_account(self):
        me = self.identity()
        want = CONFIG["youtube"].get("channel_id", "")
        if me["id"] != want:
            raise PublishError(f"connected to YouTube channel {me['title']!r} ({me['id']}), "
                               f"but config.json expects channel_id {want!r}; refusing to post")
        return me

    def already_posted(self, me, title):
        _, _, r = self.http.request("GET", "https://www.googleapis.com/youtube/v3/playlistItems"
                                    f"?part=snippet&maxResults=25&playlistId={me['uploads']}",
                                    headers=self.auth)
        for it in r.get("items", []):
            if it["snippet"]["title"].strip() == title.strip():
                return it["snippet"]["resourceId"]["videoId"]
        return None

    def post(self, post, video, when, now):
        me = self.check_account()
        y = post["youtube"]
        dup = self.already_posted(me, y["title"])
        if dup:
            print(f"  YouTube already has {y['title']!r} ({dup}); recording it, not re-uploading")
            return {"id": dup, "url": f"https://youtube.com/shorts/{dup}", "note": "found existing"}
        status = {"selfDeclaredMadeForKids": bool(y.get("made_for_kids", False)),
                  "containsSyntheticMedia": bool(y.get("synthetic_media", False))}
        if when > now:
            status.update(privacyStatus="private", publishAt=iso_utc(when))
        else:
            status["privacyStatus"] = "public"
        meta = {"snippet": {"title": y["title"], "description": y.get("description", ""),
                            "tags": y.get("tags", []),
                            "categoryId": str(y.get("category_id", CONFIG["youtube"]["category_id"])),
                            "defaultLanguage": CONFIG["language"],
                            "defaultAudioLanguage": CONFIG["language"]},
                "status": status}
        size = video.stat().st_size
        _, h, _ = self.http.request(
            "POST", "https://www.googleapis.com/upload/youtube/v3/videos"
                    "?uploadType=resumable&part=snippet,status",
            headers={**self.auth, "X-Upload-Content-Type": "video/mp4",
                     "X-Upload-Content-Length": str(size)}, json_body=meta)
        _, _, r = self.http.request("PUT", h["location"], data=video.read_bytes(),
                                    headers={**self.auth, "Content-Type": "video/mp4"}, retries=1)
        vid = r["id"]
        result = {"id": vid, "url": f"https://youtube.com/shorts/{vid}",
                  "scheduled_for": status.get("publishAt", "now")}
        thumb = thumbnail_file(post, Path(post["_dir"])) if post.get("_dir") else None
        if thumb:
            outcome = self.thumbnail_when_processed(vid, thumb)
            if outcome:   # None: still processing; youtube_followups sets it on a later run
                result["thumbnail"] = outcome
        return result

    THUMB_WAIT, THUMB_POLL = 900, 15   # seconds: how long to wait for YouTube to finish processing (as in the geography hub)

    def thumbnail_when_processed(self, vid, image):
        """Set the custom thumbnail in the same run as the upload, once YouTube has processed the video
        (a thumbnail sent earlier may not be applied). Never fails the post. Returns "set", "refused: ...",
        or None when processing has not finished within THUMB_WAIT (the next run's follow-up tries again)."""
        waited = 0
        try:
            while not self.processed(vid):
                if waited >= self.THUMB_WAIT:
                    print(f"  YouTube is still processing after {waited} s; the thumbnail is set on a later run")
                    return None
                time.sleep(self.THUMB_POLL)
                waited += self.THUMB_POLL
        except Exception as e:  # could not read the processing state: leave it to the follow-up
            print(f"  could not check processing ({e}); the thumbnail is set on a later run")
            return None
        try:
            self.set_thumbnail(vid, image)
            print(f"  thumbnail set from {image.name}")
            return "set"
        except Exception as e:  # e.g. the channel may not set custom thumbnails: set it in YouTube Studio
            print(f"  ! thumbnail not set: {e}")
            return f"refused: {str(e)[:300]}"

    def go_public(self, vid, y):
        """Release a scheduled video now (the owner moved publish_at earlier)."""
        self.http.request("PUT", "https://www.googleapis.com/youtube/v3/videos?part=status", headers=self.auth,
                          json_body={"id": vid, "status": {"privacyStatus": "public",
                                     "selfDeclaredMadeForKids": bool(y.get("made_for_kids", False)),
                                     "containsSyntheticMedia": bool(y.get("synthetic_media", False))}})

    def processed(self, vid):
        """True once YouTube has finished processing the upload (a thumbnail sent earlier may not be applied)."""
        _, _, r = self.http.request("GET", "https://www.googleapis.com/youtube/v3/videos"
                                    f"?part=processingDetails&id={vid}", headers=self.auth)
        st = ((r.get("items") or [{}])[0].get("processingDetails") or {}).get("processingStatus")
        return st in ("succeeded", "failed", "terminated")

    def set_thumbnail(self, vid, image):
        """Custom thumbnail (YouTube accepts them on Shorts for eligible channels), as in the geography hub."""
        kind = mimetypes.guess_type(image.name)[0] or "image/jpeg"
        self.http.request("POST", "https://www.googleapis.com/upload/youtube/v3/thumbnails/set"
                          f"?videoId={vid}&uploadType=media", data=image.read_bytes(),
                          headers={**self.auth, "Content-Type": kind}, retries=2)


# --------------------------------------------------------------------------- Instagram

class Instagram:
    """Instagram Reels. Two kinds of token work:
    - a Meta business token (starts "EAA", e.g. the never-expiring system-user token from
      "API setup with Unified login"): graph.facebook.com, the file is uploaded directly;
      needs instagram.user_id in config.json;
    - an Instagram Login token (starts "IG"): graph.instagram.com; Meta must fetch the video
      from a public URL, served for a few minutes through a temporary tunnel."""
    name = "instagram"

    def __init__(self, http):
        self.http = http
        (self.token,) = env("IG_ACCESS_TOKEN")
        self.ig_login = self.token.startswith("IG")
        host = "graph.instagram.com" if self.ig_login else "graph.facebook.com"
        self.version = CONFIG["instagram"]["api_version"]
        self.base = f"https://{host}/{self.version}"
        self.auth = {"Authorization": "Bearer " + self.token}

    def identity(self):
        if self.ig_login:
            _, _, r = self.http.request("GET", self.base + "/me?fields=user_id,username",
                                        headers=self.auth)
            return {"id": r.get("user_id") or r.get("id"), "username": r.get("username")}
        uid = str(CONFIG["instagram"].get("user_id", "")).strip()
        if not uid:
            raise PublishError("set instagram.user_id in publish/config.json (the number shown "
                               "under the account in Meta's 'Generate access tokens')")
        _, _, r = self.http.request("GET", f"{self.base}/{uid}?fields=id,username",
                                    headers=self.auth)
        return {"id": r.get("id", uid), "username": r.get("username")}

    def check_account(self):
        me = self.identity()
        want = CONFIG["instagram"].get("username", "").lstrip("@").lower()
        if (me["username"] or "").lower() != want:
            raise PublishError(f"connected to Instagram @{me['username']}, but config.json "
                               f"expects @{want or '(not set)'}; refusing to post")
        return me

    def already_posted(self, me, caption):
        _, _, r = self.http.request("GET", f"{self.base}/{me['id']}/media"
                                    "?fields=id,caption,permalink&limit=10", headers=self.auth)
        for m in r.get("data", []):
            if (m.get("caption") or "").strip() == caption.strip():
                return m
        return None

    def post(self, post, video, when, now, public_url=None):
        me = self.check_account()
        ig = post["instagram"]
        dup = self.already_posted(me, ig["caption"])
        if dup:
            print("  Instagram already has this caption; recording it, not re-posting")
            return {"id": dup["id"], "url": dup.get("permalink"), "note": "found existing"}
        body = {"media_type": "REELS", "caption": ig["caption"]}
        if "share_to_feed" in ig:
            body["share_to_feed"] = bool(ig["share_to_feed"])
        if ig.get("thumb_offset_ms") is not None:
            body["thumb_offset"] = int(ig["thumb_offset_ms"])
        if self.ig_login:
            with (public_url or serve_publicly)(video) as url:
                body["video_url"] = url
                _, _, r = self.http.request("POST", f"{self.base}/{me['id']}/media",
                                            headers=self.auth, json_body=body)
                container = r["id"]
                self.wait_until_processed(container)
        else:
            body["upload_type"] = "resumable"
            _, _, r = self.http.request("POST", f"{self.base}/{me['id']}/media",
                                        headers=self.auth, json_body=body)
            container = r["id"]
            uri = r.get("uri") or f"https://rupload.facebook.com/ig-api-upload/{self.version}/{container}"
            _, _, up = self.http.request("POST", uri, data=video.read_bytes(), retries=1, headers={
                "Authorization": "OAuth " + self.token, "offset": "0",
                "file_size": str(video.stat().st_size)})
            if up.get("success") is False:
                raise PublishError(f"Instagram upload failed: {up}")
            self.wait_until_processed(container)
        _, _, r = self.http.request("POST", f"{self.base}/{me['id']}/media_publish",
                                    headers=self.auth, json_body={"creation_id": container})
        _, _, m = self.http.request("GET", f"{self.base}/{r['id']}?fields=permalink",
                                    headers=self.auth)
        return {"id": r["id"], "url": m.get("permalink")}

    def wait_until_processed(self, container):
        for _ in range(30):  # Meta processes the video; up to ~10 min
            time.sleep(20)
            _, _, s = self.http.request("GET", f"{self.base}/{container}?fields=status_code,status",
                                        headers=self.auth)
            if s.get("status_code") == "FINISHED":
                return
            if s.get("status_code") in ("ERROR", "EXPIRED"):
                raise PublishError(f"Instagram could not process the video: {s}")
        raise PublishError("Instagram was still processing after 10 minutes")

    def refresh_token(self):
        if not self.ig_login:
            print("  Instagram: business token, does not need refreshing")
            return
        _, _, r = self.http.request("GET", "https://graph.instagram.com/refresh_access_token"
                                    "?grant_type=ig_refresh_token&access_token=" + self.token)
        days = int(r.get("expires_in", 0)) // 86400
        print(f"  Instagram token refreshed, valid for {days} more days")
        if r["access_token"] != self.token:
            set_github_secret("IG_ACCESS_TOKEN", r["access_token"])


class serve_publicly:
    """Serve one file at a temporary https://*.trycloudflare.com URL (Cloudflare quick
    tunnel, no account) for as long as the `with` block runs."""

    def __init__(self, path):
        self.path = Path(path)

    def __enter__(self):
        import re
        import secrets
        self.dir = tempfile.mkdtemp()
        name = secrets.token_hex(12) + self.path.suffix  # unguessable file name
        os.symlink(self.path.resolve(), os.path.join(self.dir, name))
        port = "8765"
        self.server = subprocess.Popen([sys.executable, "-m", "http.server", port, "--bind",
                                        "127.0.0.1", "--directory", self.dir],
                                       stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        self.tunnel = subprocess.Popen(["cloudflared", "tunnel", "--no-autoupdate", "--url",
                                        f"http://127.0.0.1:{port}"],
                                       stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True)
        base, deadline = None, time.time() + 60
        while time.time() < deadline and not base:
            line = self.tunnel.stdout.readline()
            m = re.search(r"https://[a-z0-9-]+\.trycloudflare\.com", line or "")
            base = m.group(0) if m else None
        if not base:
            self.__exit__(None, None, None)
            raise PublishError("could not open a temporary public link for Instagram")
        url = f"{base}/{name}"
        for _ in range(30):  # wait until the tunnel answers from the outside
            try:
                with urllib.request.urlopen(urllib.request.Request(url, method="HEAD"), timeout=10) as r:
                    if r.status == 200:
                        return url
            except OSError:
                pass
            time.sleep(2)
        self.__exit__(None, None, None)
        raise PublishError("temporary public link never became reachable")

    def __exit__(self, *exc):
        for p in (getattr(self, "tunnel", None), getattr(self, "server", None)):
            if p:
                p.terminate()


# --------------------------------------------------------------------------- TikTok

class TikTok:
    """Sends the video to the TikTok app's inbox as a draft; the owner taps Post."""
    name = "tiktok"
    CHUNK = 10 * 1024 * 1024

    def __init__(self, http):
        self.http = http
        key, secret, refresh = env("TIKTOK_CLIENT_KEY", "TIKTOK_CLIENT_SECRET", "TIKTOK_REFRESH_TOKEN")
        _, _, r = http.request("POST", "https://open.tiktokapis.com/v2/oauth/token/", form={
            "client_key": key, "client_secret": secret,
            "grant_type": "refresh_token", "refresh_token": refresh})
        if "access_token" not in r:
            raise PublishError(f"TikTok token refresh failed: {r}")
        self.auth = {"Authorization": "Bearer " + r["access_token"]}
        self.open_id = r.get("open_id")
        if r.get("refresh_token") and r["refresh_token"] != refresh:
            set_github_secret("TIKTOK_REFRESH_TOKEN", r["refresh_token"])

    def identity(self):
        _, _, r = self.http.request("GET", "https://open.tiktokapis.com/v2/user/info/"
                                    "?fields=open_id,display_name", headers=self.auth)
        u = (r.get("data") or {}).get("user") or {}
        return {"open_id": u.get("open_id", self.open_id), "display_name": u.get("display_name")}

    def check_account(self):
        want = CONFIG["tiktok"].get("open_id", "")
        if self.open_id != want:
            me = self.identity()
            raise PublishError(f"connected to TikTok {me['display_name']!r} (open_id {self.open_id}), "
                               f"but config.json expects open_id {want!r}; refusing to post")

    def post(self, post, video, when, now):
        self.check_account()
        size = video.stat().st_size
        if size <= 64 * 1024 * 1024:  # TikTok takes files up to 64 MB in one piece
            chunk, count = size, 1
        else:
            chunk, count = self.CHUNK, size // self.CHUNK  # last chunk absorbs the remainder
        _, _, r = self.http.request(
            "POST", "https://open.tiktokapis.com/v2/post/publish/inbox/video/init/",
            headers=self.auth, json_body={"source_info": {
                "source": "FILE_UPLOAD", "video_size": size,
                "chunk_size": chunk, "total_chunk_count": count}})
        data = r.get("data") or {}
        if not data.get("upload_url"):
            raise PublishError(f"TikTok refused the upload: {r.get('error')}")
        blob = video.read_bytes()
        for i in range(count):
            start = i * chunk
            end = size if i == count - 1 else start + chunk
            self.http.request("PUT", data["upload_url"], data=blob[start:end], retries=1,
                              headers={"Content-Type": "video/mp4",
                                       "Content-Range": f"bytes {start}-{end - 1}/{size}"},
                              expect=(200, 201, 206))
        return {"publish_id": data.get("publish_id"),
                "note": "draft sent to the TikTok app inbox; open TikTok and tap Post"}


# --------------------------------------------------------------------------- planning

def parse_when(value):
    """'2026-11-20 19:00' is read in config timezone; ISO strings with an offset are kept."""
    tz = ZoneInfo(CONFIG["timezone"])
    t = dt.datetime.fromisoformat(value.replace("Z", "+00:00"))
    return t if t.tzinfo else t.replace(tzinfo=tz)


def iso_utc(t):
    return t.astimezone(dt.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def load_posts():
    for f in sorted((ROOT / "videos").glob("*/post.json")):
        slug = f.parent.name
        state_file = f.parent / "published.json"
        state = json.loads(state_file.read_text()) if state_file.exists() else {}
        post = json.loads(f.read_text())
        post["_dir"] = str(f.parent)   # in memory only: where thumbnail.jpg sits (never written back)
        yield slug, post, state, state_file


def thumbnail_file(post, folder):
    """The custom thumbnail next to post.json: the one named in youtube.thumbnail, else thumbnail.png or .jpg."""
    named = ((post.get("youtube") or {}).get("thumbnail") or "").strip()   # "thumbnail": "thumbnail.jpg", as in the geography hub
    return next((f for f in ([folder / named] if named else [])
                 + [folder / "thumbnail.png", folder / "thumbnail.jpg"] if f.is_file()), None)


def validate(slug, post):
    errs = []
    if "publish_at" not in post:
        errs.append("publish_at is missing")
    else:
        try:
            parse_when(post["publish_at"])
        except ValueError:
            errs.append(f"publish_at {post['publish_at']!r} is not a date like 2026-11-20 19:00")
    if not any(post.get(p) for p in PLATFORMS):
        errs.append("no platform section (youtube / instagram / tiktok)")
    y = post.get("youtube")
    if y:
        if not y.get("title") or len(y["title"]) > 100 or "<" in y["title"] or ">" in y["title"]:
            errs.append("youtube.title must be 1-100 characters without < or >")
        if len(y.get("description", "").encode()) > 5000:
            errs.append("youtube.description is over 5000 bytes")
        tags = y.get("tags", [])
        if sum(len(t) + (2 if " " in t else 0) for t in tags) + max(len(tags) - 1, 0) > 500:
            errs.append("youtube.tags are over YouTube's 500-character total")
        if y.get("thumbnail"):
            img = ROOT / "videos" / slug / y["thumbnail"]
            if not img.is_file():
                errs.append(f"youtube.thumbnail {y['thumbnail']!r} not found next to post.json")
            elif img.suffix.lower() not in (".jpg", ".jpeg", ".png") or img.stat().st_size > 2_000_000:
                errs.append("youtube.thumbnail must be a .jpg or .png under 2 MB")
    ig = post.get("instagram")
    if ig and (not ig.get("caption") or len(ig["caption"]) > 2200):
        errs.append("instagram.caption must be 1-2200 characters")
    return errs


def due(post, state, platform, now):
    """Should `platform` be attempted for this post now?"""
    if not post.get("approved") or not post.get(platform):
        return False
    s = state.get(platform, {})
    if s.get("done"):
        return False
    if platform == "youtube" and quota_limited(s.get("last_error")):
        # YouTube's daily upload cap is a wait, not a failure: try again once QUOTA_RETRY has passed,
        # however many attempts were recorded before (videos refused on 2026-11-29 counted 3).
        if quota_stale(post, s, now):
            return False
        last = s.get("last_attempt")
        return not last or now >= parse_when(last) + QUOTA_RETRY
    if s.get("attempts", 0) >= MAX_ATTEMPTS:
        return False
    if platform == "youtube":
        return True  # uploaded at once; YouTube itself releases it at publish_at
    return now >= parse_when(post["publish_at"])


def fetch_video(slug, post):
    branch = post.get("media_branch", f"media/{slug}")
    out = Path(tempfile.mkdtemp()) / "video.mp4"
    subprocess.run(["git", "fetch", "--depth", "1", "origin", f"refs/heads/{branch}"],
                   cwd=ROOT, check=True, capture_output=True)
    with out.open("wb") as fh:
        subprocess.run(["git", "show", "FETCH_HEAD:video.mp4"], cwd=ROOT, check=True, stdout=fh)
    return out


def save_state(state_file, state, slug, platform):
    state_file.write_text(json.dumps(state, indent=2) + "\n")
    if os.environ.get("GITHUB_ACTIONS") != "true":
        return
    rel = str(state_file.relative_to(ROOT))
    # The bot's name goes on every git call, not only on the commit: the rebase below also writes commits, and
    # the runner has no identity of its own ("empty ident name", 2026-11-26, when main moved during a run).
    who = ["-c", "user.name=publish-bot", "-c", "user.email=publish-bot@users.noreply.github.com"]
    git = lambda *a: subprocess.run(["git", *who, *a], cwd=ROOT, check=True, capture_output=True)
    git("add", rel)
    git("commit", "-m", f"Record {platform} publishing of {slug} [skip ci]")
    err = ""
    for attempt in range(5):  # someone may have pushed meanwhile
        try:
            # deep enough to find the common ancestor: the checkout is shallow, and a push to main during the run
            # left `pull --rebase --depth 1` with no shared history to rebase onto (seen in the geography hub)
            git("fetch", "--depth", "200", "origin", "main")
            try:
                git("rebase", "FETCH_HEAD")
            except subprocess.CalledProcessError:
                subprocess.run(["git", "rebase", "--abort"], cwd=ROOT, capture_output=True)
                # A queued run starts from the commit that queued it, so it can record a video that a run before it
                # already recorded ("found existing"): its published.json then clashes with the newer one on main and
                # the run failed although the video was up (2026-12-19, five failed runs on four hubs). Merge the two
                # records on top of main instead.
                _record_on_main(rel, state, git, f"Record {platform} publishing of {slug} [skip ci]")
            git("push", "origin", "HEAD:main")
            return
        except subprocess.CalledProcessError as e:
            err = (e.stderr or b"").decode(errors="replace").strip()[-300:]
            subprocess.run(["git", "rebase", "--abort"], cwd=ROOT, capture_output=True)
            time.sleep(3 * (attempt + 1))
    raise PublishError(f"could not push published.json: {err}")


def _merge_records(theirs, ours):
    """published.json on main (theirs) and this run's (ours): per platform, a record of the same video is merged
    (this run's fields win), and the record that says the video is up is kept over one that does not."""
    merged = dict(theirs)
    for key, mine in ours.items():
        other = theirs.get(key)
        if isinstance(mine, dict) and isinstance(other, dict):
            if other.get("id") and mine.get("id") and other["id"] != mine["id"]:
                continue                                  # never replace the record of the video already on main
            if (other.get("done") or other.get("id")) and not (mine.get("done") or mine.get("id")):
                continue
            merged[key] = {**other, **mine}
        else:
            merged[key] = mine
    return merged


def _record_on_main(rel, state, git, message):
    shown = subprocess.run(["git", "show", f"FETCH_HEAD:{rel}"], cwd=ROOT, capture_output=True)
    theirs = json.loads(shown.stdout) if shown.returncode == 0 and shown.stdout.strip() else {}
    merged = _merge_records(theirs, state)
    state.clear()
    state.update(merged)                                  # later saves in this run keep what main had
    git("reset", "-q", "--mixed", "FETCH_HEAD")           # drop this run's clashing commit; files on disk stay
    (ROOT / rel).write_text(json.dumps(merged, indent=2) + "\n")
    git("add", rel)
    if subprocess.run(["git", "diff", "--cached", "--quiet"], cwd=ROOT).returncode != 0:
        git("commit", "-m", message)


CLIENTS = {"youtube": YouTube, "instagram": Instagram, "tiktok": TikTok}



def slot_holders(posts):
    """One video per slot, always (owner, 2026-12-08: "every channel ... always 1 slot per video"). For each
    publish_at, the video that holds it is the one already on YouTube, else the first approved one in order;
    any other approved video with the same publish_at is not uploaded (published.json: youtube.slot_conflict)
    until its post.json gets a slot of its own."""
    holders = {}
    for uploaded in (True, False):
        for slug, post, state, _ in posts:
            if not (post.get("approved") and post.get("youtube") and post.get("publish_at")):
                continue
            if bool((state.get("youtube") or {}).get("done")) != uploaded:
                continue
            try:
                holders.setdefault(parse_when(post["publish_at"]), slug)
            except ValueError:
                continue
    return holders


def run(http=None, now=None, fetch=fetch_video):
    http = http or Http()
    now = now or dt.datetime.now(dt.timezone.utc)
    clients, failures = {}, 0
    yt_quota_hit = False
    # Earliest publish_at first (2026-12-08): when YouTube's daily upload limit stops a run part way, the video
    # due soonest is the one already uploaded.
    posts = sorted(load_posts(), key=lambda x: str(x[1].get("publish_at") or "~"))
    holders = slot_holders(posts)
    for slug, post, state, state_file in posts:
        errs = validate(slug, post)
        if errs:
            print(f"{slug}: post.json has problems, skipping: {'; '.join(errs)}")
            failures += post.get("approved", False)
            continue
        yt = state.get("youtube", {})
        if post.get("approved") and not yt.get("done") and quota_stale(post, yt, now) and not yt.get("needs_new_slot"):
            yt["needs_new_slot"] = True   # read by the board's check job, which picks the next free slot
            print(f"{slug}: held by YouTube's limits past its publish_at; waiting for a new slot in post.json")
            save_state(state_file, state, slug, "youtube")
        todo = [p for p in PLATFORMS if due(post, state, p, now) and not (p == "youtube" and yt_quota_hit)]
        holder = holders.get(parse_when(post["publish_at"])) if post.get("publish_at") else None
        if "youtube" in todo and holder not in (None, slug):
            todo.remove("youtube")   # one video per slot: this slot belongs to another video
            ys = state.setdefault("youtube", {})
            print(f"{slug}: not uploaded: its slot {post['publish_at']} is held by {holder}; give it a free slot")
            if ys.get("slot_conflict") != holder:
                ys["slot_conflict"] = holder
                save_state(state_file, state, slug, "youtube")
        if not todo:
            continue
        try:
            video = fetch(slug, post)
        except Exception as e:
            print(f"{slug}: could not get the video from its media branch, skipping: {e}")
            failures += 1
            continue
        when = parse_when(post["publish_at"])
        for platform in todo:
            print(f"{slug}: {platform} ...")
            s = state.setdefault(platform, {})
            try:
                if platform not in clients:
                    clients[platform] = CLIENTS[platform](http)
                result = clients[platform].post(post, video, when, now)
            except SetupMissing as e:
                print(f"  skipped: {e} (see publish/README.md)")
                if not s:
                    state.pop(platform)
                continue
            except Exception as e:  # record and move on to the next platform
                if platform == "youtube" and quota_limited(str(e)):
                    yt_quota_hit = True   # no more YouTube uploads in this run
                    s["quota_waits"] = s.get("quota_waits", 0) + 1   # not an attempt: retried after QUOTA_RETRY
                    s["last_error"] = str(e)[:500]
                    s["last_attempt"] = iso_utc(now)
                    print(f"  waiting: YouTube's daily upload limit is reached; tried again on a run after "
                          f"{QUOTA_RETRY} (wait {s['quota_waits']})")
                    save_state(state_file, state, slug, platform)
                    continue
                s["attempts"] = s.get("attempts", 0) + 1
                s["last_error"] = str(e)[:500]
                s["last_attempt"] = iso_utc(now)
                failures += 1
                print(f"  FAILED (attempt {s['attempts']} of {MAX_ATTEMPTS}): {e}")
                save_state(state_file, state, slug, platform)
                continue
            state[platform] = {"done": True, "at": iso_utc(now), **result}
            print(f"  done: {result}")
            save_state(state_file, state, slug, platform)
    failures += youtube_followups(http, now, clients)
    return failures


def youtube_followups(http, now, clients):
    """After upload: release early if publish_at was moved before the scheduled time, and try the
    custom thumbnail (videos/<slug>/thumbnail.png or .jpg) once if the upload run could not set it
    (YouTube was still processing after THUMB_WAIT, or the video was found already uploaded). YouTube may refuse custom
    thumbnails for Shorts or for unverified channels; that is recorded, not counted as a failure."""
    failures = 0
    for slug, post, state, state_file in load_posts():
        y = state.get("youtube") or {}
        if not (post.get("approved") and post.get("youtube") and y.get("done") and y.get("id")):
            continue
        thumb = thumbnail_file(post, state_file.parent)   # usually set already in the upload run (YouTube.post)
        sched = y.get("scheduled_for")
        early = bool(sched and sched != "now" and "release_error" not in y
                     and parse_when(post["publish_at"]) <= now < parse_when(sched))   # tried once; a refusal needs a person
        if not early and not (thumb and "thumbnail" not in y):
            continue
        try:
            if "youtube" not in clients:
                clients["youtube"] = YouTube(http)
            yt = clients["youtube"]
        except SetupMissing:
            continue
        if early:
            try:
                yt.go_public(y["id"], post["youtube"])
                y.update(scheduled_for="now", released_early=iso_utc(now))
                print(f"{slug}: YouTube released now (publish_at moved earlier)")
            except Exception as e:
                failures += 1
                y["release_error"] = str(e)[:500]
                print(f"{slug}: could not release on YouTube: {e}")
        if thumb and "thumbnail" not in y:
            try:
                if not yt.processed(y["id"]):
                    print(f"{slug}: YouTube is still processing; the thumbnail is set on the next run")
                    continue
                yt.set_thumbnail(y["id"], thumb)
                y["thumbnail"] = "set"
                print(f"{slug}: thumbnail set")
            except Exception as e:
                y["thumbnail"] = f"refused: {str(e)[:300]}"
                print(f"{slug}: thumbnail not set: {e}")
        save_state(state_file, state, slug, "youtube")
    return failures


UPLOAD_SCOPES = ("https://www.googleapis.com/auth/youtube.upload",
                 "https://www.googleapis.com/auth/youtube.readonly")


def youtube_dry_run(http, yt):
    """Read-only: the checks a real upload must pass, without posting anything."""
    me = yt.identity()
    want = CONFIG["youtube"].get("channel_id", "")
    if not want:
        print(f"  youtube lock: NOT SET (config.json channel_id is empty; set it to {me['id']} or uploads are refused)")
    elif want == me["id"]:
        print(f"  youtube lock: OK (config.json channel_id is {me['title']!r})")
    else:
        print(f"  youtube lock: MISMATCH (config.json expects {want}, but the key opens {me['id']} {me['title']!r})")
    token = yt.auth["Authorization"].split(" ", 1)[1]
    _, _, info = http.request("GET", "https://oauth2.googleapis.com/tokeninfo?access_token="
                              + urllib.parse.quote(token))
    have = set((info.get("scope") or "").split())
    missing = [s.rsplit("/", 1)[1] for s in UPLOAD_SCOPES if s not in have]
    print("  youtube permissions: " + ("OK (upload, readonly)" if not missing
                                       else "MISSING " + ", ".join(missing)))
    _, _, r = http.request("GET", "https://www.googleapis.com/youtube/v3/channels?part=status&mine=true",
                           headers=yt.auth)
    st = ((r.get("items") or [{}])[0]).get("status", {})
    print(f"  youtube channel status: madeForKids={st.get('madeForKids')} "
          f"longUploads={st.get('longUploadsStatus')} (allowed = phone-verified: custom thumbnails work)")


def verify(http=None):
    http = http or Http()
    print("Connected accounts (compare with publish/config.json):")
    for name, cls in CLIENTS.items():
        try:
            client = cls(http)
            print(f"  {name}: {client.identity()}")
            if name == "youtube":
                youtube_dry_run(http, client)
        except SetupMissing as e:
            print(f"  {name}: not set up ({e})")
        except Exception as e:
            print(f"  {name}: ERROR {e}")


def uploads(http=None):
    """Read-only: list every video on this channel's YouTube (to check what was really posted)."""
    http = http or Http()
    try:
        yt = YouTube(http)
    except SetupMissing as e:
        print(f"youtube: not set up ({e})")
        return
    me = yt.identity()
    print(f"YouTube uploads of {me['title']} ({me['id']}):")
    ids, page = [], ""
    while True:
        _, _, r = http.request("GET", "https://www.googleapis.com/youtube/v3/playlistItems?part=contentDetails"
                               f"&maxResults=50&playlistId={me['uploads']}" + (f"&pageToken={page}" if page else ""),
                               headers=yt.auth)
        ids += [i["contentDetails"]["videoId"] for i in r.get("items", [])]
        page = r.get("nextPageToken")
        if not page:
            break
    for k in range(0, len(ids), 50):
        _, _, r = http.request("GET", "https://www.googleapis.com/youtube/v3/videos?part=snippet,status,contentDetails,statistics"
                               f"&id={','.join(ids[k:k + 50])}", headers=yt.auth)
        for v in r.get("items", []):
            st = v["status"]
            when = st.get("publishAt") or v["snippet"]["publishedAt"]
            print(f"UPLOAD\t{v['id']}\t{when}\t{st['privacyStatus']}\t{v['contentDetails']['duration']}\t{v['snippet']['title']}")
            n = v.get("statistics", {})
            print(f"TEXT\t{v['id']}\t" + json.dumps({"title": v["snippet"]["title"], "description": v["snippet"].get("description", ""),
                                                      "tags": v["snippet"].get("tags", [])}, ensure_ascii=False))
            print(f"STATS\t{v['id']}\tviews={n.get('viewCount', '0')}\tlikes={n.get('likeCount', '0')}\tcomments={n.get('commentCount', '0')}")
    print(f"{len(ids)} videos")


def refresh(http=None):
    http = http or Http()
    try:
        Instagram(http).refresh_token()
    except SetupMissing as e:
        print(f"  instagram: not set up ({e})")
    try:
        TikTok(http)  # refreshing the TikTok token also saves a rotated refresh token
        print("  TikTok token refreshed")
    except SetupMissing as e:
        print(f"  tiktok: not set up ({e})")


def connect_tiktok(http=None):
    """One-time: print the TikTok sign-in link, or turn the code from it into a saved token."""
    http = http or Http()
    key, secret = env("TIKTOK_CLIENT_KEY", "TIKTOK_CLIENT_SECRET")
    redirect = os.environ.get("TIKTOK_REDIRECT_URI", "").strip()
    code = urllib.parse.unquote(os.environ.get("TIKTOK_AUTH_CODE", "").strip())
    if not redirect:
        raise SystemExit("Fill in the redirect URI (the one registered in your TikTok app).")
    if not code:
        print("Open this link while logged in to THIS channel's TikTok account, approve, then copy")
        print("the code=... value from the address bar and run this workflow again with it:\n")
        print("https://www.tiktok.com/v2/auth/authorize/?" + urllib.parse.urlencode({
            "client_key": key, "response_type": "code", "redirect_uri": redirect,
            "scope": "user.info.basic,video.upload", "state": "connect"}))
        return
    print(f"::add-mask::{code}")
    _, _, r = http.request("POST", "https://open.tiktokapis.com/v2/oauth/token/", form={
        "client_key": key, "client_secret": secret, "code": code,
        "grant_type": "authorization_code", "redirect_uri": redirect})
    if "refresh_token" not in r:
        raise SystemExit(f"TikTok did not accept the code (they expire after a few minutes): {r}")
    print(f"::add-mask::{r['refresh_token']}")
    print(f"Connected TikTok open_id: {r.get('open_id')}  <- put this in publish/config.json")
    if not set_github_secret("TIKTOK_REFRESH_TOKEN", r["refresh_token"]):
        raise SystemExit("Could not save the token: add the GH_SECRETS_TOKEN secret first.")


def check():
    bad = 0
    for slug, post, state, _ in load_posts():
        errs = validate(slug, post)
        when = post.get("publish_at")
        status = "approved" if post.get("approved") else "waiting for approval"
        done = [p for p in PLATFORMS if state.get(p, {}).get("done")]
        print(f"{slug}: {status}, publish_at {when}, done: {', '.join(done) or 'nothing yet'}")
        for e in errs:
            print(f"  ! {e}")
        bad += bool(errs)
    return bad


if __name__ == "__main__":
    cmd = sys.argv[1] if len(sys.argv) > 1 else "check"
    if cmd == "run":
        sys.exit(1 if run() else 0)
    elif cmd == "verify":
        verify()
    elif cmd == "uploads":
        uploads()
    elif cmd == "refresh":
        refresh()
    elif cmd == "connect-tiktok":
        connect_tiktok()
    elif cmd == "check":
        sys.exit(1 if check() else 0)
    else:
        sys.exit(__doc__)
