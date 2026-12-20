"""Chặn dữ liệu riêng lọt vào repo công khai: tệp dữ liệu, email, đường dẫn nhà, mã phiên, token.

Dùng: python -X utf8 cong-cu/kiem_rieng_tu.py [thư mục repo]. Mã ra 1 và in tệp:dòng nếu thấy.
"""
import re
import subprocess
import sys
from pathlib import Path

TEP_CAM = re.compile(r"\.(db|jsonl|zst|tar|sqlite)$|(^|/)(lam|goi|chup|hoi-thoai|bo-nho-chi-muc)/")
# Ghép từ mảnh để chính tệp này không tự khớp.
MAU = re.compile("|".join([
    r"[\w.+-]+@(?:gmail|yahoo|outlook|hotmail|icloud)\.com",
    r"[A-Za-z]:[/\\]+Users[/\\]+(?!u[/\\]|x[/\\]|<)[^/\\\s\"'`]+[/\\]+(?:AppData|\.orca|\.claude|\.codex|Desktop|Documents)",
    "gh" + r"[pousr]_[A-Za-z0-9]{20,}",
    "sk" + r"-ant-[A-Za-z0-9_-]{10,}",
    "claude" + r"\.ai/code/session_",
    "AI" + r"za[0-9A-Za-z_-]{30,}",
    r"-----BEGIN [A-Z ]*PRIVATE" + " KEY",
]))
DUOI_CHU = (".py", ".md", ".yml", ".yaml", ".txt", ".json", ".toml", ".cfg", ".ini")


def quet(goc):
    goc = Path(goc)
    tep = subprocess.run(["git", "-C", str(goc), "ls-files"], capture_output=True, text=True,
                         encoding="utf-8", check=True).stdout.splitlines()
    loi = [f"{t}: tệp dữ liệu" for t in tep if TEP_CAM.search(t)]
    for t in tep:
        if t.endswith(DUOI_CHU):
            for i, dong in enumerate((goc / t).read_text(encoding="utf-8", errors="replace").splitlines(), 1):
                if MAU.search(dong):
                    loi.append(f"{t}:{i}")
    return loi


def main(argv=None):
    argv = sys.argv[1:] if argv is None else argv
    loi = quet(argv[0] if argv else Path(__file__).resolve().parents[1])
    print("\n".join(loi) or "sạch")
    return 1 if loi else 0


if __name__ == "__main__":
    sys.exit(main())
