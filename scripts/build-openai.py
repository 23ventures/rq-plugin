#!/usr/bin/env python3
"""Build and check the ChatGPT (OpenAI) plugin ZIP for Runqueue.

Usage:
  python3 scripts/build-openai.py                       # check and build dist/runqueue-openai.zip
  DEMO_RECORDING_URL=https://... python3 scripts/build-openai.py

The ZIP has plugin.json and mcp.json at its root, plus assets/, skills/, README.md and LICENSE.
Sources: openai/plugin.json, openai/mcp.json, openai/assets/, openai/README.md, skills/, LICENSE.
The Claude plugin files (.claude-plugin/, .mcp.json) are left out so the portal reads only the OpenAI manifest.

The checks follow https://developers.openai.com/plugins/deploy/submission and
https://developers.openai.com/plugins/build/plugins. Reviewer credentials never go in the ZIP:
the portal rejects test_credentials and reviewer_instructions in metadata.
"""
import json
import os
import re
import sys
import zipfile
import zlib
from pathlib import Path
from urllib.parse import urlsplit

ROOT = Path(__file__).resolve().parent.parent
SRC = ROOT / "openai"
OUT = ROOT / "dist" / "runqueue-openai.zip"
PLUGIN_SCHEMA = "https://agent-plugins.org/schemas/1.0.0/plugin.schema.json"
MCP_SCHEMA = "https://agent-plugins.org/schemas/1.0.0/mcp.schema.json"
TOP_LEVEL = {"$schema", "name", "version", "description", "author", "homepage", "repository", "license", "keywords", "extensions"}
# Tool names the test cases may mention: the Runqueue MCP server's tools (see README.md "Tools").
README_TOOLS = set(re.findall(r"`([a-z_]+)`", (ROOT / "README.md").read_text()))

errors: list[str] = []
warnings: list[str] = []


def err(msg: str) -> None:
    errors.append(msg)


def https(url: object, field: str) -> None:
    ok = False
    if isinstance(url, str):
        try:
            u = urlsplit(url)
            ok = (u.scheme == "https" and bool(u.hostname) and "." in u.hostname
                  and u.username is None and u.password is None and u.port in (None, 443))
        except ValueError:
            ok = False
    if not ok:
        err(f"{field} must be an https URL with a host and no credentials (got {url!r})")


def luminance(hex_color: str) -> float:
    def ch(v: int) -> float:
        c = v / 255
        return c / 12.92 if c <= 0.03928 else ((c + 0.055) / 1.055) ** 2.4
    r, g, b = (int(hex_color[i:i + 2], 16) for i in (1, 3, 5))
    return 0.2126 * ch(r) + 0.7152 * ch(g) + 0.0722 * ch(b)


def contrast(a: str, b: str) -> float:
    la, lb = sorted((luminance(a), luminance(b)), reverse=True)
    return (la + 0.05) / (lb + 0.05)


def png_size(data: bytes) -> tuple[int, int] | None:
    """Width and height of a well-formed PNG, or None. Walks every chunk and checks its CRC,
    needs IHDR first, at least one IDAT, IEND last, and an IDAT stream that decompresses."""
    if not data.startswith(b"\x89PNG\r\n\x1a\n"):
        return None
    pos, size, idat, seen_end = 8, None, b"", False
    while pos + 12 <= len(data):
        length = int.from_bytes(data[pos:pos + 4], "big")
        kind = data[pos + 4:pos + 8]
        body = data[pos + 8:pos + 8 + length]
        crc = data[pos + 8 + length:pos + 12 + length]
        if len(body) != length or len(crc) != 4 or zlib.crc32(kind + body) != int.from_bytes(crc, "big"):
            return None
        if pos == 8:
            if kind != b"IHDR" or length != 13:
                return None
            size = (int.from_bytes(body[0:4], "big"), int.from_bytes(body[4:8], "big"))
        if kind == b"IDAT":
            idat += body
        pos += 12 + length
        if kind == b"IEND":
            seen_end = True
            break
    if not size or not idat or not seen_end or pos != len(data):
        return None
    w, h = size
    ihdr = data[16:29]
    depth, color, compression, filtering, interlace = ihdr[8], ihdr[9], ihdr[10], ihdr[11], ihdr[12]
    channels = {0: 1, 2: 3, 3: 1, 4: 2, 6: 4}.get(color)
    allowed = {0: {1, 2, 4, 8, 16}, 2: {8, 16}, 3: {1, 2, 4, 8}, 4: {8, 16}, 6: {8, 16}}.get(color, set())
    if not w or not h or channels is None or depth not in allowed or compression or filtering or interlace not in (0, 1):
        return None
    if w > 4096 or h > 4096:  # icons; keeps the expected pixel data small
        return None
    # The decompressed stream must hold exactly one filter byte (0-4) plus the declared pixels
    # for every scanline, of the whole image or of each Adam7 pass when interlaced.
    bpp = channels * depth
    passes = [(0, 0, 1, 1)] if interlace == 0 else [(0, 0, 8, 8), (4, 0, 8, 8), (0, 4, 4, 8), (2, 0, 4, 4), (0, 2, 2, 4), (1, 0, 2, 2), (0, 1, 1, 2)]
    expected = 0
    for x0, y0, dx, dy in passes:
        pw, ph = (w - x0 + dx - 1) // dx if w > x0 else 0, (h - y0 + dy - 1) // dy if h > y0 else 0
        if pw and ph:
            expected += ph * (1 + (pw * bpp + 7) // 8)
    # Decompress at most one byte more than the image can hold, so a crafted stream can't blow up memory.
    try:
        d = zlib.decompressobj()
        raw = d.decompress(idat, expected + 1)
    except zlib.error:
        return None
    if len(raw) != expected or not d.eof:
        return None
    off = 0
    for x0, y0, dx, dy in passes:
        pw, ph = (w - x0 + dx - 1) // dx if w > x0 else 0, (h - y0 + dy - 1) // dy if h > y0 else 0
        if not pw or not ph:
            continue
        row = (pw * bpp + 7) // 8
        for _ in range(ph):
            if off >= len(raw) or raw[off] > 4:
                return None
            off += 1 + row
    if off != len(raw):
        return None
    return size


def check_image(rel: str, field: str) -> None:
    if not rel.startswith("./"):
        err(f"{field} must start with ./ (got {rel!r})")
    p = SRC / rel[2:]
    if not p.is_file():
        err(f"{field} file missing: {p}")
        return
    if p.stat().st_size > 5 * 1024 * 1024:
        err(f"{field} is over 5 MiB")
        return
    if p.suffix.lower() not in {".png", ".jpg", ".jpeg", ".webp", ".svg"}:
        err(f"{field} must be PNG, JPEG, WebP or SVG")
    if p.suffix.lower() == ".png":
        size = png_size(p.read_bytes())
        if size is None:
            err(f"{field} isn't a valid PNG (bad signature, chunk or CRC, or missing IHDR/IDAT/IEND, or pixel data that does not match its size)")
        elif size[0] != size[1] or size[0] < 48:
            err(f"{field} must be square and at least 48x48 (is {size[0]}x{size[1]})")
    elif p.suffix.lower() != ".svg":
        err(f"{field}: use a PNG or SVG so its size can be checked")


plugin = json.loads((SRC / "plugin.json").read_text())
mcp = json.loads((SRC / "mcp.json").read_text())

# ---- plugin.json, portable manifest
if plugin.get("$schema") != PLUGIN_SCHEMA:
    err("plugin.json $schema must be the Agent Plugins 1.0.0 URL")
extra = set(plugin) - TOP_LEVEL
if extra:
    err(f"plugin.json has keys the schema doesn't allow: {sorted(extra)}")
name = plugin.get("name", "")
if not re.fullmatch(r"[a-z0-9](?:[a-z0-9.-]{0,62}[a-z0-9])?", name) or "--" in name or ".." in name:
    err(f"plugin.json name {name!r} isn't a valid plugin name")

oa = plugin.get("extensions", {}).get("com.openai", {})
ui = oa.get("interface", {})
limits = {"displayName": 30, "shortDescription": 30, "longDescription": 4000, "developerName": 80}
for k, n in limits.items():
    v = ui.get(k)
    if not isinstance(v, str) or not v.strip():
        err(f"interface.{k} is required")
    elif len(v) > n:
        err(f"interface.{k} is {len(v)} characters; the limit is {n}")
prompts = ui.get("defaultPrompt", [])
prompts = [prompts] if isinstance(prompts, str) else prompts
if not 1 <= len(prompts) <= 3 or len(set(prompts)) != len(prompts):
    err("interface.defaultPrompt needs 1 to 3 unique prompts")
for p in prompts:
    if len(p) > 128:
        err(f"defaultPrompt over 128 characters: {p!r}")
    if "@" in p:
        err(f"defaultPrompt must not @mention an app: {p!r}")
caps = ui.get("capabilities", [])
if len(caps) > 20 or any(len(c) > 120 for c in caps):
    err("interface.capabilities: at most 20 items of 120 characters")
for k in ("websiteURL", "privacyPolicyURL", "termsOfServiceURL", "supportURL"):  # all four are required for MCP review
    https(ui.get(k), f"interface.{k}")
    if isinstance(ui.get(k), str) and len(ui[k]) > 1024:
        err(f"interface.{k} is over 1024 characters")
if not re.fullmatch(r"#[0-9A-Fa-f]{6}", ui.get("brandColor", "")) or contrast(ui["brandColor"], "#FFFFFF") < 2:
    err("interface.brandColor must be #RRGGBB with at least 2:1 contrast against white")
if "brandColorDark" in ui and (not re.fullmatch(r"#[0-9A-Fa-f]{6}", ui["brandColorDark"]) or contrast(ui["brandColorDark"], "#212121") < 2):
    err("interface.brandColorDark must be #RRGGBB with at least 2:1 contrast against #212121")
for k in ("logo", "composerIcon"):
    if k not in ui:
        err(f"interface.{k} is required for distribution packages")
    else:
        check_image(ui[k], f"interface.{k}")
skill = oa.get("onboardingSkill")
if skill and not (ROOT / skill[2:]).is_file():
    err(f"onboardingSkill {skill} doesn't exist")

# ---- review and publication
review = oa.get("review", {})
for bad in ("test_credentials", "reviewer_instructions"):
    if bad in review or bad in oa:
        err(f"{bad} must not be in the ZIP; enter it in the portal's Review details")
tc = review.get("test_cases", {})
pos, neg = tc.get("positive", []), tc.get("negative", [])
if len(pos) < 5:
    err(f"review needs 5 positive test cases (has {len(pos)})")
if len(neg) < 3:
    err(f"review needs 3 negative test cases (has {len(neg)})")
for i, c in enumerate(pos, 1):
    for k in ("description", "prompt", "tools_triggered", "expected_behavior"):
        if not c.get(k):
            err(f"positive case {i} is missing {k}")
    for t in (s.strip() for s in c.get("tools_triggered", "").split(",")):
        if t and t not in README_TOOLS:
            err(f"positive case {i} names tool {t!r}, which isn't in README.md's tool list")
for i, c in enumerate(neg, 1):
    for k in ("description", "prompt"):
        if not c.get(k):
            err(f"negative case {i} is missing {k}")
demo = os.environ.get("DEMO_RECORDING_URL") or review.get("demo_recording_url")
if demo:
    https(demo, "review.demo_recording_url")
    review["demo_recording_url"] = demo
else:
    warnings.append("review.demo_recording_url is not set: MCP review requires it. "
                    "Rebuild with DEMO_RECORDING_URL=https://... or enter it in the portal.")
pub = oa.get("publication", {})
if any(not re.fullmatch(r"[A-Z]{2}", c) for c in pub.get("countries", [])):
    err("publication.countries must be uppercase two-letter codes ([] means everywhere)")
if not pub.get("release_notes"):
    err("publication.release_notes is required")

# ---- mcp.json
if mcp.get("$schema") != MCP_SCHEMA:
    err("mcp.json $schema must be the Agent Plugins 1.0.0 MCP URL")
servers = mcp.get("mcpServers", {})
if len(servers) != 1:
    err("exactly one MCP server is allowed per plugin")
for sname, s in servers.items():
    https(s.get("url"), f"mcpServers.{sname}.url")
    if s.get("headers"):
        err("public remote MCP servers can't send headers")
    auth = s.get("extensions", {}).get("com.openai", {}).get("auth", {})
    if auth.get("type") not in {"none", "oauth", "mixed"}:
        err("auth.type must be none, oauth or mixed")
    if auth.get("type") in {"oauth", "mixed"}:
        for k in ("authorizationUrl", "tokenUrl"):
            https(auth.get(k), f"auth.{k}")
        mode = auth.get("client", {}).get("mode")
        if mode not in {"provided", "dcr", "cimd"}:
            err("auth.client.mode must be provided, dcr or cimd")
        if mode == "dcr":
            https(auth.get("registrationUrl"), "auth.registrationUrl")
        if "clientSecret" in json.dumps(auth) or "secret" in auth.get("client", {}):
            err("never put a client secret in mcp.json; enter it in the portal")

# ---- secrets in every text file that goes into the ZIP
SECRET = re.compile(
    r"(pr0|rq)_(cs|pat|tok|live|test)_[A-Za-z0-9]{8,}"      # Runqueue client secrets and tokens
    r"|sk-[A-Za-z0-9_-]{16,}"                                 # OpenAI-style keys
    r"|gh[pousr]_[A-Za-z0-9]{20,}|github_pat_[A-Za-z0-9_]{20,}"  # GitHub tokens
    r"|AKIA[0-9A-Z]{16}"                                      # AWS access key ids
    r"|-----BEGIN [A-Z ]*PRIVATE KEY-----"
    r"|xox[abposr]-[A-Za-z0-9-]{10,}"                         # Slack tokens
    r"|hdb_live_[A-Za-z0-9]{8,}",                             # HeapDB keys
)
IMAGE_SUFFIXES = {".png", ".jpg", ".jpeg", ".webp"}  # binary images: checked by type, not scanned


def packaged_files() -> list[tuple[Path, str]]:
    """Every file that goes into the ZIP besides plugin.json, with its path inside the ZIP."""
    out = [(SRC / "mcp.json", "mcp.json"), (SRC / "README.md", "README.md"), (ROOT / "LICENSE", "LICENSE")]
    out += [(p, f"assets/{p.name}") for p in sorted((SRC / "assets").iterdir()) if p.is_file() and p.name != ".DS_Store"]
    out += [(p, str(p.relative_to(ROOT))) for p in sorted((ROOT / "skills").rglob("*")) if p.is_file() and p.name != ".DS_Store"]
    return out


FILES = packaged_files()
for src, arc in FILES:
    if arc.startswith("assets/") and src.suffix.lower() not in IMAGE_SUFFIXES | {".svg"}:
        err(f"{arc}: only PNG, JPEG, WebP and SVG images belong in assets/")
# Scan plugin.json and every packaged file that isn't a binary image, whatever its suffix.
for src, arc in [(SRC / "plugin.json", "plugin.json"), *FILES]:
    if src.suffix.lower() in IMAGE_SUFFIXES:
        continue
    try:
        text = src.read_text(encoding="utf-8")
    except UnicodeDecodeError:
        err(f"{arc} isn't a text file or a PNG/JPEG/WebP image; leave it out of the package")
        continue
    if SECRET.search(text):
        err(f"{arc} looks like it contains a secret")
if demo and SECRET.search(demo):
    err("DEMO_RECORDING_URL looks like it contains a secret")

for w in warnings:
    print(f"warning: {w}")
if errors:
    for e in errors:
        print(f"error: {e}")
    sys.exit(1)

# ---- build
OUT.parent.mkdir(exist_ok=True)
files = FILES
with zipfile.ZipFile(OUT, "w", zipfile.ZIP_DEFLATED) as z:
    z.writestr("plugin.json", json.dumps(plugin, indent=2, ensure_ascii=False) + "\n")
    for src, arc in files:
        z.write(src, arc)
print(f"built {OUT.relative_to(ROOT)} ({OUT.stat().st_size} bytes)")
with zipfile.ZipFile(OUT) as z:
    for n in z.namelist():
        print(f"  {n}")
