#!/usr/bin/env python3
"""Fills the folder "feed" with the newest Exostra posts and reels, ready for the projector in Exostra Ate My Babies.

It asks Facebook's official Graph API, with the page's own key in the environment variable FB_PAGE_TOKEN.
Never write the key in a file here: anyone can read this folder."""
import datetime, hashlib, io, json, os, re, sys, urllib.error, urllib.parse, urllib.request
from pathlib import Path
from PIL import Image, ImageDraw, ImageEnhance, ImageFilter, ImageFont

API = os.environ.get("FB_API", "https://graph.facebook.com/v26.0/")
OUT = Path(__file__).resolve().parent / "feed"
MOST = 16                      # screens on the projector
HOME = "https://www.facebook.com/"
W, H = 960, 574
FONT = "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"
PINK, INK = (255, 70, 200), (16, 8, 24)
COLOURS = {"REEL": PINK, "EVENT": (255, 205, 70), "POST": (120, 230, 255)}


def ask(path, **q):
    r = urllib.request.Request(API + path + "?" + urllib.parse.urlencode(q), headers={"Authorization": "Bearer " + os.environ["FB_PAGE_TOKEN"].strip()})
    try:
        with urllib.request.urlopen(r, timeout=30) as a:
            return json.load(a)
    except urllib.error.HTTPError as e:
        try:
            m = json.load(e)["error"]["message"]
        except Exception:
            m = "error %d" % e.code
        raise RuntimeError(m) from None


def link(u):
    u = u or ""
    if u.startswith("/"):
        u = HOME + u[1:]
    return u.replace("|", "") if u.startswith(HOME) else ""


def words(t, most=60):
    """the first line of a post, in letters the font has"""
    t = re.sub(r"https?://\S+", "", t or "")
    t = "".join(c for c in t if 32 <= ord(c) < 0x250 or c in "\n\u2018\u2019\u201c\u201d\u2013\u2014\u2026")
    t = next((" ".join(l.split()) for l in t.replace("|", "/").split("\n") if l.strip(" .!-")), "").upper()
    if len(t) > most:
        t = t[:most].rsplit(" ", 1)[0].rstrip(" ,.;:-") + "..."
    return t


def from_post(p):
    att = ((p.get("attachments") or {}).get("data") or [{}])[0]
    kind = "REEL" if "video" in (att.get("media_type") or "") or "/reel/" in (p.get("permalink_url") or "") or "/videos/" in (p.get("permalink_url") or "") else "EVENT" if "event" in (att.get("media_type") or att.get("type") or "") else "POST"
    title = words(att.get("title")) if kind == "EVENT" else ""
    return dict(kind=kind, title=title or words(p.get("message")) or words(att.get("title")) or words(p.get("story")) or "NEW FROM EXOSTRA",
                when=p.get("created_time", ""), link=link(p.get("permalink_url")), pic=p.get("full_picture"), id=str(p["id"]))


def from_reel(p):
    return dict(kind="REEL", title=words(p.get("description")) or words(p.get("title")) or "NEW REEL", when=p.get("created_time", ""),
                link=link(p.get("permalink_url")), pic=p.get("picture"), id=str(p["id"]))


def newest():
    items = [from_post(p) for p in ask("me/posts", fields="id,message,story,created_time,permalink_url,full_picture,attachments{media_type,type,title}", limit=25).get("data", [])]
    try:                       # reels have a list of their own; the ones that also show among the posts are taken once
        items += [from_reel(p) for p in ask("me/video_reels", fields="id,description,title,created_time,permalink_url,picture", limit=15).get("data", [])]
    except RuntimeError as e:
        print("No separate list of reels:", e)
    items.sort(key=lambda i: i["when"], reverse=True)
    seen, out = set(), []
    for i in items:
        m = re.search(r"/(?:reel|videos)/(?:[^/]+/)?(\d+)", i["link"])
        key = m.group(1) if m else i["link"]
        if i["link"] and i["pic"] and key not in seen:
            seen.add(key)
            out.append(i)
    return out[:MOST]


def wrap(d, t, f, w):
    lines, c = [], ""
    for a in t.split():
        if d.textlength((c + " " + a).strip(), font=f) <= w:
            c = (c + " " + a).strip()
        else:
            lines.append(c)
            c = a
    return [q for q in lines + [c] if q]


def cover(im, w, h):
    k = max(w / im.width, h / im.height)
    im = im.resize((round(im.width * k), round(im.height * k)), Image.LANCZOS)
    x, y = (im.width - w) // 2, (im.height - h) // 2
    return im.crop((x, y, x + w, y + h))


def screen(i, im):
    col, F = COLOURS[i["kind"]], lambda s: ImageFont.truetype(FONT, s)
    bg = ImageEnhance.Brightness(cover(im, W, H).filter(ImageFilter.GaussianBlur(26))).enhance(0.38)
    s = min(560 / im.width, (H - 24) / im.height)
    q = cover(im, 560, 460) if im.width / im.height > 1.25 else im.resize((round(im.width * s), round(im.height * s)), Image.LANCZOS)
    x, y = 12 + (560 - q.width) // 2, (H - q.height) // 2
    d = ImageDraw.Draw(bg)
    d.rectangle((x - 4, y - 4, x + q.width + 3, y + q.height + 3), fill=(240, 240, 245))
    bg.paste(q, (x, y))
    if i["kind"] == "REEL":
        cx, cy, o = x + q.width // 2, y + q.height // 2, Image.new("L", (W, H), 0)
        ImageDraw.Draw(o).ellipse((cx - 56, cy - 56, cx + 56, cy + 56), fill=165)
        bg.paste((10, 6, 16), (0, 0), o)
        d.polygon([(cx - 20, cy - 32), (cx - 20, cy + 32), (cx + 36, cy)], fill="white")
    f = F(38)
    d.rounded_rectangle((600, 34, 624 + d.textlength(i["kind"], font=f), 88), 8, fill=col)
    d.text((612, 38), i["kind"], font=f, fill=INK)
    z = 50
    while z > 18:
        f, z = F(z), z
        lines = wrap(d, i["title"], f, 340)
        if all(d.textlength(l, font=f) <= 340 for l in lines) and len(lines) * z * 1.18 < 300:
            break
        z -= 2
    y = 116
    for l in lines:
        d.text((600, y), l, font=f, fill="white", stroke_width=2, stroke_fill=INK)
        y += z * 1.18
    if i["date"]:
        d.text((600, y + 14), i["date"], font=F(32), fill=col)
    d.text((600, 498), "EXOSTRA", font=F(40), fill=PINK, stroke_width=2, stroke_fill=INK)
    b = io.BytesIO()
    bg.save(b, "JPEG", quality=88)
    return b.getvalue()


def main():
    if not os.environ.get("FB_PAGE_TOKEN", "").strip():
        print("FB_PAGE_TOKEN is not set yet, so there is nothing to do.")
        return
    try:
        items = newest()
    except RuntimeError as e:
        sys.exit("Facebook said: %s" % e)
    OUT.mkdir(exist_ok=True)
    rows, keep = [], {"feed.txt"}
    for i in items:
        try:
            t = datetime.datetime.strptime(i["when"][:10], "%Y-%m-%d")
            i["date"] = "%s %d, %d" % (t.strftime("%b").upper(), t.day, t.year)
        except ValueError:
            i["date"] = ""
        # the name changes when the post does, so a game never gets an old picture with a new line
        name = "s" + hashlib.sha256("|".join((i["id"], i["kind"], i["title"], i["date"])).encode()).hexdigest()[:16] + ".jpg"
        if not (OUT / name).exists():
            try:
                with urllib.request.urlopen(i["pic"], timeout=30) as a:
                    im = Image.open(io.BytesIO(a.read(20_000_000))).convert("RGB")
                (OUT / name).write_bytes(screen(i, im))
            except Exception as e:
                print("Left out:", i["title"], "-", type(e).__name__)
                continue
        keep.add(name)
        rows.append("|".join((i["kind"], i["title"], i["date"], i["link"], name)))
    if not rows:
        sys.exit("Nothing came back, so the old screens stay.")
    (OUT / "feed.txt").write_text("\n".join(rows) + "\n", encoding="utf-8")
    old = OUT / "old.json"     # pictures no longer used stay for a day, for games that are just loading them
    gone, now = json.loads(old.read_text()) if old.exists() else {}, datetime.datetime.now(datetime.timezone.utc).timestamp()
    for p in OUT.glob("s*.jpg"):
        if p.name in keep:
            gone.pop(p.name, None)
        elif now - gone.setdefault(p.name, now) > 86400:
            p.unlink()
            gone.pop(p.name)
    old.write_text(json.dumps(gone, sort_keys=True))
    (OUT / "month.txt").write_text(datetime.date.today().strftime("%Y-%m\n"))   # a small change every month keeps GitHub from switching the timer off
    print(len(rows), "screens ready")


if __name__ == "__main__":
    main()
