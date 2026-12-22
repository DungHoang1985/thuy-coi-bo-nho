"""Phần dùng chung của việc 2–5 (`docs/THIET-KE-CHUNG-2-5.md`): ghi an toàn, sổ dòng chỉ thêm, nguồn kiểm được.

Mã thoát chung: 0 đạt, 1 vi phạm hay lỗi đọc (LoiNho), 2 sai đối số (LoiDoiSo).

1. Ghi an toàn (`ghi_an_toan`): người gọi giữ khóa `giu_khoa`; băm lúc đọc và băm lại ngay trước khi ghi, lệch
   thì dừng; tệp tạm cùng thư mục đích, `os.replace`, đọc lại so băm; tệp tạm xóa trong `finally`.
2. Sổ dòng (`<lam_viec>/so-dong/<tên>.json`): băm từng dòng không rỗng của các tệp được theo dõi, kèm mục. `kiem_so`
   bắt dòng mất, dòng sửa tại chỗ, dòng lạ (sửa tay) và dòng chuyển sang tệp khác khi mục cấm chuyển. Bản kê thiếu
   hay hỏng mà tệp đã có: lỗi, không coi là rỗng. Lượt ghi nhiều bước ghi trước ý định vào bản kê (`dang_ghi`) để
   lượt sau hoàn tất được khi máy tắt giữa chừng.
3. Nguồn kiểm được: `phien:<khóa>` (trích đoạn trong ĐÚNG phiên, NFC, ít nhất 4 từ và 16 ký tự), `hoi:<khóa>:<uuid>`
   (câu trả lời hộp hỏi, đọc tệp phiên gốc), `<owner>/<repo>#<số>`, `<owner>/<repo>@<sha>` (kiểm mạng lúc ghi hay
   khi có cờ, ngoại tuyến thì so băm đã lưu ở `<lam_viec>/nguon-da-xac-minh.json`).
"""
import collections
import contextlib
import hashlib
import json
import os
import re
import sqlite3
import subprocess
import unicodedata
import uuid
from datetime import date, datetime
from pathlib import Path

import an_toan
from chung import VN, CauHinh, duong_dai, tach_tu

AN_HAN_NGAY = 2  # phiên chưa vào chỉ mục: cảnh báo trong 2 ngày kể từ <ngày> trên dòng, quá hạn thì lỗi
TU_TOI_THIEU, KY_TU_TOI_THIEU = 4, 16
PHIEN_BAN_SO = 1
CHUA_RO = "có trong phiên, CHƯA rõ người gõ (có thể là lời máy; cần chắc thì mở phiên)"
TEN_NGUON_XAC_MINH = "nguon-da-xac-minh.json"


class LoiNho(Exception):
    """Vi phạm hay lỗi đọc: mã thoát 1."""
    ma = 1


class LoiDoiSo(LoiNho):
    """Sai đối số: mã thoát 2."""
    ma = 2


# ---------------------------------------------------------------- tên tệp
_TEN = re.compile(r"[a-z0-9]+(?:-[a-z0-9]+)*")
_TEN_CAM_WIN = {"con", "prn", "aux", "nul", *(f"com{i}" for i in range(10)), *(f"lpt{i}" for i in range(10))}


def kiem_ten(ten, toi_da=120):
    """Tên tệp: chữ thường không dấu `[a-z0-9-]`, không `..`, không tên thiết bị của Windows. Sai thì LoiDoiSo."""
    if not isinstance(ten, str) or not ten or len(ten) > toi_da or ".." in ten:
        raise LoiDoiSo(f"tên không hợp lệ: {ten!r}")
    for phan in ten.split("--"):
        if not _TEN.fullmatch(phan) or phan in _TEN_CAM_WIN:
            raise LoiDoiSo(f"tên không hợp lệ: {ten!r} (chỉ [a-z0-9-], không tên thiết bị Windows)")
    return ten


# ---------------------------------------------------------------- băm, khóa, ghi an toàn
def bam(b):
    return hashlib.sha256(b if isinstance(b, bytes) else b.encode("utf-8")).hexdigest()


def doc_tep(p):
    """(bytes, sha256) hoặc (None, None) nếu chưa có tệp."""
    try:
        with open(duong_dai(p), "rb") as f:
            du = f.read()
    except FileNotFoundError:
        return None, None
    return du, bam(du)


@contextlib.contextmanager
def giu_khoa(lam_viec, ten):
    """Giữ khóa `<lam_viec>/khoa/<tên>.khoa` (an_toan.khoa_mot_ban). Bản khác đang giữ thì LoiNho."""
    kiem_ten(ten)
    ngoai_drive(lam_viec)
    f = an_toan.khoa_mot_ban(os.path.join(str(lam_viec), "khoa", f"{ten}.khoa"))
    if f is None:
        raise LoiNho(f"phiên khác đang ghi ({ten}): thử lại sau")
    try:
        yield
    finally:
        f.close()


def ngoai_drive(thu_muc):
    """Mọi ghi của việc 2–5 (tệp nhớ, bản kê, khóa, bộ đệm) là sửa tại chỗ nên KHÔNG được nằm trong Drive (Drive
    chỉ thêm). Chặn tại cửa ghi chung thay vì ở từng lệnh gọi. Lồng nhau thì LoiNho."""
    drive = CauHinh().drive
    loi = an_toan.kiem_tach_roi(drive, thu_muc, goc_drive=drive.parent)
    if loi:
        raise LoiNho(f"từ chối ghi: {loi}")


def _con_nguyen(dich, bam_luc_doc):
    """Băm lại tệp đích: phải còn đúng như lúc đọc (None: vẫn chưa có), không thì LoiNho."""
    if doc_tep(dich)[1] != bam_luc_doc:
        raise LoiNho(f"{dich.name}: tệp đổi từ lúc đọc (ghi chen hay sửa tay): dừng, chưa ghi")


_TAM_SOT = re.compile(r"\.(?P<ten>.+)\.[0-9a-f]{32}\.ghi-tam")


def _don_tam_sot(dich):
    """Tệp tạm `.<tên>.<uuid>.ghi-tam` của chính tệp đích mà lượt trước để sót (tắt máy). Người gọi giữ khóa."""
    for t in os.listdir(duong_dai(dich.parent)):
        k = _TAM_SOT.fullmatch(t)
        if k and k["ten"] == dich.name:
            os.remove(duong_dai(dich.parent / t))


def ghi_an_toan(dich, noi_dung, bam_luc_doc):
    """Ghi `noi_dung` (bytes) vào `dich`. `bam_luc_doc` là băm lúc đọc (None: tệp phải CHƯA có). Băm lại ngay
    trước khi ghi, lệch thì LoiNho và không ghi gì. Tệp tạm cùng thư mục đích, os.replace, đọc lại so băm."""
    dich = Path(dich)
    ngoai_drive(dich.parent)
    an_toan.kiem_lien_ket(dich)
    _con_nguyen(dich, bam_luc_doc)
    dich.parent.mkdir(parents=True, exist_ok=True)
    _don_tam_sot(dich)
    tam = dich.parent / f".{dich.name}.{uuid.uuid4().hex}.ghi-tam"
    try:
        with open(duong_dai(tam), "xb") as f:  # tệp tạm mới, cùng thư mục (cùng ổ) với đích
            f.write(noi_dung)
            f.flush()
            os.fsync(f.fileno())
        _con_nguyen(dich, bam_luc_doc)  # lần nữa, sát trước khi thay
        os.replace(duong_dai(tam), duong_dai(dich))
    except OSError as e:  # Windows: tệp đích đang bị chương trình khác giữ (PermissionError), hết chỗ…
        raise LoiNho(f"{dich.name}: không thay được tệp ({e}); chưa ghi") from e
    finally:
        if os.path.exists(duong_dai(tam)):
            os.remove(duong_dai(tam))
    if doc_tep(dich)[1] != bam(noi_dung):
        raise LoiNho(f"{dich.name}: đọc lại sau khi ghi sai băm")


# ---------------------------------------------------------------- sổ dòng chỉ thêm
def bam_dong(dong):
    return bam(dong.rstrip("\r\n"))


def cac_dong(du):
    """Các dòng không rỗng của nội dung (bytes hay None)."""
    if du is None:
        return []
    return [d for d in du.decode("utf-8").splitlines() if d.strip()]


def duong_so(lam_viec, ten):
    return Path(lam_viec) / "so-dong" / f"{kiem_ten(ten)}.json"


def doc_so(lam_viec, ten, co_tep):
    """(bản kê, băm bản kê) hoặc (None, None) nếu chưa có bản kê và chưa có tệp nào (`co_tep` False). Bản kê thiếu
    khi tệp đã có, hay hỏng: LoiNho (không coi là rỗng; dựng lại bằng `khoi-tao-lai --xac-nhan` sau khi khôi phục
    từ bản sao Drive)."""
    du, h = doc_tep(duong_so(lam_viec, ten))
    if du is None:
        if co_tep:
            raise LoiNho(f"thiếu bản kê dòng {ten}.json mà tệp đã có: không coi là rỗng. Khôi phục từ bản sao "
                         "Drive rồi `khoi-tao-lai --xac-nhan --tu-goi <gói>`")
        return None, None
    try:
        so = doc_ban_ke(du)
    except (ValueError, UnicodeDecodeError) as e:
        raise LoiNho(f"bản kê dòng {ten}.json hỏng ({e}): không coi là rỗng. Khôi phục từ bản sao Drive rồi "
                     "`khoi-tao-lai --xac-nhan --tu-goi <gói>`") from e
    return so, h


def doc_ban_ke(du):
    """Phân tích bytes của một bản kê và kiểm cấu trúc (dùng chung cho bản kê đang dùng và bản trong gói sao lưu).
    Sai thì ValueError."""
    so = json.loads(du.decode("utf-8"))
    if not (isinstance(so, dict) and so.get("phien_ban") == PHIEN_BAN_SO and isinstance(so.get("dong"), list)
            and all(isinstance(e, dict) and isinstance(e.get("bam"), str) and isinstance(e.get("tep"), str)
                    and isinstance(e.get("muc"), str) and isinstance(e.get("ma", ""), str) for e in so["dong"])
            and _dang_ghi_hop_le(so.get("dang_ghi"))
            and isinstance(so.get("khoi_tao_lai", []), list)):
        raise ValueError("cấu trúc sai")
    return so


def _dang_ghi_hop_le(dg):
    if dg is None:
        return True
    return (isinstance(dg, dict) and isinstance(dg.get("tep"), list) and dg["tep"]
            and isinstance(dg.get("dong_truoc"), list)
            and all(isinstance(t, dict) and isinstance(t.get("duong"), str) and isinstance(t.get("nhan"), str)
                    and isinstance(t.get("sau"), str) and isinstance(t.get("noi_dung"), str)
                    and (t.get("truoc") is None or isinstance(t["truoc"], str)) for t in dg["tep"]))


def kiem_so(so, tep_hien, cho_phep_chuyen):
    """So nội dung hiện tại với bản kê. `tep_hien`: {nhãn tệp: [dòng không rỗng]}; `cho_phep_chuyen`: {mục: nhãn tệp
    đích được chuyển nguyên văn sang}. Trả [lỗi]: dòng mất hay sửa tại chỗ, dòng chuyển khi mục cấm, dòng lạ."""
    thuc = {nhan: collections.Counter(bam_dong(d) for d in ds) for nhan, ds in tep_hien.items()}
    chu = {nhan: {bam_dong(d): d for d in ds} for nhan, ds in tep_hien.items()}
    can = collections.defaultdict(collections.Counter)
    muc_cua = collections.defaultdict(list)
    for e in so["dong"]:
        can[e["tep"]][e["bam"]] += 1
        muc_cua[(e["tep"], e["bam"])].append(e)
    du = {nhan: thuc.get(nhan, collections.Counter()) - can.get(nhan, collections.Counter())
          for nhan in set(thuc) | set(can)}
    loi = []
    for nhan in sorted(can):
        for h, n in can[nhan].items():
            thieu = n - thuc.get(nhan, collections.Counter())[h]
            for e in muc_cua[(nhan, h)][:max(thieu, 0)]:
                dich = cho_phep_chuyen.get(e["muc"])
                if dich == "*":  # mục chuyển được sang bất kỳ tệp nào khác của cùng bản kê (sổ bài học)
                    dich = next((t for t in sorted(du) if t != nhan and du[t][h] > 0), None)
                if dich and dich != nhan and du.get(dich, collections.Counter())[h] > 0:
                    du[dich][h] -= 1  # chuyển nguyên văn sang tệp đích, mục cho phép
                    continue
                o_dau = [t for t, c in du.items() if c[h] > 0 and t != nhan]
                ma = e.get("ma") or e["muc"]
                if o_dau:
                    du[o_dau[0]][h] -= 1
                    loi.append(f"{ma} ({e['muc']}) bị chuyển từ {nhan} sang {o_dau[0]}: mục này cấm chuyển")
                else:
                    loi.append(f"{ma} ({e['muc']}) ở {nhan}: dòng mất hoặc bị sửa tại chỗ")
    for nhan in sorted(du):
        for h, n in du[nhan].items():
            if n > 0:
                loi.append(f"{nhan}: dòng không có trong bản kê (sửa tay ngoài công cụ?): "
                           f"{chu.get(nhan, {}).get(h, '?')[:100]}")
    return loi


def ghi_co_ban_ke(lam_viec, ten, so_cu, bam_so_cu, so_moi, cac_tep):
    """Ghi các tệp và bản kê như một lượt. `cac_tep`: [(đường, nội dung mới bytes, băm lúc đọc, nhãn tệp trong bản kê)]. Bước 1 ghi bản
    kê mới kèm ý định (`dang_ghi`: băm trước, băm sau, nội dung mới từng tệp); bước 2 ghi từng tệp; bước 3 bỏ ý
    định. Tắt máy giữa chừng thì `hoan_tat_ghi_do` của lượt sau ghi nốt."""
    p = duong_so(lam_viec, ten)
    y_dinh = dict(so_moi, dang_ghi={
        "tep": [{"duong": str(d), "nhan": nhan, "truoc": h, "sau": bam(nd), "noi_dung": nd.decode("utf-8")}
                for d, nd, h, nhan in cac_tep],
        "dong_truoc": (so_cu or {}).get("dong", [])})
    du = _json_bytes(y_dinh)
    ghi_an_toan(p, du, bam_so_cu)
    for d, nd, h, _ in cac_tep:
        ghi_an_toan(d, nd, h)
    xong = _json_bytes({k: v for k, v in so_moi.items() if k != "dang_ghi"})
    ghi_an_toan(p, xong, bam(du))
    return bam(xong)


def hoan_tat_ghi_do(lam_viec, ten, so, bam_so):
    """Lượt ghi trước bị ngắt: tệp nào còn ở băm cũ thì ghi nốt nội dung đã định, rồi bỏ ý định. Tệp không ở băm
    cũ cũng không ở băm mới (sửa chen) thì LoiNho. Trả (bản kê, băm bản kê, đã hoàn tất hay không)."""
    dg = so.get("dang_ghi")
    if not dg:
        return so, bam_so, False
    for t in dg["tep"]:
        h = doc_tep(t["duong"])[1]
        if h == t["sau"]:
            continue
        if h != t["truoc"]:
            raise LoiNho(f"lượt ghi trước bị ngắt và {Path(t['duong']).name} đã bị sửa chen: xử lý tay")
        ghi_an_toan(t["duong"], t["noi_dung"].encode("utf-8"), t["truoc"])
    moi = {k: v for k, v in so.items() if k != "dang_ghi"}
    du = _json_bytes(moi)
    ghi_an_toan(duong_so(lam_viec, ten), du, bam_so)
    return moi, bam(du), True


def ban_ke_hieu_luc(so):
    """Bản kê để so khi có lượt ghi dở: tệp đã ở băm sau so với bản kê mới, tệp còn ở băm trước so với bản kê cũ
    (`dong_truoc`), tệp không nằm trong lượt ghi so với bản kê mới (không đổi). Trả (bản kê, có ghi dở hay không).
    Tệp ở trạng thái khác cả hai (sửa chen): LoiNho."""
    dg = so.get("dang_ghi")
    if not dg:
        return so, False
    cu = set()
    for t in dg["tep"]:
        h = doc_tep(t["duong"])[1]
        if h == t["sau"]:
            continue
        if h != t["truoc"]:
            raise LoiNho(f"lượt ghi trước bị ngắt và {Path(t['duong']).name} đã bị sửa chen: xử lý tay")
        cu.add(t["nhan"])
    dong = [e for e in so["dong"] if e["tep"] not in cu] + [e for e in dg["dong_truoc"] if e["tep"] in cu]
    return dict(so, dong=dong), True


def _json_bytes(o):
    return (json.dumps(o, ensure_ascii=False, indent=1) + "\n").encode("utf-8")


# ---------------------------------------------------------------- nguồn kiểm được
def chuan(s):
    """NFC và gộp khoảng trắng: dạng so nguyên văn."""
    return " ".join(unicodedata.normalize("NFC", s).split())


def du_dai(trich):
    t = chuan(trich)
    return len(tach_tu(t).split()) >= TU_TOI_THIEU and len(t) >= KY_TU_TOI_THIEU


_KHOA = r"(?:claude|codex|codex-luu-tru)(?:/[A-Za-z0-9._-]+)+?\.jsonl(?:\.zst)?"
_KHO = r"[A-Za-z0-9][A-Za-z0-9-]*/[A-Za-z0-9._-]+"
MAU_NGUON = [
    ("phien", re.compile(rf"phien:(?P<khoa>{_KHOA})")),
    ("hoi", re.compile(rf"hoi:(?P<khoa>{_KHOA}):(?P<uuid>[0-9a-f]{{8}}-[0-9a-f]{{4}}-[0-9a-f]{{4}}-[0-9a-f]{{4}}-[0-9a-f]{{12}})")),
    ("pr", re.compile(rf"(?P<kho>{_KHO})#(?P<so>[1-9]\d*)")),
    ("commit", re.compile(rf"(?P<kho>{_KHO})@(?P<sha>[0-9a-f]{{7,40}})")),
]


def phan_tich_nguon(s):
    """(loại, các trường) của một nguồn; sai dạng thì LoiDoiSo."""
    for loai, m in MAU_NGUON:
        k = m.fullmatch(s or "")
        if k:
            d = k.groupdict()
            if "khoa" in d and ({".", "..", "subagents"} & set(d["khoa"].split("/"))):
                break
            return loai, d
    raise LoiDoiSo(f"nguồn không đúng dạng phien:<khóa>, hoi:<khóa>:<uuid>, <owner>/<repo>#<số>, "
                   f"<owner>/<repo>@<sha>: {s!r}")


def doc_ngay(s, hom_nay=None):
    """date từ 'YYYY-MM-DD'; sai dạng hay sau ngày hiện tại (giờ Việt Nam) thì LoiDoiSo."""
    hom_nay = hom_nay or datetime.now(VN).date()
    try:
        if not re.fullmatch(r"\d{4}-\d{2}-\d{2}", s or ""):
            raise ValueError
        d = date.fromisoformat(s)
    except ValueError:
        raise LoiDoiSo(f"ngày không hợp lệ: {s!r}") from None
    if d > hom_nay:
        raise LoiDoiSo(f"ngày {s} sau hôm nay ({hom_nay})")
    return d


def tep_phien(khoa, nguon_phien=None):
    """Đường tệp phiên gốc của khóa: dưới `nguon_phien/<khóa>` (phép thử), không thì theo nguồn của CauHinh."""
    phan_tich_nguon(f"phien:{khoa}")  # chỉ ký tự an toàn, không «..», không subagents
    if nguon_phien:
        goc, rel = Path(nguon_phien), khoa
    else:
        nhan, _, rel = khoa.partition("/")
        goc = next((Path(g) for n, g, _ in CauHinh().nguon if n == nhan), None)
        if goc is None:
            return None
    p = goc / rel
    if not str(p.resolve()).startswith(str(goc.resolve()) + os.sep):
        raise LoiDoiSo(f"khóa phiên ra ngoài thư mục nguồn: {khoa}")
    return p


def _mo_chi_muc(db):
    if not db or not os.path.exists(db):
        return None
    return sqlite3.connect(f"{Path(db).resolve().as_uri()}?mode=ro", uri=True)


def _co_cum(trong, can):
    return f" {can} " in f" {trong} "


def co_trich(g, t):
    """Trích đoạn `t` có trong `g` (đã chuẩn hóa), khớp nguyên văn và không cắt giữa từ."""
    return re.search(r"(?<!\w)" + re.escape(t) + r"(?!\w)", g) is not None


def gom_canh(cap):
    """[(mã dòng, cảnh báo)] -> [câu]. Mọi cảnh báo CHUA_RO gộp thành MỘT câu, cảnh báo khác giữ nguyên."""
    ro = [ma for ma, c in cap if c == CHUA_RO]
    return [f"{ma}: {c}" for ma, c in cap if c != CHUA_RO] + (
        [f"{len(ro)} dòng {CHUA_RO}: {', '.join(ro)}"] if ro else [])


def _loi_doc_phien():
    import chi_muc
    return (*chi_muc._LOI_DOC, ValueError, UnicodeDecodeError)


_LUOT_MAY = ("scheduled", "task_notification", "peer", "host_synthetic", "auto_continuation", "system")


def _lay(o, ten, kieu, so):
    """o[ten] đúng kiểu, thiếu hay null thì giá trị rỗng. Sai kiểu: ValueError nêu số dòng và tên trường, không nêu nội
    dung; nơi đọc tệp đổi thành LoiNho kèm khóa phiên."""
    x = o.get(ten)
    if x is not None and not isinstance(x, kieu):
        raise ValueError(f"dòng {so}: trường {ten} sai kiểu")
    return {dict: {}, list: [], str: ""}[kieu] if x is None else x


def _khoi_chu(o, ten, so):
    """Các khối chữ của trường nội dung (chuỗi, hoặc danh sách khối); khối không phải chữ thì bỏ."""
    if isinstance(o.get(ten), str):
        return [o[ten]]
    nd = _lay(o, ten, list, so)
    if not all(isinstance(x, dict) for x in nd):
        raise ValueError(f"dòng {so}: trường {ten} sai kiểu")
    return [_lay(x, "text", str, so) for x in nd if x.get("type") == "text"]


def _chu_tho(o, so):
    """Các khối chữ THÔ của một bản ghi vai người dùng Claude; bản ghi mà trường cấu trúc nói rõ là máy thì [].
    Không lọc, không gỡ và không đoán gì theo nội dung chữ."""
    dinh = _lay(o, "attachment", dict, so) if o.get("type") == "attachment" else {}
    if dinh.get("type") == "queued_command":
        nguon, noi, ten = dinh, dinh, "prompt"
    elif o.get("type") == "user" and o.get("toolUseResult") is None:
        nguon, noi, ten = o, _lay(o, "message", dict, so), "content"
    else:
        return []
    kieu = _lay(nguon, "origin", dict, so).get("kind")
    if (o.get("isSidechain") or o.get("isCompactSummary") or o.get("isVisibleInTranscriptOnly")
            or o.get("promptSource") == "system" or dinh.get("commandMode") == "task-notification"
            or kieu not in (None, "human", "channel")
            or kieu != "channel" and (o.get("isMeta") or dinh.get("isMeta") or o.get("turnOrigin") in _LUOT_MAY)):
        return []
    return _khoi_chu(noi, ten, so)


def _tin_tho(khoa, nguon_phien):
    """[khối chữ thô] của mọi tin vai người dùng, đọc thẳng tệp phiên gốc; None nếu không có tệp.
    Mỗi khối đứng riêng: trích đoạn không được ghép qua hai khối."""
    import chi_muc
    p = tep_phien(khoa, nguon_phien)
    if p is None or not os.path.isfile(duong_dai(p)):
        return None
    ra = []
    try:
        with chi_muc._mo_dong(p, khoa.endswith(".zst")) as f:
            for so, dong in enumerate(chi_muc._cac_dong(f, None), 1):
                if khoa.startswith("claude/"):
                    if chi_muc._LA_USER.search(dong) or b"queued_command" in dong:
                        ra += _chu_tho(chi_muc._json(dong) or {}, so)
                elif any(x in dong for x in (b"UserMessage", b"user_message", b"session_meta")):
                    o = chi_muc._json(dong) or {}
                    p2 = _lay(o, "payload", dict, so)
                    if o.get("type") == "session_meta" and p2.get("thread_source") not in (None, "user"):
                        return []  # phiên con
                    if p2.get("type") == "user_message":
                        ra.append(_lay(p2, "message", str, so))
                    elif _lay(p2, "item", dict, so).get("type") == "UserMessage":
                        ra += _khoi_chu(p2["item"], "content", so)
    except _loi_doc_phien() as e:
        raise LoiNho(f"không đọc được tệp phiên {khoa}: {e}") from e
    return ra


def kiem_trich_phien(khoa, trich, ngay, nguon_phien=None, hom_nay=None, an_han=True):
    """Trích đoạn phải có NGUYÊN VĂN, LIỀN MẠCH trong chữ thô của một tin vai người dùng ở ĐÚNG phiên `khoa`. Trả
    (lỗi | None, cảnh báo | None).

    Luôn đọc tệp phiên gốc; chỉ mục đã lọc và nối chữ nên không dùng để kết luận. Khớp thì LUÔN là (None, CHUA_RO):
    tệp phiên chỉ nói ai gửi tin, không nói ai viết câu đó. Không còn tệp gốc: không kiểm lại được, cảnh báo trong 2 ngày kể từ <ngày>, quá hạn thì lỗi; lúc ghi (`an_han=False`) thì lỗi ngay."""
    t = chuan(trich)
    if not du_dai(t):
        return f"trích đoạn quá ngắn (cần ít nhất {TU_TOI_THIEU} từ và {KY_TU_TOI_THIEU} ký tự): «{t}»", None
    tin = _tin_tho(khoa, nguon_phien)
    if tin is None:
        if not an_han:
            return f"không thấy tệp phiên {khoa} trên máy: lúc ghi phải đọc được phiên", None
        tre = ((hom_nay or datetime.now(VN).date()) - ngay).days
        loi = f"không kiểm lại được: không còn tệp phiên {khoa} trên máy"
        if tre <= AN_HAN_NGAY:
            return None, f"{loi} (ân hạn tới {AN_HAN_NGAY} ngày sau {ngay})"
        return f"{loi} (quá ân hạn {AN_HAN_NGAY} ngày)", None
    if any(co_trich(chuan(x), t) for x in tin):
        return None, CHUA_RO
    kd = tach_tu(t)
    if kd and any(_co_cum(tach_tu(x), kd) for x in tin):
        return f"trích đoạn lệch dấu, lệch dấu câu hoặc không liền mạch so với lời trong phiên {khoa}: không nhận", None
    return f"trích đoạn không có nguyên văn, liền mạch trong tin người dùng nào của phiên {khoa}", None


def phien_co_that(khoa, ngay, chi_muc_db=None, nguon_phien=None, hom_nay=None, an_han=True):
    """Nguồn `phien:` không kèm trích đoạn (Đã bác, Lỗi đã mắc): phiên phải có ở chỉ mục hay trên máy, hoặc còn
    trong ân hạn. Trả (lỗi | None, cảnh báo | None)."""
    db = _mo_chi_muc(chi_muc_db)
    if db is not None:
        try:
            if db.execute("SELECT 1 FROM tin WHERE khoa=? LIMIT 1", (khoa,)).fetchone():
                return None, None
        except sqlite3.Error as e:
            raise LoiNho(f"không đọc được chỉ mục: {e}") from e
        finally:
            db.close()
    p = tep_phien(khoa, nguon_phien)
    if p is not None and os.path.isfile(duong_dai(p)):
        return None, None
    tre = ((hom_nay or datetime.now(VN).date()) - ngay).days if ngay and an_han else AN_HAN_NGAY + 1
    if tre <= AN_HAN_NGAY:
        return None, f"phiên {khoa} chưa có trong chỉ mục lẫn trên máy: ân hạn tới {AN_HAN_NGAY} ngày sau {ngay}"
    return f"phiên {khoa} không có trong chỉ mục lẫn trên máy", None


def kiem_hoi(khoa, uid, cau, phuong_an, nguon_phien=None):
    """Câu trả lời hộp hỏi (AskUserQuestion) trong tệp phiên gốc: bản ghi `uid` có câu hỏi (nội dung hay tiêu đề)
    khớp `cau` và phương án đã chọn khớp nguyên văn `phuong_an`. Không áp ngưỡng 4 từ. Trả lỗi | None; không có
    tệp phiên thì trả "vang"."""
    p = tep_phien(khoa, nguon_phien)
    if p is None or not os.path.isfile(duong_dai(p)):
        return "vang"
    import chi_muc
    try:
        return _tim_hoi(chi_muc._mo_dong(p, khoa.endswith(".zst")), khoa, uid, cau, phuong_an)
    except _loi_doc_phien() as e:  # cùng bộ đọc (giải nén .zst) và cùng bộ lỗi với _loi_tu_phien
        raise LoiNho(f"không đọc được tệp phiên {khoa}: {e}") from e


def _tim_hoi(f, khoa, uid, cau, phuong_an):
    can = uid.encode()
    with f:
        for so, dong in enumerate(f, 1):
            if can not in dong:
                continue
            try:
                o = json.loads(dong)
            except (ValueError, UnicodeDecodeError):
                continue
            if not isinstance(o, dict) or o.get("uuid") != uid:
                continue
            r = o.get("toolUseResult")
            if not (isinstance(r, dict) and isinstance(r.get("answers"), dict)
                    and isinstance(r.get("questions"), list)):
                return f"bản ghi {uid} không phải câu trả lời hộp hỏi"
            for q in r["questions"]:
                if not isinstance(q, dict) or not isinstance(q.get("question"), str):
                    continue
                if chuan(cau) in (chuan(q["question"]), chuan(_lay(q, "header", str, so))):
                    tl = r["answers"].get(q["question"])
                    if isinstance(tl, str) and chuan(tl) == chuan(phuong_an) and chuan(phuong_an):
                        return None
                    return f"phương án đã chọn ở bản ghi {uid} không khớp nguyên văn"
            return f"bản ghi {uid} không có câu hỏi «{chuan(cau)}»"
    return f"không thấy bản ghi {uid} trong phiên {khoa}"


def _gh_json(duong, chay, trang=False):
    """JSON của `gh api <đường>`; `trang`: lấy mọi trang (--paginate --slurp) rồi nối thành một danh sách."""
    r = chay(["api", *(["--paginate", "--slurp"] if trang else []), duong])
    if r.returncode:
        raise LoiNho(f"gh api {duong}: mã {r.returncode} {(r.stderr or '')[:200]}")
    try:
        o = json.loads(r.stdout or "null")
    except ValueError as e:
        raise LoiNho(f"gh api {duong}: trả JSON hỏng") from e
    if trang:
        return [x for tr in (o or []) for x in (tr if isinstance(tr, list) else [tr]) if isinstance(x, dict)]
    return o


def _chay_gh(doi_so):
    return subprocess.run(["gh", *doi_so], capture_output=True, text=True, encoding="utf-8", timeout=60)


DAU_TAC_TU = re.compile(r"^\s*(?:Co-Authored-By:|Claude-Session:|\[DUET)|Generated with \[?Claude Code|🤖",
                        re.I | re.M)


def van_ban_mang(loai, d, chay=_chay_gh):
    """Các đoạn văn của PR/issue (tiêu đề, thân, bình luận, đánh giá) hay lời commit, lấy qua `gh`."""
    if loai == "commit":
        o = _gh_json(f"repos/{d['kho']}/commits/{d['sha']}", chay)
        return [((o or {}).get("commit") or {}).get("message") or ""]
    ra = []
    o = _gh_json(f"repos/{d['kho']}/issues/{d['so']}", chay) or {}
    ra += [o.get("title") or "", o.get("body") or ""]
    ra += [c.get("body") or "" for c in _gh_json(f"repos/{d['kho']}/issues/{d['so']}/comments", chay, True)]
    if o.get("pull_request"):
        for duoi in ("reviews", "comments"):
            ra += [c.get("body") or "" for c in _gh_json(f"repos/{d['kho']}/pulls/{d['so']}/{duoi}", chay, True)]
    return ra


def ton_tai_mang(loai, d, chay=_chay_gh):
    """PR/issue hay commit có thật trên GitHub (nguồn không kèm trích đoạn). Trả lỗi | None."""
    try:
        if loai == "commit":
            o = _gh_json(f"repos/{d['kho']}/commits/{d['sha']}", chay)
            ok = isinstance(o, dict) and str(o.get("sha", "")).startswith(d["sha"])
        else:
            o = _gh_json(f"repos/{d['kho']}/issues/{d['so']}", chay)
            ok = isinstance(o, dict) and str(o.get("number")) == d["so"]
    except LoiNho as e:
        return f"không thấy nguồn trên GitHub: {e}"
    return None if ok else "không thấy nguồn trên GitHub"


def duong_nguon_xac_minh(lam_viec):
    return Path(lam_viec) / TEN_NGUON_XAC_MINH


def doc_nguon_xac_minh(lam_viec):
    """(danh sách mục, băm tệp). Tệp hỏng thì LoiNho (không coi là rỗng)."""
    du, h = doc_tep(duong_nguon_xac_minh(lam_viec))
    if du is None:
        return [], None
    try:
        o = json.loads(du.decode("utf-8"))
        if not isinstance(o, dict) or not isinstance(o.get("muc"), list):
            raise ValueError("cấu trúc sai")
    except (ValueError, UnicodeDecodeError) as e:
        raise LoiNho(f"{TEN_NGUON_XAC_MINH} hỏng: {e}") from e
    return o["muc"], h


def da_xac_minh(lam_viec, nguon, trich, chi_nguoi_dung=True):
    """Ngoại tuyến: (nguồn, sha256 trích đoạn đã chuẩn hóa) có trong bộ đệm đã xác minh không. `chi_nguoi_dung`:
    chỉ nhận mục được xác minh là lời NGƯỜI DÙNG (lọc dấu tác tử); mục do sổ bài học lưu (nhận cả đoạn tác tử viết)
    không làm bằng chứng cho hồ sơ. Mục cũ thiếu cờ là của hồ sơ (coi như lời người dùng)."""
    h = bam(chuan(trich))
    return any(isinstance(m, dict) and m.get("nguon") == nguon and m.get("sha256") == h
               and (not chi_nguoi_dung or m.get("nguoi_dung", True) is True)
               for m in doc_nguon_xac_minh(lam_viec)[0])


def luu_xac_minh(lam_viec, nguon, trich):
    luu_xac_minh_nhieu(lam_viec, [(nguon, trich)])


def luu_xac_minh_nhieu(lam_viec, cap):
    """Thêm các (nguồn, trích đoạn[, là lời người dùng]) kèm sha256 vào bộ đệm, trong khóa riêng. Chỉ thêm. Người gọi
    chỉ lưu SAU khi dòng dựa vào nguồn đó đã ghi xong (không để mục mồ côi). Mỗi mục ghi chế độ xác minh
    (`nguoi_dung`) để mục của sổ bài học không bị hồ sơ dùng làm bằng chứng lời người dùng."""
    if not cap:
        return
    with giu_khoa(lam_viec, "nguon-da-xac-minh"):
        muc, h = doc_nguon_xac_minh(lam_viec)
        co = {(m.get("nguon"), m.get("sha256"), m.get("nguoi_dung", True)) for m in muc if isinstance(m, dict)}
        moi = list(muc)
        for nguon, trich, *nd in cap:
            t, nd = chuan(trich), (nd[0] if nd else True)
            if (nguon, bam(t), nd) not in co:
                co.add((nguon, bam(t), nd))
                moi.append({"nguon": nguon, "trich": t, "sha256": bam(t), "nguoi_dung": nd})
        if len(moi) != len(muc):
            ghi_an_toan(duong_nguon_xac_minh(lam_viec), _json_bytes({"phien_ban": 1, "muc": moi}), h)


def kiem_mang(loai, d, trich, chay=_chay_gh, bo_tac_tu=True):
    """Kiểm trực tuyến trích đoạn có trong PR/issue hay commit. Trả lỗi | None. `bo_tac_tu`: bỏ đoạn mang dấu tác
    tử (nguồn của lời NGƯỜI DÙNG); sổ bài học tắt cờ này vì bản ghi lỗi thường do bên soát (tác tử) viết."""
    t = chuan(trich)
    if not du_dai(t):
        return f"trích đoạn quá ngắn (cần ít nhất {TU_TOI_THIEU} từ và {KY_TU_TOI_THIEU} ký tự): «{t}»"
    van = [x for x in van_ban_mang(loai, d, chay) if not (bo_tac_tu and DAU_TAC_TU.search(x))]
    if any(co_trich(chuan(x), t) for x in van):
        return None
    return "trích đoạn không có trong nguồn trên GitHub"
