"""Sổ bài học riêng, có đếm lặp (việc 5, `docs/THIET-KE-VIEC-5.md`). Ghi CHỈ qua công cụ này.

Sổ ở `<bot>/memory/bai-hoc/`: lõi `loi.md` và các tệp mảng `<mang>.md`. Mỗi bài:

    ## BH-<số> [an-toan|thuong] <nguyên tắc một câu>
    - dau-hieu: <dấu hiệu sắp mắc>
    - ap-cho: <loại việc>
    - trang-thai: theo-doi | da-chan | tat | da-gop-vao BH-<y>
    - chan: may phep-thu: <owner/repo>:<tệp>::<tên> | may ci: <owner/repo>:<workflow>:<bước> | may hook: <mã cụm>
            | may script: <đường dẫn> | mem luat-nap: <tệp>:<mục> | chua <lý do> (hạn xét: YYYY-MM-DD)
    - ngay-chan: YYYY-MM-DD
    - ngoai-le-den: YYYY-MM-DD
    - gap BH-<số> YYYY-MM-DD «trích» — <nguồn>[ — câu «…»]
    - bat BH-<số> YYYY-MM-DD «trích» — <nguồn>[ — câu «…»]

Bản kê dòng (toàn sổ) chỉ băm dòng `## BH-…` (mã, nhóm, nguyên tắc) và các dòng `gap`/`bat`; các dòng
vòng đời (trạng thái, chan, …) không băm nên `chan`, `tat`, `gop`, `chuyen` không bị báo sửa tại chỗ. Số lần lặp
ĐẾM từ dòng `gap` (cộng cả bài đã gộp vào), không có ô số gõ tay.

    python -I -X utf8 cong-cu/bai_hoc.py tao --bot <thư mục bot> --nguyen-tac "…" --nhom thuong --dau-hieu "…"
        --ap-cho "…" [--mang <tên>]
    … gap|bat BH-1 --bot … --trich "…" --ngay YYYY-MM-DD --nguon <nguồn> [--cau "…"]
    … chan BH-1 --bot … --gia-tri "may phep-thu: o/r:test_x.py::test_y" [--da-chan]
    … chuyen BH-1 --bot … --sang <loi|mang>     … gop BH-1 --vao BH-2 --bot … [--mang <tên>]
    … tat BH-1 --bot … [--mang <tên>]           … ngoai-le BH-1 --den YYYY-MM-DD --bot …
    … xem [BH-1] --bot …                        … kiem --bot … [--kiem-mang]

Mã thoát: 0 đạt (kể cả có đề xuất tắt), 1 vi phạm hay lỗi đọc, 2 sai đối số.
"""
import argparse
import ast
import base64
import collections
import json
import re
import sys
from datetime import date, timedelta
from pathlib import Path

GOC = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(GOC))
sys.path.insert(0, str(Path(__file__).resolve().parent))
import nho_chung as nc  # noqa: E402
from ho_so import Chung, _ban_ke_trong_goi, kiem_nguon_chot, kiem_nguon_khong_trich  # noqa: E402

LOI = "loi"
TOI_DA_BAI_LOI, TOI_DA_BYTE_LOI = 15, 4000
NGAY_IM = 30  # luật 30 ngày (chỉ cho chan mem, hook)
NGAY_NHIP_TIM = 7
HAN_XET_TOI_DA = 60  # chan chua: hạn xét không quá 60 ngày kể từ lần đặt đầu
HAN_NGOAI_LE_TOI_DA = 90
TEP_NAP = ("MEMORY.md",)  # tệp được nạp mọi phiên (luat-nap chỉ trỏ vào đây)
DUOI_SCRIPT = (".py", ".ps1", ".sh", ".cmd", ".bat")
CHO_PHEP_CHUYEN = {"bai": "*", "gap": "*", "bat": "*"}  # bài và bản ghi được chuyển giữa các tệp của sổ
TRANG_THAI = re.compile(r"theo-doi|da-chan|tat|da-gop-vao BH-(?P<vao>\d+)")
_NGAY = r"(?P<ngay>\d{4}-\d{2}-\d{2})"
_TU_DO = r"[^—«»\[\]\n]+?"
MAU_TIEU_DE = re.compile(r"# Sổ bài học · (?P<tep>[a-z0-9]+(?:-[a-z0-9]+)*)")
MAU_BAI = re.compile(rf"## BH-(?P<so>[1-9]\d*) \[(?P<nhom>an-toan|thuong)\] (?P<nt>{_TU_DO})")
MAU_META = re.compile(r"- (?P<khoa>dau-hieu|ap-cho|trang-thai|chan|ngay-chan|ngay-chua-dau|ngoai-le-den|duyet-ngoai-le|ngay-tat|duyet-tat): (?P<gt>\S.*)")
MAU_GHI = re.compile(rf"- (?P<loai>gap|bat) BH-(?P<so>[1-9]\d*) {_NGAY} «(?P<trich>[^«»\n]+)» — (?P<nguon>\S+)"
                     r"(?: — câu «(?P<cau>[^«»\n]+)»)?")
THU_TU_META = ["dau-hieu", "ap-cho", "trang-thai", "chan", "ngay-chan", "ngay-chua-dau", "ngoai-le-den", "duyet-ngoai-le", "ngay-tat",
               "duyet-tat"]
# dòng vòng đời không băm (đổi bằng lệnh không bị báo «sửa tại chỗ») nhưng giá trị ghi trong bản kê: sửa tay bị bắt
VONG_DOI = ("trang-thai", "chan", "ngay-chan", "ngay-chua-dau", "ngoai-le-den", "duyet-ngoai-le", "ngay-tat", "duyet-tat")
MAU_CHAN = [
    ("may", "phep-thu", re.compile(r"may phep-thu: (?P<kho>[\w.-]+/[\w.-]+):(?P<tep>[^:\s]+)::(?P<ten>[\w.\[\]-]+)")),
    ("may", "ci", re.compile(r"may ci: (?P<kho>[\w.-]+/[\w.-]+):(?P<wf>[^:\s]+):(?P<buoc>\S.*)")),
    ("may", "hook", re.compile(r"may hook: (?P<cum>[a-z0-9]+(?:-[a-z0-9]+)*)")),
    ("may", "script", re.compile(r"may script: (?P<duong>\S.*)")),
    ("mem", "luat-nap", re.compile(r"mem luat-nap: (?P<tep>[^:\s]+):(?P<muc>\S.*)")),
    ("chua", "chua", re.compile(rf"chua (?P<ly_do>\S.*?) \(hạn xét: {_NGAY}\)")),
]


class Bai:
    def __init__(self, so, nhom, nt, tep, dong):
        self.so, self.nhom, self.nt, self.tep, self.dong = int(so), nhom, nt, tep, dong
        self.chan_da_kiem = False
        self.meta, self.ghi = {}, []  # ghi: [(match, dòng)]

    @property
    def ma(self):
        return f"BH-{self.so}"

    @property
    def trang_thai(self):
        return self.meta.get("trang-thai", "theo-doi")

    def hieu_luc(self):
        return not (self.trang_thai == "tat" or self.trang_thai.startswith("da-gop-vao"))


def _dich_gop_cuoi(bai, b):
    """Bài đích cuối của chuỗi da-gop-vao (None nếu không phải da-gop-vao, vòng gộp, hay đích không có)."""
    k = TRANG_THAI.fullmatch(b.trang_thai)
    if not (k and k["vao"]):
        return None
    dich, chuoi, cuoi = f"BH-{k['vao']}", {b.ma}, None
    while dich in bai and dich not in chuoi:
        chuoi.add(dich)
        cuoi = bai[dich]
        kk = TRANG_THAI.fullmatch(cuoi.trang_thai)
        dich = f"BH-{kk['vao']}" if kk and kk["vao"] else None
    return cuoi if dich is None else None


def phan_tich_chan(s):
    """(loại, kiểu, match) hoặc None."""
    for loai, kieu, m in MAU_CHAN:
        k = m.fullmatch(s or "")
        if k:
            return loai, kieu, k
    return None


# ---------------------------------------------------------------- đọc sổ
class So:
    """Toàn sổ của một bot: các tệp `bai-hoc/*.md`, bản kê `bai-hoc--<bot>`."""

    def __init__(self, bot, lam_viec):
        self.bot, self.lam_viec = Path(bot), Path(lam_viec)
        nc.kiem_ten(self.bot.name)
        self.thu_muc = self.bot / "memory" / "bai-hoc"
        self.ten_so = f"bai-hoc--{self.bot.name}"

    def duong(self, tep):
        return self.thu_muc / f"{nc.kiem_ten(tep)}.md"

    def doc(self):
        self.du, self.bam = {}, {}
        if self.thu_muc.is_dir():
            for p in sorted(self.thu_muc.glob("*.md")):
                self.du[p.stem], self.bam[p.stem] = nc.doc_tep(p)
        self.so, self.bam_so = nc.doc_so(self.lam_viec, self.ten_so, bool(self.du))
        if self.so is not None and self.so.get("goc") != str(self.thu_muc.resolve()):
            raise nc.LoiNho(f"bản kê {self.ten_so} thuộc thư mục khác: {self.so.get('goc')}")
        return self

    def phan_tich(self):
        """({mã: Bai}, {tệp: [Bai theo thứ tự]}, [lỗi định dạng])."""
        bai, theo_tep, loi = {}, {}, []
        for tep, du in self.du.items():
            try:
                nc.kiem_ten(tep)
            except nc.LoiDoiSo:
                loi.append(f"tên tệp sổ không hợp lệ: {tep}.md")
                continue
            ds = nc.cac_dong(du)
            theo_tep[tep] = []
            k = MAU_TIEU_DE.fullmatch(ds[0]) if ds else None
            if not k or k["tep"] != tep:
                loi.append(f"{tep}.md: thiếu tiêu đề «# Sổ bài học · {tep}»")
            hien = None
            for d in ds[1:]:
                m = MAU_BAI.fullmatch(d)
                if m:
                    hien = Bai(m["so"], m["nhom"], m["nt"], tep, d)
                    if hien.ma in bai:
                        loi.append(f"mã bài lặp: {hien.ma} ({bai[hien.ma].tep}.md và {tep}.md)")
                    bai[hien.ma] = hien
                    theo_tep[tep].append(hien)
                    continue
                if hien is None:
                    loi.append(f"{tep}.md: dòng nằm ngoài bài: {d[:80]}")
                    continue
                m = MAU_META.fullmatch(d)
                if m:
                    if m["khoa"] in hien.meta:
                        loi.append(f"{hien.ma}: trường {m['khoa']} lặp")
                    hien.meta[m["khoa"]] = m["gt"]
                    continue
                m = MAU_GHI.fullmatch(d)
                if m:
                    if int(m["so"]) != hien.so:
                        loi.append(f"{hien.ma}: bản ghi mang mã khác bài chứa nó: {d[:80]}")
                    hien.ghi.append((m, d))
                    continue
                loi.append(f"{tep}.md: dòng sai dạng: {d[:100]}")
        return bai, theo_tep, loi

    def dong_bam(self):
        """{tệp: [dòng được băm]}: dòng bài và dòng gap/bat. Tiêu đề tệp không băm (phép kiểm định dạng buộc nó
        đúng tên tệp), nên chuyển tay bài sang tệp mảng mới vẫn hợp lệ."""
        return {tep: [d for d in nc.cac_dong(du) if d.startswith("## ") or MAU_GHI.fullmatch(d)]
                for tep, du in self.du.items()}


def nguon_chuan(nguon):
    """Nguồn chuẩn hóa cho khóa chống trùng: owner/repo chữ thường, commit lấy 7 ký tự đầu."""
    m = re.fullmatch(r"(?P<kho>[^#@\s]+/[^#@\s]+)(?P<dau>[#@])(?P<id>\S+)", nguon)
    if m and not nguon.startswith(("phien:", "hoi:")):
        return f"{m['kho'].lower()}{m['dau']}{m['id'][:7].lower() if m['dau'] == '@' else m['id']}"
    return nguon


def dem_gap(bai, ma):
    """Số lần lặp: số NGUỒN (chuẩn hóa) khác nhau của các `gap` trên bài và mọi bài đã gộp vào nó (bắc cầu, chặn
    vòng). Cùng một sự cố lỡ ghi ở hai bài rồi gộp vẫn đếm một."""
    return len(_nguon_gap(bai, ma, set()))


def _nguon_gap(bai, ma, da_xet):
    if ma in da_xet or ma not in bai:
        return set()
    da_xet.add(ma)
    ra = {nguon_chuan(m["nguon"]) for m, _ in bai[ma].ghi if m["loai"] == "gap"}
    for b in bai.values():
        k = TRANG_THAI.fullmatch(b.trang_thai)
        if k and k["vao"] and f"BH-{k['vao']}" == ma:
            ra |= _nguon_gap(bai, b.ma, da_xet)
    return ra


def ngay_cuoi(b):
    """Mốc cuối cho luật 30 ngày: max(ngày gap/bat cuối, ngày gán chan) (Neon NHẸ a, lượt xác nhận 7d67c9d)."""
    ds = []
    for x in [m["ngay"] for m, _ in b.ghi] + [b.meta.get("ngay-chan", "")]:
        try:
            ds.append(date.fromisoformat(x))
        except ValueError:  # ngày hỏng: phép kiểm định dạng đã báo, ở đây bỏ qua
            pass
    return max(ds, default=None)


def _ngay_tep(p):
    """Ngày ghi ở đầu tệp thống kê hook (YYYY-MM-DD). Không có tệp, rỗng, sai dạng hay lỗi đọc: None (coi như mất
    nhịp tim, báo cơ chế có thể hỏng), không đoán theo ngày sửa tệp."""
    try:
        s = Path(p).read_text("utf-8").split()
        return date.fromisoformat(s[0]) if s and re.fullmatch(r"\d{4}-\d{2}-\d{2}", s[0]) else None
    except (OSError, ValueError, UnicodeDecodeError):
        return None


def _doc_anh_xa(lam_viec):
    p = Path(lam_viec) / "anh-xa-kho.json"
    du, _ = nc.doc_tep(p)
    if du is None:
        return {}
    try:
        o = json.loads(du.decode("utf-8"))
        if not isinstance(o, dict) or not all(isinstance(k, str) and isinstance(v, str) for k, v in o.items()):
            raise ValueError("cần {\"owner/repo\": \"thư mục\"}")
        return o
    except (ValueError, UnicodeDecodeError) as e:
        raise nc.LoiNho(f"anh-xa-kho.json hỏng: {e}") from e


def _noi_dung_kho(kho, duong, ch, anh_xa):
    """Nội dung tệp `duong` trong kho `kho`: qua ánh xạ cục bộ, hay qua `gh` khi có --kiem-mang. Trả (chữ | None,
    đã kiểm được hay chưa)."""
    if ".." in Path(duong).parts or Path(duong).is_absolute() or ":" in duong or "\\" in duong:
        return None, True  # đường trong kho phải là tương đối, không ra ngoài kho
    if kho in anh_xa:
        p = Path(anh_xa[kho]) / duong
        return (p.read_text("utf-8", errors="replace") if p.is_file() else None), True
    if ch.kiem_mang:
        try:
            o = nc._gh_json(f"repos/{kho}/contents/{duong}", ch.chay_gh)
            if not isinstance(o, dict) or o.get("encoding") != "base64" or not o.get("content"):
                return None, True  # tệp lớn (API không trả nội dung) hay không phải tệp: không kiểm được
            return base64.b64decode(o["content"]).decode("utf-8", errors="replace"), True
        except (nc.LoiNho, ValueError):
            return None, True
    return None, False


def _phep_thu_chay(chu, ten):
    """Đọc cú pháp, không nhập hay chạy mã kho. Chỉ xét hàm cấp mô-đun và phương thức."""
    try:
        cay = ast.parse(chu.lstrip("\ufeff"))
    except (SyntaxError, ValueError, RecursionError):
        return False

    def bo_qua(nut, *, than=False):
        for x in ast.walk(nut):
            if than:  # biến cục bộ tên skip không phải lệnh bỏ qua
                if not isinstance(x, ast.Call):
                    continue
                x = x.func
            if isinstance(x, (ast.Attribute, ast.Name)):
                ten_dau = x.attr if isinstance(x, ast.Attribute) else x.id
                if ten_dau in {"skip", "skipif", "skipIf", "skipUnless", "xfail", "expectedFailure", "SkipTest"}:
                    return True
        return False

    def kiem(khoi):
        for x in khoi.body:
            if isinstance(x, ast.Assign) and any(isinstance(t, ast.Name) and t.id == "pytestmark" for t in x.targets):
                if bo_qua(x.value):
                    return False
        for x in reversed(khoi.body):  # định nghĩa sau che định nghĩa trước
            if isinstance(x, ast.ClassDef) and not any(map(bo_qua, x.decorator_list)) and kiem(x):
                return True
            if isinstance(x, (ast.FunctionDef, ast.AsyncFunctionDef)) and x.name == ten:
                if any(map(bo_qua, x.decorator_list)) or any(bo_qua(d, than=True) for d in x.body):
                    return False
                return any(not (isinstance(d, ast.Pass) or isinstance(d, ast.Expr)
                                and isinstance(d.value, ast.Constant)) for d in x.body)
        return False

    return kiem(cay)


def _moc_chua(b, hom_nay):
    # Sổ cũ chỉ lưu ngay-chan. Giữ mốc ấy cả khi chuyển sang may/mem rồi quay lại chua.
    moc = b.meta.get("ngay-chua-dau")
    if not moc and b.meta.get("chan", "").startswith("chua "):
        moc = b.meta.get("ngay-chan")
    return nc.doc_ngay(moc, hom_nay) if moc else hom_nay


def kiem_chan(b, ch, hom_nay, anh_xa):
    """Kiểm trường chan theo cấu trúc và trỏ cơ chế có thật. Trả ([lỗi], [cảnh báo])."""
    loi, canh = [], []
    gt = b.meta.get("chan")
    if gt is None:
        return loi, canh
    p = phan_tich_chan(gt)
    if p is None:
        return [f"{b.ma}: chan sai cấu trúc: {gt[:80]}"], canh
    loai, kieu, k = p
    if b.trang_thai == "da-chan" and loai != "may":
        loi.append(f"{b.ma}: da-chan chỉ hợp lệ với chan là may")
    if loai == "chua":
        if b.trang_thai != "theo-doi":
            loi.append(f"{b.ma}: chan chua thì trạng thái phải là theo-doi")
        try:
            if (date.fromisoformat(k["ngay"]) - _moc_chua(b, hom_nay)).days > HAN_XET_TOI_DA:
                loi.append(f"{b.ma}: hạn xét vượt {HAN_XET_TOI_DA} ngày từ lần đặt chua đầu tiên")
            if date.fromisoformat(k["ngay"]) < hom_nay:
                loi.append(f"{b.ma}: chan chua đã quá hạn xét {k['ngay']}")
        except (ValueError, nc.LoiDoiSo):
            loi.append(f"{b.ma}: hạn xét không hợp lệ")
        return loi, canh
    if kieu in ("phep-thu", "ci"):
        duong = k["tep"] if kieu == "phep-thu" else f".github/workflows/{k['wf']}"
        chu, da_kiem = _noi_dung_kho(k["kho"], duong, ch, anh_xa)
        if not da_kiem:
            canh.append(f"{b.ma}: kho {k['kho']} chưa có ánh xạ, chưa kiểm {kieu} (chạy với --kiem-mang)")
        elif chu is None:
            loi.append(f"{b.ma}: chan trỏ tệp không có: {k['kho']}:{duong}")
        elif kieu == "phep-thu":
            if not _phep_thu_chay(chu, k["ten"]):
                loi.append(f"{b.ma}: phép thử {k['ten']} thiếu, rỗng hoặc bị bỏ qua/xfail trong {duong}")
        elif not re.search(rf"(?m)^\s*-?\s*name:\s*['\"]?{re.escape(k['buoc'].strip())}['\"]?\s*$", chu):
            loi.append(f"{b.ma}: chan trỏ ci không có trong {duong}: {k['buoc']}")
    elif kieu == "hook":
        bang, _ = nc.doc_tep(Path(ch.lam_viec) / "phan-xa.json")
        if bang is None:  # chưa có hook thật thì chan hook chưa trỏ cơ chế nào: dùng chua tới khi có (việc 4)
            loi.append(f"{b.ma}: chưa có bảng phản xạ (phan-xa.json): chan hook chưa trỏ cơ chế có thật")
        else:
            try:
                o = json.loads(bang.decode("utf-8"))
            except (ValueError, UnicodeDecodeError):
                o = None
            cum = o.get("cum", o) if isinstance(o, dict) else None
            if not isinstance(cum, (dict, list)) or k["cum"] not in cum:
                loi.append(f"{b.ma}: chan trỏ cụm hook không có: {k['cum']}")
    elif kieu == "script":
        p = Path(k["duong"])
        if not p.is_absolute() or p.suffix.lower() not in DUOI_SCRIPT:
            loi.append(f"{b.ma}: chan script phải là đường dẫn tuyệt đối tới tệp {'/'.join(DUOI_SCRIPT)}")
        elif not p.is_file():
            loi.append(f"{b.ma}: chan trỏ script không có: {k['duong']}")
    elif kieu == "luat-nap":
        p = Path(ch.bot) / k["tep"]
        muc = k["muc"].strip()
        chu = p.read_text("utf-8", errors="replace") if k["tep"] in TEP_NAP and p.is_file() else None
        if k["tep"] not in TEP_NAP:
            loi.append(f"{b.ma}: luat-nap chỉ trỏ tệp nạp mọi phiên ({', '.join(TEP_NAP)}): {k['tep']}")
        elif chu is None:
            loi.append(f"{b.ma}: chan trỏ tệp nạp không có: {k['tep']}")
        elif len(muc) < 8 or muc not in [x.strip() for x in chu.splitlines()]:
            loi.append(f"{b.ma}: chan trỏ mục không có trong {k['tep']} (phải trùng trọn một dòng, ít nhất 8 ký tự): "
                       f"{muc[:60]}")
    return loi, canh


def de_xuat_30_ngay(b, ch, hom_nay):
    """Luật 30 ngày (chỉ chan mem, hook). Trả [cảnh báo]; không bao giờ tự tắt."""
    p = phan_tich_chan(b.meta.get("chan"))
    if not p or not b.hieu_luc() or p[0] not in ("may", "mem") or p[1] not in ("hook", "luat-nap"):
        return []
    cuoi = ngay_cuoi(b)
    im = cuoi is None or (hom_nay - cuoi).days > NGAY_IM
    if not im:
        return []
    if p[1] == "hook":
        loi, _ = kiem_chan(b, ch, hom_nay, {})
        if loi:
            return [f"{b.ma}: cụm hook đã lệch, không đề xuất: {loi[0]}"]
        thu_muc = Path(ch.lam_viec) / "hook-thong-ke"
        nhip = _ngay_tep(thu_muc / "_chay.txt")
        if nhip is None or (hom_nay - nhip).days > NGAY_NHIP_TIM:
            return [f"{b.ma}: nhịp tim hook cũ hơn {NGAY_NHIP_TIM} ngày hay chưa có: cơ chế có thể hỏng, không đề xuất"]
        khop = _ngay_tep(thu_muc / f"{p[2]['cum']}.txt")
        if khop is not None and (hom_nay - khop).days <= NGAY_IM:
            return []
        return [f"{b.ma}: ĐỀ XUẤT TẮT (người duyệt quyết): {NGAY_IM} ngày không gap/bat, cụm không khớp"]
    loi, _ = kiem_chan(b, ch, hom_nay, {})
    if loi:
        return [f"{b.ma}: mục nạp đã lệch, không đề xuất: {loi[0]}"]
    return [f"{b.ma}: ĐỀ XUẤT TẮT (người duyệt quyết): {NGAY_IM} ngày không gap/bat, mục nạp còn"]


def _kiem_duyet_tat(bai, b, ch, hom_nay):
    """Xác minh trước khi tắt, khi đạt gap thứ hai sau tắt và khi kiểm cấu trúc."""
    if b.nhom != "an-toan" and dem_gap(bai, b.ma) < 2:
        return None
    if b.meta.get("chan") and not b.chan_da_kiem:
        loi, canh = kiem_chan(b, ch, hom_nay, _doc_anh_xa(ch.lam_viec))
        b.chan_da_kiem = not loi and not canh
    if b.chan_da_kiem:
        return None
    # Không có trích đoạn, không ân hạn phiên chưa thấy. PR/commit dùng bộ đệm khi kiểm ngoại tuyến.
    loi, _ = kiem_nguon_khong_trich(b.meta.get("duyet-tat"), None, ch, hom_nay)
    if loi:
        return f"{b.ma}: chưa có chan hợp lệ, duyet-tat phải trỏ tới nguồn kiểm được: {loi}"


def _nap_chan_da_kiem(bai, ban_ke):
    # Sau khi tắt có thể gỡ hook/luật nạp. Chỉ tin lần kiểm đã lưu cho đúng vòng đời ấy.
    for e in ban_ke.get("dong", []):
        if e.get("chan_da_kiem") and e.get("ma") in bai and e["muc"] == "bai":
            b = bai[e["ma"]]
            if b.trang_thai == "tat" and b.meta.get("chan") and e.get("vong_doi") == _vong_doi(b):
                b.chan_da_kiem = True


def kiem_day_du(so, ch, hom_nay, nguon=True, luat=True):
    """Toàn bộ phép kiểm sổ. Trả ([lỗi], [cảnh báo]).

    Hai nhóm lỗi. CẤU TRÚC (bản kê, định dạng, vòng đời sửa tay, vòng gộp, an-toan rời lõi): chỉ sửa tay mới gây ra,
    luôn kiểm và chặn mọi lệnh ghi. LUẬT SỐNG (chan trỏ cơ chế có thật, từ gap 2 phải có chan, hạn xét, ngoại lệ, hạn
    mức lõi): chỉ kiểm khi `luat=True` (lệnh kiem), không bao giờ chặn lệnh ghi, vì chính `chan`, `chuyen`, `gop`,
    `tat`, `ngoai-le` là cách sửa (lỗi lặp: kiểm mù 15dc51d khóa chết, phản biện 7afeb56 lõi đầy). Luật sống chỉ áp
    cho bài đang hiệu lực; bài tat vẫn phải qua kiểm duyệt tắt, kể cả khi dựng lại bản kê."""
    if so.so is None:
        return ([] if not so.du else ["thiếu bản kê"]), []
    loi, canh = [], []
    try:
        ban_ke, do = nc.ban_ke_hieu_luc(so.so)
    except nc.LoiNho as e:
        return [str(e)], []
    if do:
        canh.append("lượt ghi trước bị ngắt (tệp ở trạng thái do công cụ tạo): lệnh ghi kế tiếp sẽ hoàn tất")
    for k in so.so.get("khoi_tao_lai", []):
        canh.append(f"bản kê dựng lại lúc {k.get('luc')} từ {k.get('goi')}: {k.get('dong_moi')} dòng mới, "
                    f"{k.get('vong_doi_doi')} bài đổi vòng đời so với bản sao (tin theo nội dung)")
    loi += nc.kiem_so(ban_ke, so.dong_bam(), CHO_PHEP_CHUYEN)
    bai, theo_tep, l2 = so.phan_tich()
    loi += l2
    _nap_chan_da_kiem(bai, ban_ke)
    for e in ban_ke["dong"]:
        b = bai.get(e.get("ma")) if e["muc"] == "bai" else None
        if b is None:
            continue
        vd = e.get("vong_doi")
        if isinstance(vd, dict) and any(b.meta.get(k) != vd.get(k) for k in VONG_DOI):
            loi.append(f"{b.ma}: dòng vòng đời (trạng thái, chan…) khác bản kê: sửa tay ngoài công cụ")
        if e["tep"] == LOI and b.tep != LOI and b.nhom == "an-toan" and b.hieu_luc():
            loi.append(f"{b.ma}: bài an-toan đang hiệu lực bị đưa khỏi lõi")
    anh_xa = _doc_anh_xa(ch.lam_viec)
    da_thay = set()
    for b in bai.values():
        if not TRANG_THAI.fullmatch(b.trang_thai):
            loi.append(f"{b.ma}: trạng thái không hợp lệ: {b.trang_thai}")
        if b.trang_thai == "tat" and not b.meta.get("duyet-tat"):
            loi.append(f"{b.ma}: bài tat thiếu duyet-tat")
        if b.trang_thai == "tat":
            if loi_tat := _kiem_duyet_tat(bai, b, ch, hom_nay):
                loi.append(loi_tat)
            try:
                nc.doc_ngay(b.meta.get("ngay-tat"), hom_nay)
            except nc.LoiDoiSo:
                loi.append(f"{b.ma}: bài tat thiếu hay sai ngay-tat")
        if "ngoai-le-den" in b.meta and not b.meta.get("duyet-ngoai-le"):
            loi.append(f"{b.ma}: ngoại lệ lõi thiếu duyet-ngoai-le")
        for k in ("ngay-chan", "ngay-chua-dau", "ngoai-le-den"):
            if k in b.meta:
                try:
                    nc.doc_ngay(b.meta[k], date.max)
                except nc.LoiDoiSo:
                    loi.append(f"{b.ma}: {k} không hợp lệ")
        k = TRANG_THAI.fullmatch(b.trang_thai)
        if k and k["vao"]:
            ma_dich = f"BH-{k['vao']}"
            dich, chuoi = ma_dich, {b.ma}
            while dich in bai and dich not in chuoi:
                chuoi.add(dich)
                kk = TRANG_THAI.fullmatch(bai[dich].trang_thai)
                dich = f"BH-{kk['vao']}" if kk and kk["vao"] else None
            if dich in chuoi:
                loi.append(f"{b.ma}: vòng gộp")
            elif ma_dich not in bai:
                loi.append(f"{b.ma}: gộp vào bài không có {ma_dich}")
            else:
                if b.nhom != bai[ma_dich].nhom:
                    loi.append(f"{b.ma}: gộp khác nhóm vào {ma_dich} ({b.nhom} -> {bai[ma_dich].nhom})")
                bd = _dich_gop_cuoi(bai, b)
                if b.nhom == "an-toan" and b.tep == LOI and bd is not None and bd.hieu_luc() and bd.tep != LOI:
                    loi.append(f"{b.ma}: bài an-toan ở lõi không được gộp ra ngoài lõi {bd.ma}")
        for m, d in b.ghi:
            try:
                nc.doc_ngay(m["ngay"], hom_nay)
            except nc.LoiDoiSo as e:
                loi.append(f"{b.ma}: {e}")
            khoa_trung = (b.ma, m["loai"], nguon_chuan(m["nguon"]))
            if khoa_trung in da_thay:
                loi.append(f"{b.ma}: bản ghi {m['loai']} trùng nguồn {m['nguon']}")
            da_thay.add(khoa_trung)
            if nguon:
                e, c = kiem_nguon_chot({"nguon": m["nguon"], "ngay": m["ngay"], "trich": m["trich"],
                                        "cau": m["cau"]}, ch, hom_nay)
                loi += [f"{b.ma} {m['loai']}: {e}"] if e else []
                canh += [f"{b.ma} {m['loai']}: {c}"] if c else []
        if b.meta.get("chan") is not None and phan_tich_chan(b.meta["chan"]) is None and luat:
            loi.append(f"{b.ma}: chan sai cấu trúc: {b.meta['chan'][:80]}")
        if not (luat and b.hieu_luc()):
            pass  # luật sống chỉ áp khi kiem, cho bài đang hiệu lực
        else:
            l3, c3 = kiem_chan(b, ch, hom_nay, anh_xa)
            loi += [x for x in l3 if "sai cấu trúc" not in x]
            canh += c3
            if dem_gap(bai, b.ma) >= 2 and (not b.meta.get("chan") or l3):
                loi.append(f"{b.ma}: đã lặp {dem_gap(bai, b.ma)} lần (gap) mà chưa có chan hợp lệ")
            if "ngoai-le-den" in b.meta and b.tep == LOI and b.meta["ngoai-le-den"] < hom_nay.isoformat():
                loi.append(f"{b.ma}: ngoại lệ lõi đã quá hạn {b.meta['ngoai-le-den']}")
            canh += de_xuat_30_ngay(b, ch, hom_nay)
        if b.trang_thai == "tat" and any(m["loai"] == "gap" and m["ngay"] > b.meta.get("ngay-tat", "9")
                                         for m, _ in b.ghi):
            canh.append(f"{b.ma}: đã tắt mà vẫn gặp lại sau ngày tắt: cân nhắc bật lại (tạo bài mới, gộp bài cũ vào)")
    if luat:
        loi += kiem_loi_han_muc(so, theo_tep, hom_nay)
    return loi, canh


def _trong_ngoai_le(b, hom_nay):
    try:
        return date.fromisoformat(b.meta.get("ngoai-le-den", "")) >= hom_nay
    except ValueError:
        return False


def kiem_loi_han_muc(so, theo_tep, hom_nay):
    """Lõi: tối đa 15 bài đang hiệu lực và tối đa 4000 byte (bài có ngoại lệ còn hạn không tính). Bài tat hay đã
    gộp không được nằm ở lõi."""
    loi = []
    ds = theo_tep.get(LOI, [])
    for b in ds:
        if not b.hieu_luc():
            loi.append(f"{b.ma}: bài {b.trang_thai} phải chuyển khỏi lõi sang tệp mảng")
    tinh = [b for b in ds if b.hieu_luc() and not _trong_ngoai_le(b, hom_nay)]
    if len(tinh) > TOI_DA_BAI_LOI:
        loi.append(f"lõi có {len(tinh)} bài đang hiệu lực (tối đa {TOI_DA_BAI_LOI})")
    if LOI in so.du:
        du = so.du[LOI]
        bo = sum(len(_khoi_bai(b).encode("utf-8")) for b in ds if _trong_ngoai_le(b, hom_nay))
        if len(du) - bo > TOI_DA_BYTE_LOI:
            loi.append(f"loi.md {len(du) - bo} byte (tối đa {TOI_DA_BYTE_LOI})")
    return loi


# ---------------------------------------------------------------- ghi
def _khoi_bai(b):
    dong = [b.dong] + [f"- {k}: {b.meta[k]}" for k in THU_TU_META if k in b.meta] + [d for _, d in b.ghi]
    return "\n".join(dong) + "\n"


def _noi_dung_tep(tep, ds_bai):
    return (f"# Sổ bài học · {tep}\n\n" + "\n".join(_khoi_bai(b) for b in ds_bai)).encode("utf-8")


def _vong_doi(b):
    return {k: b.meta.get(k) for k in VONG_DOI}


def _ban_ke_moi(so, theo_tep):
    dong = []
    for tep, ds in sorted(theo_tep.items()):
        for b in ds:
            dong.append({"tep": tep, "bam": nc.bam_dong(b.dong), "muc": "bai", "ma": b.ma,
                         "vong_doi": _vong_doi(b)})
            if b.chan_da_kiem:
                dong[-1]["chan_da_kiem"] = True
            dong += [{"tep": tep, "bam": nc.bam_dong(d), "muc": m["loai"], "ma": b.ma} for m, d in b.ghi]
    return dong


def _ghi(so, theo_tep, ch):
    """Ghi lại các tệp đổi cùng bản kê (nhật ký ý định). Nội dung mới phải qua kiểm định dạng trước khi ghi."""
    tep = []
    moi_du = {t: _noi_dung_tep(t, ds) for t, ds in theo_tep.items()}
    thu = object.__new__(So)
    thu.__dict__ = dict(so.__dict__, du=moi_du)
    _, _, loi = thu.phan_tich()
    if loi:
        raise nc.LoiDoiSo("nội dung mới không qua kiểm định dạng, chưa ghi: " + "; ".join(loi))
    for t, du in moi_du.items():
        if du != so.du.get(t):
            tep.append((so.duong(t), du, so.bam.get(t), t))
    so_moi = {k: v for k, v in (so.so or {}).items() if k != "dang_ghi"}
    so_moi.update({"phien_ban": nc.PHIEN_BAN_SO, "ten": so.ten_so, "goc": str(so.thu_muc.resolve()),
                   "dong": _ban_ke_moi(so, theo_tep)})
    nc.ghi_co_ban_ke(so.lam_viec, so.ten_so, so.so, so.bam_so, so_moi, tep)
    nc.luu_xac_minh_nhieu(so.lam_viec, list(ch.cho_luu))


def _mo_de_ghi(ch):
    so = So(ch.bot, ch.lam_viec).doc()
    if so.so is not None:
        so.so, so.bam_so, xong = nc.hoan_tat_ghi_do(ch.lam_viec, so.ten_so, so.so, so.bam_so)
        if xong:
            print("đã hoàn tất lượt ghi bị ngắt trước đó")
            so.doc()
        loi, _ = kiem_day_du(so, ch, ch.hom_nay, nguon=False, luat=False)  # chỉ lỗi cấu trúc
        if loi:
            raise nc.LoiNho("sổ không qua kiểm, chưa ghi:\n  " + "\n  ".join(loi))
    elif so.du:
        raise nc.LoiNho("có tệp sổ mà thiếu bản kê: không coi là rỗng")
    bai, theo_tep, _ = so.phan_tich()
    _nap_chan_da_kiem(bai, so.so or {})
    return so, bai, theo_tep


def _lay(bai, ma):
    if not re.fullmatch(r"BH-[1-9]\d*", ma or ""):
        raise nc.LoiDoiSo(f"mã bài dạng BH-<số>: {ma!r}")
    if ma not in bai:
        raise nc.LoiNho(f"không có {ma}")
    return bai[ma]


def _chu(ten, s):
    s = " ".join((s or "").split())
    if not s or re.search(r"[—«»\[\]]", s):
        raise nc.LoiDoiSo(f"--{ten}: không được rỗng hay chứa «—», «», [ ]")
    return s


def _chuyen(theo_tep, b, dich):
    nc.kiem_ten(dich)
    theo_tep[b.tep].remove(b)
    b.tep = dich
    theo_tep.setdefault(dich, []).append(b)


def lenh_tao(ch, a):
    nt, dh, ac = _chu("nguyen-tac", a.nguyen_tac), _chu("dau-hieu", a.dau_hieu), _chu("ap-cho", a.ap_cho)
    tep = nc.kiem_ten(a.mang) if a.mang else LOI
    with nc.giu_khoa(ch.lam_viec, So(ch.bot, ch.lam_viec).ten_so):
        so, bai, theo_tep = _mo_de_ghi(ch)
        # cấp max + 1 trên mọi tệp VÀ bản kê (mã đã dùng không tái dùng)
        da = [b.so for b in bai.values()] + [int(e["ma"][3:]) for e in (so.so or {}).get("dong", [])
                                              if re.fullmatch(r"BH-\d+", e.get("ma", ""))]
        b = Bai(max(da, default=0) + 1, a.nhom, nt, tep, "")
        b.dong = f"## {b.ma} [{a.nhom}] {nt}"
        b.meta = {"dau-hieu": dh, "ap-cho": ac, "trang-thai": "theo-doi"}
        theo_tep.setdefault(tep, []).append(b)
        loi = kiem_loi_han_muc(_so_tam(so, theo_tep), theo_tep, ch.hom_nay)
        if loi:
            raise nc.LoiNho("lõi đầy: " + "; ".join(loi) + ". Chuyển một bài thuong sang mảng (chuyen) hay gộp "
                            "(gop), hoặc tạo bài ở mảng (--mang)")
        _ghi(so, theo_tep, ch)
    print(f"đã tạo {b.ma} ở {tep}.md")


def _so_tam(so, theo_tep):
    thu = object.__new__(So)
    thu.__dict__ = dict(so.__dict__, du={t: _noi_dung_tep(t, ds) for t, ds in theo_tep.items()})
    return thu


def lenh_ghi(ch, a):
    """gap / bat: bản ghi có nguồn kiểm được, không trùng (mã bài, loại, nguồn)."""
    trich = " ".join((a.trich or "").split())
    if not trich or re.search(r"[«»]", trich):
        raise nc.LoiDoiSo("--trich: không được rỗng hay chứa «»")
    loai_nguon, _ = nc.phan_tich_nguon(a.nguon)
    nc.doc_ngay(a.ngay, ch.hom_nay)
    cau = " ".join((a.cau or "").split()) or None
    if (loai_nguon == "hoi") != bool(cau):
        raise nc.LoiDoiSo("--cau bắt buộc với nguồn hoi: và chỉ dùng với nguồn đó")
    with nc.giu_khoa(ch.lam_viec, So(ch.bot, ch.lam_viec).ten_so):
        so, bai, theo_tep = _mo_de_ghi(ch)
        b = _lay(bai, a.ma)
        if b.trang_thai.startswith("da-gop-vao"):
            raise nc.LoiNho(f"{b.ma} đã gộp ({b.trang_thai}): ghi vào bài đích")
        if any(m["loai"] == a.lenh and nguon_chuan(m["nguon"]) == nguon_chuan(a.nguon) for m, _ in b.ghi):
            raise nc.LoiNho(f"{b.ma} đã có bản ghi {a.lenh} từ nguồn {a.nguon}: không ghi trùng")
        dong = f"- {a.lenh} {b.ma} {a.ngay} «{trich}» — {a.nguon}" + (f" — câu «{cau}»" if cau else "")
        m = MAU_GHI.fullmatch(dong)
        if not m:
            raise nc.LoiDoiSo("bản ghi sai dạng")
        ch_ghi = ch.ban_ghi()
        loi, canh = kiem_nguon_chot({"nguon": a.nguon, "ngay": a.ngay, "trich": trich, "cau": cau}, ch_ghi,
                                    ch.hom_nay)
        if loi:
            raise nc.LoiNho(f"không nhận {a.lenh}: {loi}")
        if loai_nguon == "hoi":
            ch.cho_luu.append((a.nguon, f"{nc.chuan(cau)}\n{nc.chuan(trich)}"))
        b.ghi.append((m, dong))
        if b.trang_thai == "tat" and a.lenh == "gap":
            if loi_tat := _kiem_duyet_tat(bai, b, ch_ghi, ch.hom_nay):
                raise nc.LoiNho(loi_tat)
        _ghi(so, theo_tep, ch)
        n = dem_gap(bai, b.ma)
    print(f"đã ghi {a.lenh} cho {b.ma}; số lần lặp: {n}" + (" — từ lần 2 phải có chan hợp lệ" if n >= 2 and not
                                                           b.meta.get("chan") else ""))


def lenh_chan(ch, a):
    gt = " ".join((a.gia_tri or "").split())
    p = phan_tich_chan(gt)
    if p is None:
        raise nc.LoiDoiSo("chan sai cấu trúc (may phep-thu|ci|hook|script, mem luat-nap, chua … (hạn xét: …))")
    if a.da_chan and p[0] != "may":
        raise nc.LoiDoiSo("--da-chan chỉ dùng với chan là may")
    with nc.giu_khoa(ch.lam_viec, So(ch.bot, ch.lam_viec).ten_so):
        so, bai, theo_tep = _mo_de_ghi(ch)
        b = _lay(bai, a.ma)
        if not b.hieu_luc():
            raise nc.LoiNho(f"{b.ma} đang {b.trang_thai}")
        if p[0] == "chua" or b.meta.get("chan", "").startswith("chua "):
            moc = _moc_chua(b, ch.hom_nay)
            if p[0] == "chua" and (nc.doc_ngay(p[2]["ngay"], date.max) - moc).days > HAN_XET_TOI_DA:
                raise nc.LoiDoiSo(f"hạn xét của chan chua không quá {HAN_XET_TOI_DA} ngày từ {moc}")
            b.meta["ngay-chua-dau"] = moc.isoformat()
        b.meta["chan"] = gt
        b.meta["ngay-chan"] = ch.hom_nay.isoformat()
        b.meta["trang-thai"] = "da-chan" if a.da_chan else "theo-doi"
        loi, canh = kiem_chan(b, ch.ban_ghi(), ch.hom_nay, _doc_anh_xa(ch.lam_viec))  # lúc ghi: kho chưa ánh xạ thì kiểm qua gh
        if loi:
            raise nc.LoiNho("chan chưa trỏ cơ chế có thật: " + "; ".join(loi))
        _ghi(so, theo_tep, ch)
    print(f"đã đặt chan cho {b.ma}")


def lenh_chuyen(ch, a):
    dich = nc.kiem_ten(a.sang)
    with nc.giu_khoa(ch.lam_viec, So(ch.bot, ch.lam_viec).ten_so):
        so, bai, theo_tep = _mo_de_ghi(ch)
        b = _lay(bai, a.ma)
        if b.tep == dich:
            raise nc.LoiNho(f"{b.ma} đã ở {dich}.md")
        if b.tep == LOI and b.nhom == "an-toan" and b.hieu_luc():
            raise nc.LoiNho(f"{b.ma} nhóm an-toan đang hiệu lực: không đẩy khỏi lõi (xin ngoại lệ nếu lõi đầy)")
        _chuyen(theo_tep, b, dich)
        loi = kiem_loi_han_muc(_so_tam(so, theo_tep), theo_tep, ch.hom_nay)
        if loi and dich == LOI:
            raise nc.LoiNho("lõi đầy: " + "; ".join(loi))
        _ghi(so, theo_tep, ch)
    print(f"đã chuyển {b.ma} sang {dich}.md")


def _ra_khoi_loi(theo_tep, b, mang):
    if b.tep == LOI:
        if not mang:
            raise nc.LoiDoiSo(f"{b.ma} đang ở lõi: cần --mang <tên> để chuyển sang tệp mảng")
        _chuyen(theo_tep, b, nc.kiem_ten(mang))


def lenh_gop(ch, a):
    with nc.giu_khoa(ch.lam_viec, So(ch.bot, ch.lam_viec).ten_so):
        so, bai, theo_tep = _mo_de_ghi(ch)
        nguon, dich = _lay(bai, a.ma), _lay(bai, a.vao)
        if nguon is dich:
            raise nc.LoiDoiSo("không gộp bài vào chính nó")
        if not nguon.hieu_luc():
            raise nc.LoiNho(f"{nguon.ma} đang {nguon.trang_thai}")
        if not dich.hieu_luc():  # chặn chuỗi A -> B -> C (Neon NHẸ b, lượt xác nhận 7d67c9d)
            raise nc.LoiNho(f"{dich.ma} đang {dich.trang_thai}: gộp vào bài đang hiệu lực")
        if nguon.nhom != dich.nhom:  # chỉ hợp nhất cùng nhóm: bài an-toan không bị đẩy khỏi lõi qua gop
            raise nc.LoiNho(f"{nguon.ma} ({nguon.nhom}) và {dich.ma} ({dich.nhom}) khác nhóm: chỉ gộp cùng nhóm")
        if nguon.nhom == "an-toan" and nguon.tep == LOI and dich.tep != LOI:
            raise nc.LoiNho(f"{nguon.ma} nhóm an-toan ở lõi chỉ gộp vào bài an-toan cũng ở lõi")
        nguon.meta["trang-thai"] = f"da-gop-vao {dich.ma}"
        for k in ("ngoai-le-den", "duyet-ngoai-le"):  # bài rời lõi: ngoại lệ lõi hết ý nghĩa
            nguon.meta.pop(k, None)
        _ra_khoi_loi(theo_tep, nguon, a.mang)
        _ghi(so, theo_tep, ch)
        n = dem_gap(bai, dich.ma)
    print(f"đã gộp {nguon.ma} vào {dich.ma}; {dich.ma} đếm {n} lần lặp"
          + (" — phải có chan hợp lệ" if n >= 2 and not dich.meta.get("chan") else ""))


def lenh_tat(ch, a):
    with nc.giu_khoa(ch.lam_viec, So(ch.bot, ch.lam_viec).ten_so):
        so, bai, theo_tep = _mo_de_ghi(ch)
        b = _lay(bai, a.ma)
        if not b.hieu_luc():
            raise nc.LoiNho(f"{b.ma} đang {b.trang_thai}")
        b.meta["duyet-tat"] = _chu("duyet", a.duyet)
        if loi_tat := _kiem_duyet_tat(bai, b, ch.ban_ghi(), ch.hom_nay):
            raise nc.LoiNho(loi_tat)
        b.meta["trang-thai"] = "tat"
        b.meta["ngay-tat"] = ch.hom_nay.isoformat()
        for k in ("ngoai-le-den", "duyet-ngoai-le"):
            b.meta.pop(k, None)
        _ra_khoi_loi(theo_tep, b, a.mang)
        _ghi(so, theo_tep, ch)
    print(f"đã tắt {b.ma} (giữ nguyên mọi bản ghi)")


def lenh_ngoai_le(ch, a):
    den = nc.doc_ngay(a.den, date.max)
    if den < ch.hom_nay:
        raise nc.LoiDoiSo("--den phải từ hôm nay trở đi")
    with nc.giu_khoa(ch.lam_viec, So(ch.bot, ch.lam_viec).ten_so):
        so, bai, theo_tep = _mo_de_ghi(ch)
        b = _lay(bai, a.ma)
        if b.nhom != "an-toan" or b.tep != LOI:
            raise nc.LoiNho("ngoại lệ lõi chỉ dành cho bài an-toan ở lõi (khi lõi đầy)")
        if den > ch.hom_nay + timedelta(HAN_NGOAI_LE_TOI_DA):
            raise nc.LoiDoiSo(f"ngoại lệ không quá {HAN_NGOAI_LE_TOI_DA} ngày")
        b.meta["ngoai-le-den"] = den.isoformat()
        b.meta["duyet-ngoai-le"] = _chu("duyet", a.duyet)
        _ghi(so, theo_tep, ch)
    print(f"đã ghi ngoại lệ lõi cho {b.ma} đến {den} (cần chủ máy duyệt)")


def lenh_khoi_tao_lai(ch, a):
    """Dựng lại bản kê sổ CHỈ khi bản kê thiếu hay hỏng, và chỉ từ bản kê trong gói sao lưu Drive (như hồ sơ): mọi
    dòng bài, gap, bat của bản sao phải còn trong sổ hiện tại (ở tệp nào cũng được); dòng mới hơn bản sao được nhận
    theo nội dung và ghi số lượng để `kiem` báo mãi; bản kê dựng lại phải qua ĐỦ phép kiểm trước khi ghi."""
    if not a.xac_nhan or not a.tu_goi:
        raise nc.LoiDoiSo("khoi-tao-lai cần --xac-nhan và --tu-goi <nho-*.tar.zst> (gói sao lưu trên Drive)")
    so = So(ch.bot, ch.lam_viec)
    with nc.giu_khoa(ch.lam_viec, so.ten_so):
        so.du, so.bam = {}, {}
        if so.thu_muc.is_dir():
            for p in sorted(so.thu_muc.glob("*.md")):
                so.du[p.stem], so.bam[p.stem] = nc.doc_tep(p)
        if not so.du:
            raise nc.LoiNho("không có tệp sổ để dựng bản kê")
        try:
            nc.doc_so(ch.lam_viec, so.ten_so, True)
            con_doc_duoc = True
        except nc.LoiNho:
            con_doc_duoc = False
        if con_doc_duoc:
            raise nc.LoiNho("bản kê hiện tại còn đọc được: không dựng lại (dùng `kiem` để xem lỗi)")
        bai, theo_tep, loi = so.phan_tich()
        if loi:
            raise nc.LoiNho("sổ sai định dạng, không dựng bản kê: " + "; ".join(loi))
        sao = _ban_ke_trong_goi(a.tu_goi, so.ten_so)
        if sao is None:
            raise nc.LoiNho(f"gói {a.tu_goi} không có bản kê {so.ten_so}: không dựng lại, xử lý tay")
        _nap_chan_da_kiem(bai, sao)
        moi = _ban_ke_moi(so, theo_tep)
        con = collections.Counter((e["bam"], e["muc"]) for e in moi)
        thieu = []
        for e in sao["dong"]:
            if e["muc"] in ("bai", "gap", "bat"):
                if con[(e["bam"], e["muc"])] > 0:
                    con[(e["bam"], e["muc"])] -= 1
                else:
                    thieu.append(f"{e.get('ma')} ({e['muc']})")
        if thieu:
            raise nc.LoiNho("sổ hiện tại thiếu hay sửa dòng so với bản sao, không dựng lại: " + ", ".join(thieu))
        roi_loi = [e.get("ma") for e in sao["dong"] if e["muc"] == "bai" and e["tep"] == LOI
                   and e.get("ma") in bai and bai[e["ma"]].tep != LOI and bai[e["ma"]].nhom == "an-toan"
                   and bai[e["ma"]].hieu_luc()]
        if roi_loi:  # bản sao ghi bài an-toan ở lõi mà nay nằm ở mảng: không dựng lại để «rửa» việc chuyển tay
            raise nc.LoiNho("bài an-toan đang hiệu lực đã rời lõi so với bản sao: " + ", ".join(roi_loi))
        gop_ngoai_loi = [e["ma"] for e in sao["dong"] if e["muc"] == "bai" and e["tep"] == LOI
                         and e.get("ma") in bai and bai[e["ma"]].nhom == "an-toan"
                         and (bd := _dich_gop_cuoi(bai, bai[e["ma"]])) is not None
                         and bd.hieu_luc() and bd.tep != LOI]
        if gop_ngoai_loi:
            raise nc.LoiNho("bài an-toan ở lõi trong bản sao đã gộp ra ngoài lõi: " + ", ".join(gop_ngoai_loi))
        cu_vd = {e.get("ma"): e.get("vong_doi") for e in sao["dong"] if e["muc"] == "bai"}
        doi_vd = sum(1 for e in moi if e["muc"] == "bai" and e["ma"] in cu_vd and cu_vd[e["ma"]] != e["vong_doi"])
        so.so = {"phien_ban": nc.PHIEN_BAN_SO, "ten": so.ten_so, "goc": str(so.thu_muc.resolve()), "dong": moi,
                 "khoi_tao_lai": (sao.get("khoi_tao_lai") or []) + [{
                     "luc": ch.hom_nay.isoformat(), "goi": Path(a.tu_goi).name, "dong_moi": sum(con.values()),
                     "vong_doi_doi": doi_vd}]}
        loi, _ = kiem_day_du(so, ch, ch.hom_nay)
        if loi:
            raise nc.LoiNho("sổ hiện tại không qua kiểm, không dựng bản kê:\n  " + "\n  ".join(loi))
        _, bam_so = nc.doc_tep(nc.duong_so(ch.lam_viec, so.ten_so))
        nc.ghi_an_toan(nc.duong_so(ch.lam_viec, so.ten_so), nc._json_bytes(so.so), bam_so)
    print(f"đã dựng lại bản kê {so.ten_so} từ {Path(a.tu_goi).name}: {sum(con.values())} dòng mới hơn bản sao")


def lenh_kiem(ch, a):
    so = So(ch.bot, ch.lam_viec)
    try:
        so.doc()
        loi, canh = kiem_day_du(so, ch, ch.hom_nay)
    except nc.LoiNho as e:
        loi, canh = [str(e)], []
    for c in canh:
        print(f"cảnh báo: {c}")
    for e in loi:
        print(f"LỖI: {e}")
    print("đạt" if not loi else "KHÔNG ĐẠT")
    nc.luu_xac_minh_nhieu(ch.lam_viec, ch.cho_luu)
    return 1 if loi else 0


def lenh_xem(ch, a):
    so = So(ch.bot, ch.lam_viec).doc()
    bai, theo_tep, loi = so.phan_tich()
    for tep, ds in sorted(theo_tep.items()):
        for b in ds:
            if a.ma and b.ma != a.ma:
                continue
            print(f"{b.dong}   ({tep}.md, {b.trang_thai}, lặp {dem_gap(bai, b.ma)})")
            for k in THU_TU_META[:2] + ["chan"]:
                if k in b.meta:
                    print(f"  {k}: {b.meta[k]}")
    return 1 if loi else 0


def tao_parser():
    p = argparse.ArgumentParser(description="Sổ bài học (việc 5)")
    con = p.add_subparsers(dest="lenh", required=True)

    def lenh(ten, ma=True):
        q = con.add_parser(ten)
        if ma:
            q.add_argument("ma")
        for x in ("--lam-viec", "--chi-muc", "--nguon-phien", "--hom-nay"):
            q.add_argument(x)
        q.add_argument("--bot", required=True)
        return q

    q = lenh("tao", ma=False)
    for x in ("--nguyen-tac", "--dau-hieu", "--ap-cho"):
        q.add_argument(x, required=True)
    q.add_argument("--nhom", required=True, choices=["an-toan", "thuong"])
    q.add_argument("--mang")
    for t in ("gap", "bat"):
        q = lenh(t)
        for x in ("--trich", "--ngay", "--nguon"):
            q.add_argument(x, required=True)
        q.add_argument("--cau")
    q = lenh("chan")
    q.add_argument("--gia-tri", required=True)
    q.add_argument("--da-chan", action="store_true")
    q = lenh("chuyen")
    q.add_argument("--sang", required=True)
    q = lenh("gop")
    q.add_argument("--vao", required=True)
    q.add_argument("--mang")
    q = lenh("tat")
    q.add_argument("--mang")
    q.add_argument("--duyet", required=True, help="người duyệt hoặc nguồn (phien:, hoi:, kho#PR, kho@SHA). "
                   "Bài an-toan hoặc từ gap 2 thiếu chan hợp lệ cần nguồn")
    q = lenh("ngoai-le")
    q.add_argument("--den", required=True)
    q.add_argument("--duyet", required=True, help="chủ máy duyệt ngoại lệ, kèm nguồn")
    q = lenh("xem", ma=False)
    q.add_argument("ma", nargs="?")
    q = lenh("kiem", ma=False)
    q.add_argument("--kiem-mang", action="store_true")
    q = lenh("khoi-tao-lai", ma=False)
    q.add_argument("--xac-nhan", action="store_true")
    q.add_argument("--tu-goi")
    return p


LENH = {"tao": lenh_tao, "gap": lenh_ghi, "bat": lenh_ghi, "chan": lenh_chan, "chuyen": lenh_chuyen,
        "gop": lenh_gop, "tat": lenh_tat, "ngoai-le": lenh_ngoai_le, "kiem": lenh_kiem, "xem": lenh_xem,
        "khoi-tao-lai": lenh_khoi_tao_lai}


def main(argv=None, chay_gh=None):
    a = tao_parser().parse_args(argv)
    try:
        ch = Chung(a, chay_gh)
        ch.chi_nguoi_dung = False  # bản ghi lỗi thường do bên soát (tác tử) viết: không loại đoạn có dấu tác tử
        return LENH[a.lenh](ch, a) or 0
    except nc.LoiNho as e:
        print(f"{'SAI ĐỐI SỐ' if e.ma == 2 else 'LỖI'}: {e}", file=sys.stderr)
        return e.ma
    except OSError as e:
        print(f"LỖI: {e}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    sys.exit(main())
