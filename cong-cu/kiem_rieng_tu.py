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


def co_du_lieu_rieng(dong):
    # Đường dẫn viết trong regex có thể dùng lớp ký tự thay dấu phân cách.
    gon = dong.replace(r"[/\\]", "/").replace(r"[\\/]", "/").replace(r"\.", ".")
    return MAU.search(dong) or MAU.search(gon)


def quet(goc):
    goc = Path(goc)
    tep = subprocess.run(["git", "-C", str(goc), "ls-files", "-z"], capture_output=True,
                         check=True).stdout.decode("utf-8", "surrogateescape").split("\0")[:-1]
    loi = [f"{t}: tệp dữ liệu" for t in tep if TEP_CAM.search(t)]
    for t in tep:
        if t.endswith(DUOI_CHU):
            for i, dong in enumerate((goc / t).read_text(encoding="utf-8", errors="replace").splitlines(), 1):
                if co_du_lieu_rieng(dong):
                    loi.append(f"{t}:{i}")
    return loi


def giai_ma(b):
    """Moi cach doc can quet. UTF-16/32 (co hay khong BOM) xen byte 0 giua chu ASCII, nen quet them ban bo byte 0."""
    ra = [b.decode("utf-8", "replace")]
    if b"\0" in b:
        ra.append(b.replace(b"\0", b"").decode("utf-8", "replace"))
    return ra


def git(*args):
    return subprocess.run(["git", *args], check=True, capture_output=True).stdout


def truoc_day(dong, remote):
    """Quét cây của từng commit sắp công bố, kể cả nội dung đã xóa ở đầu nhánh."""
    da_quet = set()
    loi = []
    for d in dong:
        if not d.strip():
            continue
        _, moi, _, cu = d.split()
        if not moi.strip("0"):
            continue
        try:
            # Thẻ chú thích có thể trỏ tới thẻ khác, kể cả trên commit đã công bố.
            dich = moi
            while (loai_doi := git("cat-file", "-t", dich).decode().strip()) == "tag":
                dau, _, tin = git("cat-file", "tag", dich).partition(b"\n\n")
                for i, cau in enumerate(tin.decode("utf-8", "replace").splitlines(), 1):
                    if co_du_lieu_rieng(cau):
                        loi.append(f"{dich[:10]} tag:{i}")
                dich = dau.splitlines()[0].split()[1].decode()
        except subprocess.CalledProcessError:
            loi.append(f"{moi[:10]}: không đọc được đối tượng git, hãy chạy 'git fetch {remote}' rồi thử lại")
            continue
        if loai_doi != "commit":
            loi.append(f"{moi[:10]}: chỉ cho phép đẩy commit hoặc tag trỏ tới commit (gặp {loai_doi})")
            continue
        try:
            if cu.strip("0"):
                tru = ["^" + cu]
            else:
                # URL hoặc remote mới chưa có nhánh theo dõi. Chỉ dùng mốc
                # công khai origin/main đã fetch, không bỏ qua nhánh cục bộ.
                moc = git("for-each-ref", "--format=%(objectname)", "refs/remotes/" + remote + "/")
                if not moc:
                    moc = git("for-each-ref", "--format=%(objectname)", "refs/remotes/origin/main")
                tru = ["^" + oid for oid in moc.decode().splitlines()]
            cac_ma = git("rev-list", moi, *tru).decode().splitlines()
        except subprocess.CalledProcessError:
            loi.append(f"{moi[:10]}: thiếu lịch sử remote trên máy, hãy chạy 'git fetch {remote}' rồi đẩy lại")
            continue
        for ma in cac_ma:
            # Chỉ đọc phần sau tiêu đề Git để không quét nhầm địa chỉ tác giả.
            tin = git("cat-file", "commit", ma).partition(b"\n\n")[2]
            for i, cau in enumerate(tin.decode("utf-8", "replace").splitlines(), 1):
                if co_du_lieu_rieng(cau):
                    loi.append(f"{ma[:10]} commit:{i}")
            for muc in git("ls-tree", "-rz", ma).split(b"\0")[:-1]:
                meta, ten = muc.split(b"\t", 1)
                t = ten.decode("utf-8", "replace")
                _, loai, oid = meta.decode().split()
                if (t, oid) in da_quet:
                    continue
                da_quet.add((t, oid))
                if TEP_CAM.search(t):
                    loi.append(f"{ma[:10]} {t}: tệp dữ liệu")
                elif loai == "blob":
                    for chu in giai_ma(git("cat-file", "blob", oid)):
                        for i, s in enumerate(chu.splitlines(), 1):
                            if co_du_lieu_rieng(s):
                                loi.append(f"{ma[:10]} {t}:{i}")
    return loi


def main(argv=None):
    argv = sys.argv[1:] if argv is None else argv
    if argv[:1] == ["--pre-push"]:
        loi = truoc_day(sys.stdin, argv[1])
    else:
        loi = quet(argv[0] if argv else Path(__file__).resolve().parents[1])
    print("\n".join(loi) or "sạch")
    return 1 if loi else 0


if __name__ == "__main__":
    sys.exit(main())
