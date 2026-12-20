"""Chặn dữ liệu riêng lọt vào repo công khai: tệp dữ liệu, email, đường dẫn nhà, mã phiên, token.

Dùng: python -X utf8 cong-cu/kiem_rieng_tu.py [thư mục repo]. Mã ra 1 và in tệp:dòng nếu thấy.
"""
import re
import subprocess
import sys
from pathlib import Path

TEP_CAM = re.compile(
    r"\.(db|jsonl|zst|tar|sqlite)$|(^|/)(lam|goi|chup|hoi-thoai|bo-nho-chi-muc)/"
    # việc 2–5: tệp nhớ thật và dữ liệu làm việc của chúng (docs/THIET-KE-CHUNG-2-5.md «Riêng tư»)
    r"|(^|/)(ho-so|bai-hoc|goi-nho|hook-luot|hook-thong-ke|so-dong|sao-luu|khoa|lam-nho)/"
    r"|(^|/)(MEMORY[^/]*\.md|phan-xa\.json|nguon-da-xac-minh\.json|anh-xa-kho\.json|chep-nho\.json)$")
# Mẫu tự đặt được phép (chỉ chứa câu tự đặt), loại trừ tường minh khỏi TEP_CAM; vẫn quét MAU.
MAU_TU_DAT = re.compile(r"docs/mau-[a-z0-9-]+\.(md|json)")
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
    r"(?<![0-9A-Fa-f-])(?!" + "0" * 8 + r"-0000-4000-8000-)[0-9A-Fa-f]{8}-[0-9A-Fa-f]{4}-[0-9A-Fa-f]{4}"
    r"-[0-9A-Fa-f]{4}-[0-9A-Fa-f]{12}(?![0-9A-Fa-f])",
]))
DUOI_CHU = (".py", ".md", ".yml", ".yaml", ".txt", ".json", ".toml", ".cfg", ".ini")


def quet(goc):
    goc = Path(goc)
    tep = subprocess.run(["git", "-C", str(goc), "ls-files"], capture_output=True, text=True,
                         encoding="utf-8", check=True).stdout.splitlines()
    loi = [f"{t}: tệp dữ liệu" for t in tep if TEP_CAM.search(t) and not MAU_TU_DAT.fullmatch(t)]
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
