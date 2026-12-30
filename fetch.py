"""Download and verify FW6598 R01 using Python 3.10+; resume at a checked boundary."""
from __future__ import annotations
import argparse
from collections import deque
from concurrent.futures import ThreadPoolExecutor
import hashlib
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import time
import urllib.error
import urllib.request

sys.dont_write_bytecode = True
from restore import NAME, LENGTH, FULL, PART, pieces

PROJECT = "webxiaoqi/bb1489-fw6598-r01"
TAG = "r01.1"
BLOCK = 1024 * 1024
VOLUMES = list(pieces())


def checked_file(path):
    if path.is_symlink() or not path.is_file() or path.stat().st_size != LENGTH:
        raise ValueError("Wrong file type or size: " + str(path))
    h = hashlib.sha256()
    with path.open("rb") as src:
        for b in iter(lambda: src.read(BLOCK), b""):
            h.update(b)
    if h.hexdigest() != FULL:
        raise ValueError("SHA-256 mismatch. Original file left untouched.")
    return h.hexdigest()


def github_list():
    """Authenticated read using the active GitHub CLI account. No credentials in this file."""
    if not shutil.which("gh"):
        raise RuntimeError("The --gh option requires GitHub CLI on PATH.")
    def get(endpoint):
        p = subprocess.run(["gh", "api", "--hostname", "github.com", "repos/" + PROJECT + endpoint],
                           stdout=subprocess.PIPE, stderr=subprocess.PIPE, timeout=90)
        if p.returncode:
            raise RuntimeError("Cannot read this release. Check the GitHub CLI login and repository access.")
        return json.loads(p.stdout)
    releases = [r for r in get("/releases?per_page=100") if r["tag_name"] == TAG]
    if len(releases) != 1:
        raise RuntimeError("Release not available to this GitHub account.")
    assets = get("/releases/%d/assets?per_page=100" % int(releases[0]["id"]))
    byname = {x["name"]: x for x in assets}
    ids = {}
    for name, n, digest in VOLUMES:
        x = byname.get(name)
        if not (x and x.get("state") == "uploaded" and x["size"] == n and
                x.get("digest") == "sha256:" + digest):
            raise RuntimeError("Release missing the expected file: " + name)
        ids[name] = int(x["id"])
    return ids


def get_checked(item, folder, gh_ids):
    name, n, digest = item
    for attempt in range(1, 5):
        fd, tmpname = tempfile.mkstemp(dir=folder, prefix="volume_", suffix=".tmp")
        tmp = Path(tmpname)
        try:
            with os.fdopen(fd, "wb") as out:
                if gh_ids is not None:
                    endpoint = "repos/%s/releases/assets/%d" % (PROJECT, gh_ids[name])
                    r = subprocess.run(["gh", "api", "--hostname", "github.com", endpoint,
                                        "-H", "Accept: application/octet-stream"],
                                       stdin=subprocess.DEVNULL, stdout=out, stderr=subprocess.PIPE,
                                       timeout=7200)
                    if r.returncode:
                        raise OSError("Download failed")
                else:
                    url = "https://github.com/%s/releases/download/%s/%s" % (PROJECT, TAG, name)
                    req = urllib.request.Request(url, headers={"User-Agent": "FW6598-R01"})
                    with urllib.request.urlopen(req, timeout=120) as src:
                        if not src.geturl().startswith("https://"):
                            raise OSError("HTTPS required")
                        remaining = n
                        while remaining:
                            b = src.read(min(remaining, BLOCK))
                            if not b:
                                raise OSError("Short volume")
                            out.write(b)
                            remaining -= len(b)
                        if src.read(1):
                            raise OSError("Long volume")
            h = hashlib.sha256()
            with tmp.open("rb") as check:
                for data in iter(lambda: check.read(BLOCK), b""):
                    h.update(data)
            if tmp.stat().st_size != n or h.hexdigest() != digest:
                raise OSError("Volume integrity check failed")
            return tmp
        except (OSError, subprocess.TimeoutExpired) as e:
            tmp.unlink(missing_ok=True)
            if isinstance(e, urllib.error.HTTPError) and e.code in (401, 403, 404):
                raise RuntimeError("Asset unavailable. For authorized non-public access try --gh.") from None
            if attempt == 4:
                raise RuntimeError("Unable to verify " + name + ". Rerun this command to resume.") from None
            time.sleep(2 * attempt)


def verified_prefix(work):
    if work.is_symlink():
        raise ValueError("Refusing a symbolic link as partial output.")
    if not work.exists():
        return 0, 0
    if not work.is_file() or work.stat().st_size > LENGTH:
        raise ValueError("Unexpected partial output. Select another --dest.")
    done = total = 0
    with work.open("rb") as stream:
        for name, n, digest in VOLUMES:
            if work.stat().st_size - total < n:
                break
            h = hashlib.sha256()
            remaining = n
            while remaining:
                b = stream.read(min(BLOCK, remaining))
                if not b:
                    raise OSError("Unexpected EOF")
                h.update(b)
                remaining -= len(b)
            if h.hexdigest() != digest:
                raise ValueError("Existing partial output differs at " + name + ". Use a new --dest.")
            done += 1
            total += n
    if total != work.stat().st_size:
        raise ValueError("Interrupted disk write. Keep this file and use another --dest.")
    return done, total


def download(dest, use_gh=False, jobs=2):
    dest.mkdir(parents=True, exist_ok=True)
    final = dest / NAME
    work = dest / (NAME + ".downloading")
    if final.is_symlink():
        raise ValueError("Refusing a symlink as output.")
    if final.exists():
        print("Existing ZIP verified:", checked_file(final))
        return final
    done, used = verified_prefix(work)
    if shutil.disk_usage(dest).free < LENGTH - used + jobs * PART + 64 * BLOCK:
        raise OSError("Not enough free space. Allow roughly 7 GiB for a new download.")
    gh_ids = github_list() if use_gh and done < len(VOLUMES) else None
    print("Verified existing volumes:", done, "/", len(VOLUMES), flush=True)
    with tempfile.TemporaryDirectory(prefix=".fw6598-", dir=dest) as scratch, \
         ThreadPoolExecutor(max_workers=jobs) as pool, work.open("ab") as out:
        remaining = iter(VOLUMES[done:])
        q = deque()
        def queue_next():
            it = next(remaining, None)
            if it:
                q.append((it, pool.submit(get_checked, it, scratch, gh_ids)))
        for _ in range(jobs):
            queue_next()
        while q:
            (name, size, _), future = q.popleft()
            part = future.result()
            old = out.tell()
            try:
                with part.open("rb") as f:
                    shutil.copyfileobj(f, out, length=BLOCK)
                out.flush()
                os.fsync(out.fileno())
                if out.tell() != old + size:
                    raise OSError("Short local copy.")
            except BaseException:
                out.truncate(old)
                raise
            part.unlink()
            done += 1
            print(f"{done}/{len(VOLUMES)}  {name}", flush=True)
            queue_next()
    checked_file(work)
    if os.name == "nt":
        work.rename(final)
    else:
        os.link(work, final)
        work.unlink()
    print("ZIP verified:", final, FULL, sep="\n")
    return final


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--dest", type=Path, default=Path("restore"))
    parser.add_argument("--gh", action="store_true", help="read through the authorized GitHub CLI account")
    parser.add_argument("--jobs", type=int, choices=(1, 2, 3, 4), default=2)
    opts = parser.parse_args()
    try:
        download(opts.dest, opts.gh, opts.jobs)
    except (ValueError, RuntimeError, OSError, subprocess.SubprocessError) as err:
        sys.exit(f"Stopped: {err}")
