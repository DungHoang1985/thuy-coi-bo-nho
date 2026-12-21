"""SessionStart cho đúng một bot. Không lấy đường dẫn đọc từ payload."""
import sys


def gon(nhan, chu):
    if not chu.strip():
        raise ValueError("Thiếu nội dung")
    du = (nhan + "\n" + chu.strip()).encode()
    cat = "\n[… đã cắt]".encode()
    if len(du) > 2999:
        du = du[:2999 - len(cat)].decode("utf-8", "ignore").encode() + cat
    return du.decode()


def doc(p):
    with p.open("rb") as f:
        raw = f.read(2**20 + 1)
    if len(raw) > 2**20:
        raise ValueError("Nguồn quá lớn")
    return raw.decode("utf-8-sig")


def doc_truoc(chu):
    import re
    import unicodedata
    dau = cuoi = None
    khoi = None
    for m in re.finditer(r"^ {0,3}(#{1,6}[ \t]+|~~~+|\x60{3,})(.*)$", chu, re.M):
        token = m[1].strip()
        if khoi:
            if token.startswith(khoi) and not m[2].strip():
                khoi = None
        elif not token.startswith("#"):
            khoi = token
        elif "đọc trước tiên" in unicodedata.normalize("NFC", m[2]).casefold():
            if dau is not None:
                raise ValueError("Mục không duy nhất")
            dau, cap = m.end(), len(token)
        elif dau is not None and cuoi is None and len(token) <= cap:
            cuoi = m.start()
    if dau is None:
        raise ValueError("Thiếu mục")
    return chu[dau:cuoi]


def noi_dung(o, bot):
    from pathlib import Path
    if o["hook_event_name"] != "SessionStart" or Path(o["cwd"]) != bot:
        return
    if not isinstance(o["session_id"], str) or not o["session_id"].strip():
        return
    thu = bot / "memory"
    p = max(thu.glob("ban-giao-*.md"), key=lambda f: f.name)
    return gon("Việc đang dở", doc(thu / "viec-dang-do.md")) + "\n" + gon(
        "Đọc trước tiên", doc_truoc(doc(p)))


def main():
    import json
    from pathlib import Path
    sys.path[:0] = [str(Path(__file__).resolve().parent), str(Path(__file__).resolve().parent.parent)]
    from nhac import doc_json
    raw = sys.stdin.buffer.read(65537)
    if len(raw) <= 65536:
        chu = noi_dung(doc_json(raw), Path.home() / ".orca" / "bots" / "thuy-coi-2")
        if chu:
            print(json.dumps({"hookSpecificOutput": {"hookEventName": "SessionStart", "additionalContext": chu}}),
                  flush=True)


if __name__ == "__main__":
    try:
        main()
    except Exception:
        sys.stdout = None
