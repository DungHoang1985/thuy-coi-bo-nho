"""Chặn dữ liệu riêng lọt vào repo công khai: tệp dữ liệu, email, đường dẫn nhà, mã phiên, token.

Dùng: python -X utf8 cong-cu/kiem_rieng_tu.py [thư mục repo]. Mã ra 1 và in tệp:dòng nếu thấy.
"""
import re
import subprocess
import sys
from pathlib import Path

TEP_CAM = re.compile(
    # Git liệt kê liên kết và gitlink bằng tên trần, không có dấu / ở cuối.
    r"(^|/)(khao-sat|memory|lam|goi|chup|hoi-thoai|bo-nho-chi-muc"
    # việc 2–5: tệp nhớ thật và dữ liệu làm việc của chúng (docs/THIET-KE-CHUNG-2-5.md «Riêng tư»)
    r"|ho-so|bai-hoc|goi-nho|hook-luot|hook-thong-ke|so-dong|sao-luu|khoa|lam-nho)(/|$)"
    r"|\.(db|jsonl|zst|tar|sqlite)$"
    r"|(^|/)(MEMORY[^/]*\.md|phan-xa\.json|nguon-da-xac-minh\.json|anh-xa(-kho)?\.json|ke-hoach\.json|chep-nho\.json)$",
    re.IGNORECASE)
# docs/mau-*.md|json (câu tự đặt) không khớp TEP_CAM nên không cần loại trừ riêng; nội dung vẫn quét MAU.
# Ghép từ mảnh để chính tệp này không tự khớp.
MAU = re.compile("|".join([
    r"[\w.+-]+@(?:gmail|yahoo|outlook|hotmail|icloud)\.com",
    r"[A-Za-z]:[/\\]+Users[/\\]+(?!u[/\\]|x[/\\]|<)[^/\\\s\"'`]+[/\\]+(?:AppData|\.orca|\.claude|\.codex|Desktop|Documents)",
    "gh" + r"[pousr]_[A-Za-z0-9]{20,}",
    "sk" + r"-ant-[A-Za-z0-9_-]{10,}",
    "claude" + r"\.ai/code/session_",
    "AI" + r"za[0-9A-Za-z_-]{30,}",
    r"-----BEGIN [A-Z ]*PRIVATE" + " KEY",
    # UUID (dạng mã phiên). UUID giả trong phép thử dùng tiền tố cố định 0000…-4000-8000- và được loại trừ.
    r"(?<![0-9A-Fa-f])(?!" + "0" * 8 + r"-0000-4000-8000-)[0-9A-Fa-f]{8}-[0-9A-Fa-f]{4}-[0-9A-Fa-f]{4}"
    r"-[0-9A-Fa-f]{4}-[0-9A-Fa-f]{12}(?![0-9A-Fa-f])",
]))
DUOI_CHU = (".py", ".md", ".yml", ".yaml", ".txt", ".json", ".toml", ".cfg", ".ini")


def quet(goc):
    goc = Path(goc)
    tep = subprocess.run(["git", "-C", str(goc), "ls-files", "-z"], capture_output=True,
                         check=True).stdout.decode("utf-8", "surrogateescape").split("\0")[:-1]
    loi = [f"{t}: tệp dữ liệu" for t in tep if TEP_CAM.search(t)]
    for t in tep:
        if t.endswith(DUOI_CHU):
            for i, dong in enumerate((goc / t).read_text(encoding="utf-8", errors="replace").splitlines(), 1):
                # Đường dẫn viết trong regex có thể dùng lớp ký tự thay dấu phân cách.
                gon = dong.replace(r"[/\\]", "/").replace(r"[\\/]", "/").replace(r"\.", ".")
                if MAU.search(dong) or MAU.search(gon):
                    loi.append(f"{t}:{i}")
    return loi


def main(argv=None):
    argv = sys.argv[1:] if argv is None else argv
    loi = quet(argv[0] if argv else Path(__file__).resolve().parents[1])
    print("\n".join(loi) or "sạch")
    return 1 if loi else 0


if __name__ == "__main__":
    sys.exit(main())
