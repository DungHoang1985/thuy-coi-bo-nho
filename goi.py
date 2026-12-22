"""Kho chỉ thêm. Danh mục giữ nghĩa vụ, Kho xác minh bằng chứng. Xem docs/THIET-KE-HUONG-C.md."""
import hashlib
import io
import json
import lzma
import os
import re
import shutil
import sqlite3
import tarfile
import time
import uuid
from collections import Counter, defaultdict
from contextlib import closing
from datetime import datetime
from types import SimpleNamespace
from pathlib import Path

import chi_muc
from an_toan import (DUOI_TAM, DangDoi, LoiChep, NhatKyTam, TEN_TAM, TIEN_TO_TAM, _bam_tep, _doi_ten_khong_de, _thuc,
                     _xoa_tam, bam_on_dinh, khoa_mot_ban, kiem_doi_ten, kiem_lien_ket, kiem_tach_roi, tao_moi)
from chung import BAN_LUU, DOAN_NOI_CU, VN, duong_dai

try:
    from compression import zstd  # Python >= 3.14
    NEN, DUOI_GOI = "zst", ".tar.zst"
    _LOI_NEN = (zstd.ZstdError,)
except ImportError:  # không cài thêm gì: dùng lzma của thư viện chuẩn
    NEN, DUOI_GOI = "xz", ".tar.xz"
    _LOI_NEN = ()
# đọc một gói có thể hỏng: lỗi tệp, tar, giải nén, JSON manifest
_LOI_GOI = (OSError, ValueError, KeyError, TypeError, EOFError, tarfile.TarError, lzma.LZMAError) + _LOI_NEN

DANG_GHI_GIAY = 600  # tệp đổi gần hơn chừng này là đang ghi
CHUP_LAI_BYTE = 1 << 20
CHUP_LAI_GIAY = 2 * 3600
MUC_NEN = 9
TEN_DANH_MUC = "danh-muc-2.db"
THU_MUC_GOI = "goi"
TEN_MANIFEST_TRONG = "MANIFEST.json"
MAU_GOI = re.compile(r"(\d{8}-\d{6})-([0-9a-f]{12})\.tar\.(zst|xz)\Z")
MAU_MANIFEST = re.compile(r"(\d{8}-\d{6})-([0-9a-f]{12})\.manifest\.json\Z")
MAU_TAM_CUC_BO = re.compile(r"(chup|goi|manifest|xep)-[0-9a-f]{32}|dung-lai-[0-9a-f]{32}\Z")
PHIEN_BAN_MANIFEST = 2
_KHOI = 1 << 20


class LoiDauRa(Exception):
    """Lỗi ở tệp ĐẦU RA (tạo, ghi, đóng, đổi tên): không phải lỗi gói, không được lùi sang gói khác."""


def ten_manifest(ten_goi):
    return MAU_GOI.fullmatch(ten_goi).expand(r"\1-\2") + ".manifest.json"


# ---------------------------------------------------------------- danh mục cục bộ
_SO_DO = """
CREATE TABLE IF NOT EXISTS goi(goc TEXT, ten TEXT, sha256 TEXT, size INTEGER, mtime_ns INTEGER, luc_ns INTEGER,
    so_tep INTEGER, PRIMARY KEY(goc, ten));
CREATE TABLE IF NOT EXISTS tep(goc TEXT, khoa TEXT, n INTEGER, sha256 TEXT, size_nguon INTEGER, mtime_ns INTEGER,
    goi TEXT, dang_ghi INTEGER, luc_ns INTEGER, PRIMARY KEY(goc, khoa));
CREATE TABLE IF NOT EXISTS thay(goc TEXT, khoa TEXT, size INTEGER, mtime_ns INTEGER, n INTEGER, sha256 TEXT,
    luc TEXT, PRIMARY KEY(goc, khoa));
CREATE TABLE IF NOT EXISTS lich(goc TEXT, prompt TEXT, PRIMARY KEY(goc, prompt));
CREATE TABLE IF NOT EXISTS cho(goc TEXT, khoa TEXT, n INTEGER, sha TEXT, ten TEXT, size INTEGER, mt INTEGER,
    tao INTEGER, luc INTEGER, PRIMARY KEY(goc,khoa,n,sha));
CREATE TABLE IF NOT EXISTS xac_nhan(goc TEXT, luc_ns INTEGER, loai TEXT, khoa TEXT, sha TEXT, ly_do TEXT);
CREATE TABLE IF NOT EXISTS kho(goc TEXT PRIMARY KEY, thieu INTEGER);
CREATE TABLE IF NOT EXISTS ton(goc TEXT, khoa TEXT, size INTEGER, mt INTEGER, PRIMARY KEY(goc,khoa));
CREATE TABLE IF NOT EXISTS nen_cut(goc TEXT, khoa TEXT, n INTEGER, sha TEXT, PRIMARY KEY(goc,khoa,n,sha));
"""


class DanhMuc:
    """Chỉ mục đích cần bảo vệ. Chứng cứ đã lưu luôn lấy lại từ chính các gói."""

    def __init__(self, duong_dan, goc, chi_doc=False):
        self.goc, self.db, self.lam = _thuc(goc), None, None
        if duong_dan is None:
            return
        self.lam = Path(duong_dan).parent / "lam"
        kiem_lien_ket(duong_dan)
        if chi_doc:
            if os.path.exists(duong_dan):
                self.db = sqlite3.connect(f"{Path(duong_dan).resolve().as_uri()}?mode=ro", uri=True)
            return
        self.db = sqlite3.connect(str(duong_dan))
        self.db.executescript(_SO_DO)
        if not self._q("SELECT 1 FROM kho WHERE goc=?"):
            self._nhap_cu(Path(duong_dan).with_name("danh-muc.db"))

    def _q(self, sql):
        return self.db.execute(sql, (self.goc,)).fetchall() if self.db else []

    def co_bang(self, ten):
        return self.db and self.db.execute("SELECT 1 FROM sqlite_master WHERE name=?", (ten,)).fetchone()

    def _nhap_cu(self, p):
        """Giữ kỳ vọng cả khi gói cũ chưa hiện. Không đoán băm từ cỡ hay mtime."""
        if not p.exists():
            return
        kiem_lien_ket(p)
        with closing(sqlite3.connect(f"{p.resolve().as_uri()}?mode=ro", uri=True)) as cu, self.db:
            self.db.executemany("INSERT OR IGNORE INTO goi VALUES(?,?,?,?,?,?,?)", cu.execute(
                "SELECT goc,ten,sha256,size,mtime_ns,0,so_tep FROM goi WHERE goc=?", (self.goc,)))
            # Bản 1 chỉ ghi stat vào thay. Giữ mọi quan sát không có mục trọn tương ứng.
            self.db.executemany("INSERT OR IGNORE INTO ton VALUES(?,?,?,?)", cu.execute(
                """SELECT goc,khoa,size,mtime_ns FROM thay t WHERE goc=? AND NOT EXISTS
                (SELECT 1 FROM muc m WHERE m.goc=t.goc AND m.khoa=t.khoa
                 AND m.size=t.size AND m.mtime_ns=t.mtime_ns)""", (self.goc,)))

    def tep(self):
        return {r[0]: r[1:] for r in self._q(
            "SELECT khoa,n,sha256,size_nguon,mtime_ns,goi,dang_ghi,luc_ns FROM tep WHERE goc=?")}

    def cac_goi(self):
        return self._q("SELECT ten,sha256,size,mtime_ns,luc_ns FROM goi WHERE goc=? ORDER BY luc_ns,ten")

    def thay(self):
        return {r[0]: r[1:] for r in self._q("SELECT khoa,size,mtime_ns,n,sha256,luc FROM thay WHERE goc=?")}

    def lich(self):
        return {r[0] for r in self._q("SELECT prompt FROM lich WHERE goc=?")}

    def cho(self):
        return self._q("SELECT khoa,n,sha,ten,size,mt,tao,luc FROM cho WHERE goc=? ORDER BY rowid")

    def ghi_goi(self, goi, manifest, moi_dong=True):
        ten, sha, size, mt = goi
        luc = manifest.get("luc_ns", 0)
        with self.db:
            self.db.execute("INSERT OR REPLACE INTO goi VALUES(?,?,?,?,?,?,?)",
                            (self.goc, ten, sha, size, mt, luc, len(manifest["tep"])))
            for x in manifest["tep"]:
                hang = (self.goc, x["khoa"], x["size"], x["sha256"], x["size_nguon"], x["mtime_ns"])
                self.db.execute("""INSERT INTO tep VALUES(?,?,?,?,?,?,?,?,?) ON CONFLICT(goc,khoa)
                    DO UPDATE SET n=excluded.n,sha256=excluded.sha256,size_nguon=excluded.size_nguon,
                    mtime_ns=excluded.mtime_ns,goi=excluded.goi,dang_ghi=excluded.dang_ghi,luc_ns=excluded.luc_ns
                    WHERE ? OR excluded.luc_ns>=tep.luc_ns""", (*hang, ten, int(x["dang_ghi"]), luc, moi_dong))
            self.db.executemany("INSERT OR IGNORE INTO lich VALUES(?,?)",
                                [(self.goc, x) for x in manifest.get("lich", [])])

    def close(self):
        if self.db:
            self.db.close()



# ---------------------------------------------------------------- tệp cục bộ ở ổ làm việc
def _thu_muc_lam(lam_viec):
    p = os.path.join(str(lam_viec), "lam")
    os.makedirs(duong_dai(p), exist_ok=True)
    return p


def _xoa_cuc_bo(p, lam_viec):
    """Chỉ xóa tệp/thư mục tạm của chính công cụ nằm dưới `<lam_viec>/lam`."""
    goc = _thuc(os.path.join(str(lam_viec), "lam"))
    t = _thuc(p)
    if not t.startswith(goc + os.sep):
        raise ValueError(f"từ chối xóa {p}: không nằm trong thư mục làm tạm")
    t = duong_dai(t)
    if os.path.isdir(t) and not os.path.islink(t):
        shutil.rmtree(t)
    elif os.path.lexists(t):
        os.remove(t)


def _don_lam(lam_viec, dm):
    """Dọn tệp tạm cục bộ của lượt trước bị ngắt: CHỈ tên do công cụ đặt (chup-/goi-/manifest-/xep-/dung-lai-).
    Bản chờ `cho-*` không bao giờ dọn ở đây (xem _thu_hoi_mo_coi). Khóa goi.khoa bao trùm cả quét và ghi."""
    lam, canh = _thu_muc_lam(lam_viec), []
    for t in os.listdir(duong_dai(lam)):
        if MAU_TAM_CUC_BO.fullmatch(t):
            try:
                _xoa_cuc_bo(os.path.join(lam, t), lam_viec)
            except OSError as e:  # tệp bị chương trình khác giữ: không được chặn việc chụp nguồn
                canh.append(f"chưa dọn được {t}: {e}")
    return canh


def _bam_dau(p, n):
    h = hashlib.sha256()
    with open(duong_dai(p), "rb") as f:
        con = n
        while con:
            k = f.read(min(_KHOI, con))
            if not k:
                raise LoiChep(f"{p}: ngắn hơn {n} byte")
            h.update(k)
            con -= len(k)
    return h.hexdigest()


def _mo_coi_da_co(p, ban_cho, da_luu, nho):
    """Nội dung bản chờ mồ côi đã được bảo vệ ở nơi khác: (cỡ, sha256) của CẢ tệp có trong gói tốt trên Drive
    (`da_luu`), hoặc cả tệp là tiền tố byte của phần đã ghi nhận của một bản chờ có hàng trong danh mục (`ban_cho`:
    [(đường, n)]). Không so «tới hết dòng cuối»: phần đuôi (một dòng JSON trọn mà thiếu «\n», hay dữ liệu nén)
    có thể chưa từng được lưu. Nguồn sống KHÔNG tính: lượt này có thể chưa chụp được. Tệp rỗng không có gì để mất.
    `nho`: băm đã tính trong lượt này theo (tên, cỡ, mtime)."""
    st = os.stat(duong_dai(p))
    khoa = (os.path.basename(p), st.st_size, st.st_mtime_ns)
    if khoa not in nho:
        nho[khoa] = bam_on_dinh(p)[:2]
    sha, n = nho[khoa]
    if n == 0 or (n, sha) in da_luu:
        return True
    with open(duong_dai(p), "rb") as f:
        dau = f.read(4096)
    for q, m in ban_cho:
        if m < n:
            continue
        try:
            with open(duong_dai(q), "rb") as f:
                if f.read(len(dau)) != dau:
                    continue
            if _dau_trung(q, n, sha):
                return True
        except OSError:
            continue
    return False


def _thu_hoi_mo_coi(lam_viec, dm, da_luu, kq, nho):
    """Bản chờ không còn hàng nào trỏ tới (mất danh mục, lỗi xóa sau giao dịch). Danh mục đáng tin không chứng minh
    được nội dung đã lưu: chỉ thu hồi khi chính nội dung đã có ở nơi khác (_mo_coi_da_co). Không thì giữ, --kiem
    báo cho_mo_coi."""
    lam = _thu_muc_lam(lam_viec)
    hang = dm.db.execute("SELECT ten, n FROM cho").fetchall()  # mọi gốc Drive dùng chung ổ làm việc
    giu = {ten for ten, _ in hang}
    ban_cho = [(os.path.join(lam, ten), n) for ten, n in hang]
    for t in sorted(os.listdir(duong_dai(lam))):
        p = os.path.join(lam, t)
        if not re.fullmatch(r"cho-[0-9a-f]{32}", t) or t in giu or not os.path.isfile(duong_dai(p)):
            continue
        try:
            if _mo_coi_da_co(p, ban_cho, da_luu, nho):
                _xoa_cuc_bo(p, lam_viec)
        except OSError as e:
            kq["canh_bao"].append(f"chưa thu hồi được {t}: {e}")


def _tep_moi(thu_muc, tien_to):
    """Tạo tệp cục bộ mới tên ngẫu nhiên ('xb': không bao giờ đè tệp có sẵn). Trả (đường dẫn, tệp mở ghi)."""
    for _ in range(5):
        p = os.path.join(thu_muc, f"{tien_to}{uuid.uuid4().hex}")
        try:
            return p, open(duong_dai(p), "xb")
        except FileExistsError:
            continue
    raise LoiChep("không tạo được tệp cục bộ mới")


def _xoa_tep_chup(p):
    try:
        os.remove(duong_dai(p))  # bản chụp cục bộ của chính lượt này
    except FileNotFoundError:
        pass


# ---------------------------------------------------------------- chụp nguồn
def chup(nguon, thu_muc, bay_gio_ns, nen_san, cut=None):
    """Đọc nguồn MỘT lượt sang bản chụp cục bộ. Trả (đường chụp, n, sha256 của n byte đầu, stat lúc mở, stat
    sau khi đọc, đang ghi). Đang ghi (đổi gần bay_gio hơn DANG_GHI_GIAY, hay đổi trong lúc đọc): `.jsonl` chỉ
    lấy tới hết dòng hoàn chỉnh cuối. Nguồn ngắn đi trong lúc đọc -> LoiChep. Tệp nén khung chưa đủ: đang ghi
    -> LoiChep; đã đứng yên và `cut` là list -> vẫn giữ nguyên byte, thêm True vào `cut` để báo động."""
    p, ra = _tep_moi(thu_muc, "cho-")
    try:
        with ra, open(duong_dai(nguon), "rb") as vao:
            st = os.fstat(vao.fileno())
            con = st.st_size
            while con:
                k = vao.read(min(_KHOI, con))
                if not k:
                    raise LoiChep(f"nguồn bị cắt khi đang đọc (thiếu {con}/{st.st_size} byte)")
                ra.write(k)
                con -= len(k)
            sau = os.fstat(vao.fileno())
            ra.flush()
            os.fsync(ra.fileno())
        if sau.st_size < st.st_size:
            raise LoiChep("nguồn ngắn đi trong lúc đọc")
        doi = (sau.st_size, sau.st_mtime_ns) != (st.st_size, st.st_mtime_ns)
        if doi and sau.st_size == st.st_size:
            # Nhật ký chỉ nối thêm: đổi mà không dài ra có thể là bị ghi đè (bản chụp nửa cũ nửa mới). NTFS cũng có
            # thể chỉ cập nhật mtime lúc bên ghi đóng tệp: so lại nội dung trước khi kết luận.
            if not _dau_trung(nguon, st.st_size, _bam_dau(p, st.st_size)):
                raise LoiChep("nguồn bị ghi đè trong lúc đọc")
        if nen_san:
            if doi:
                raise LoiChep("tệp nén đang đổi trong lúc đọc")
            try:
                _kiem_zst(p, st.st_size)
            except ThieuZstd:
                raise  # không đọc được thì không biết có cụt hay không: không ghi nhận là cụt
            except LoiChep:
                if cut is None or st.st_mtime_ns > bay_gio_ns - DANG_GHI_GIAY * 10**9:
                    raise
                cut.append(True)  # cụt và đã đứng yên: không chờ mãi, lưu byte để nguồn bị dọn cũng không mất
        dang_ghi = doi or st.st_mtime_ns > bay_gio_ns - DANG_GHI_GIAY * 10**9
        n = st.st_size
        if dang_ghi and not nen_san:
            n = _het_dong_cuoi(p, n)
        h = hashlib.sha256()
        with open(duong_dai(p), "rb") as f:
            con = n
            while con:
                k = f.read(min(_KHOI, con))
                h.update(k)
                con -= len(k)
        return p, n, h.hexdigest(), st, sau, dang_ghi
    except BaseException:
        _xoa_tep_chup(p)
        raise


class ThieuZstd(LoiChep):
    """Python thiếu compression.zstd: không phân biệt được tệp cụt với tệp lành."""


def _kiem_zst(p, n):
    """Đọc đến cuối tất cả khung, kể cả khi tệp cụt đã đứng yên."""
    if not _LOI_NEN:
        raise ThieuZstd("thiếu bộ đọc zstd: cần Python 3.14 trở lên")
    if not n:
        raise LoiChep("tệp zstd rỗng")
    try:
        with zstd.open(duong_dai(p), "rb") as f:
            while f.read(_KHOI):
                pass
    except (EOFError, *_LOI_NEN) as e:
        raise LoiChep(f"khung zstd chưa hoàn chỉnh: {e}") from e


def _het_dong_cuoi(p, n):
    """Vị trí ngay sau ký tự xuống dòng cuối cùng trong n byte đầu của tệp (0 nếu không có)."""
    with open(duong_dai(p), "rb") as f:
        cuoi = n
        while cuoi > 0:
            dau = max(0, cuoi - _KHOI)
            f.seek(dau)
            k = f.read(cuoi - dau)
            i = k.rfind(b"\n")
            if i >= 0:
                return dau + i + 1
            cuoi = dau
    return 0


def _dau_trung(ban, n, sha):
    """n byte đầu của bản chụp có đúng sha256 `sha` (phiên chỉ nối thêm, không bị viết lại) không."""
    h = hashlib.sha256()
    with open(duong_dai(ban), "rb") as f:
        con = n
        while con:
            k = f.read(min(_KHOI, con))
            if not k:
                return False
            h.update(k)
            con -= len(k)
    return h.hexdigest() == sha


class _DocGioiHan(io.RawIOBase):
    def __init__(self, f, n):
        super().__init__()
        self.f, self.con = f, n

    def readable(self):
        return True

    def readinto(self, b):
        if not self.con:
            return 0
        k = self.f.readinto(memoryview(b)[:min(len(b), self.con)])
        self.con -= k
        return k


# ---------------------------------------------------------------- đọc gói (tuần tự, một lượt)
class _DocBam(io.RawIOBase):
    """Đọc tệp gói và băm MỌI byte đi qua (sha256 cả tệp tính trong cùng lượt giải nén)."""

    def __init__(self, f, h):
        super().__init__()
        self.f, self.h, self.n = f, h, 0

    def readable(self):
        return True

    def readinto(self, b):
        k = self.f.readinto(b)
        if k:
            self.h.update(memoryview(b)[:k])
            self.n += k
        return k


class KetQuaGoi:
    """Kết quả đọc một gói: sha256 + cỡ cả tệp, stat lúc mở, manifest TRONG gói, {khóa: (sha, n)} các mục đọc
    được, và lỗi (None nếu gói khớp manifest trong của nó)."""
    __slots__ = ("sha", "size", "st", "manifest", "muc", "loi")


def doc_goi(p, ghi_muc=None, chi_manifest=False):
    """Đọc gói TUẦN TỰ một lượt (không tua lại): băm cả tệp, đối từng mục với manifest trong. ghi_muc(khóa) trả
    tệp mở ghi (hay None) để lấy mục đó ra; lỗi ghi -> LoiDauRa (lỗi đầu ra, không phải lỗi gói, ném lên).
    Lỗi đọc gói (cụt, hỏng nén...) không ném: kq.loi ghi lỗi, kq.muc giữ các mục đã đọc TRỌN trước chỗ hỏng.
    chi_manifest=True: dừng ngay khi đọc xong manifest trong (rẻ khi nó là mục đầu)."""
    kq = KetQuaGoi()
    kq.sha = kq.size = kq.st = kq.manifest = kq.loi = None
    kq.muc = {}
    h = hashlib.sha256()
    try:
        with open(duong_dai(p), "rb") as f:
            kq.st = os.fstat(f.fileno())
            r = _DocBam(f, h)
            with tarfile.open(fileobj=io.BufferedReader(r, _KHOI), mode="r|*") as t:
                for m in t:
                    fo = t.extractfile(m)
                    if m.name == TEN_MANIFEST_TRONG:
                        if kq.manifest is not None:
                            raise LoiChep("gói có hai MANIFEST.json")
                        kq.manifest = _hop_le(json.loads(fo.read().decode("utf-8")))
                        if chi_manifest:
                            return kq
                        continue
                    if fo is None:
                        raise LoiChep(f"mục lạ trong gói: {m.name}")
                    _doc_muc(kq, m.name, fo, ghi_muc)
            while k := f.read(_KHOI):  # phần đệm cuối tar mà bộ đọc dòng chưa lấy
                h.update(k)
                r.n += len(k)
        kq.sha, kq.size = h.hexdigest(), r.n
    except LoiDauRa:
        raise
    except (LoiChep, *_LOI_GOI) as e:
        kq.loi = f"đọc gói lỗi: {e}"
        return kq
    if kq.size != kq.st.st_size:
        kq.loi = f"đọc {kq.size}/{kq.st.st_size} byte"
    elif kq.manifest is None:
        kq.loi = "không có MANIFEST.json trong gói"
    elif _mong(kq.manifest) != kq.muc:
        kq.loi = f"mục trong gói không khớp manifest trong ({len(kq.muc)}/{len(kq.manifest['tep'])})"
    return kq


_KIEU_MUC = {"khoa": str, "size": int, "sha256": str, "size_nguon": int, "mtime_ns": int, "dang_ghi": bool}


def _dung_kieu(v, t):
    """isinstance, nhưng bool (lớp con của int) không được nhận là số."""
    return isinstance(v, t) and (t is bool or not isinstance(v, bool))


def _hop_le(m):
    """Manifest trong đúng cấu trúc (mọi mục đủ khóa đúng kiểu, khóa tệp an toàn) thì trả lại, sai -> ValueError
    (đọc gói ghi lỗi, không ném ra ngoài)."""
    if not isinstance(m, dict) or not isinstance(m.get("tep"), list) or not isinstance(m.get("lich", []), list):
        raise ValueError("manifest trong sai cấu trúc")
    for x in m["tep"]:
        if not isinstance(x, dict) or any(not _dung_kieu(x.get(k), t) for k, t in _KIEU_MUC.items()):
            raise ValueError(f"mục manifest sai cấu trúc: {str(x)[:80]}")
        if not _khoa_an_toan(x["khoa"]) or len(x["sha256"]) != 64:
            raise ValueError(f"mục manifest lạ: {x['khoa'][:80]}")
    if not _dung_kieu(m.get("luc_ns", 0), int) or not isinstance(m.get("goi_truoc", []), list):
        raise ValueError("manifest trong sai cấu trúc")
    if not all(isinstance(x, str) for x in m.get("lich", []) + m.get("goi_truoc", [])):
        raise ValueError("lịch hoặc danh sách gói sai")
    return m


def _khoa_an_toan(khoa):
    """Khóa tệp tương đối kiểu «nhãn/đường/dẫn»: không tuyệt đối, không «..», không «\\», không ổ đĩa."""
    phan = khoa.split("/")
    return bool(khoa) and not khoa.startswith("/") and "\\" not in khoa and ":" not in khoa and \
        ".." not in phan and "" not in phan


def _mong(manifest):
    return {x["khoa"]: (x["sha256"], x["size"]) for x in manifest["tep"]}


def _doc_muc(kq, ten, fo, ghi_muc):
    hm, nm, ra = hashlib.sha256(), 0, ghi_muc(ten) if ghi_muc else None
    try:
        while k := fo.read(_KHOI):
            hm.update(k)
            nm += len(k)
            if ra:
                try:
                    ra.write(k)
                except OSError as e:
                    raise LoiDauRa(e) from e
    finally:
        if ra:
            try:
                with ra:
                    ra.flush()
                    os.fsync(ra.fileno())
            except OSError as e:
                raise LoiDauRa(e) from e
    kq.muc[ten] = (hm.hexdigest(), nm)


def muc_dung(kq):
    """Các mục đọc TRỌN và khớp manifest trong (dùng được cả khi phần khác của gói hỏng): {khóa: mục manifest}."""
    if not kq.manifest:
        return {}
    return {x["khoa"]: x for x in kq.manifest["tep"] if kq.muc.get(x["khoa"]) == (x["sha256"], x["size"])}


def xac_minh(p, sha_mong=None, ghi_muc=None):
    """Đọc kiểm cả gói. Trả KetQuaGoi; kq.loi khác None nếu: đọc lỗi, manifest trong thiếu, mục lệch manifest
    trong, hay sha256 cả tệp khác `sha_mong` (sha256 trong danh mục). LoiDauRa thì ném lên."""
    kq = doc_goi(p, ghi_muc)
    if kq.loi is None and sha_mong and kq.sha != sha_mong:
        kq.loi = "sha256 cả gói khác danh mục"
    return kq


def manifest_trong(p):
    """Manifest TRONG gói (đọc tới nó; gói mới thì nó là mục đầu). Lỗi -> ném _LOI_GOI."""
    kq = doc_goi(p, chi_manifest=True)
    if kq.manifest is None:
        raise LoiChep(kq.loi or "không có MANIFEST.json trong gói")
    return kq.manifest


def cac_goi_tren_drive(drive):
    """({tên gói: (đường gói, đường manifest ngoài | None)}, [manifest ngoài không có gói])."""
    thu_muc = os.path.join(str(drive), THU_MUC_GOI)
    try:
        ten = set(os.listdir(duong_dai(thu_muc)))
    except FileNotFoundError:
        return {}, []
    goi, co_goi = {}, set()
    for t in sorted(ten):
        if MAU_GOI.fullmatch(t):
            m = ten_manifest(t)
            goi[t] = (os.path.join(thu_muc, t), os.path.join(thu_muc, m) if m in ten else None)
            co_goi.add(m)
    le = sorted(os.path.join(thu_muc, t) for t in ten if MAU_MANIFEST.fullmatch(t) and t not in co_goi)
    return goi, le


_BO_QUA_LA = {"desktop.ini", "thumbs.db"}  # tệp hệ điều hành tự đặt


def tep_la_tren_drive(drive):
    """Tên trong goi/ không phải gói, manifest hay tệp tạm của công cụ: bản sao xung đột Drive kiểu
    «… (1).tar.zst», gói bị đổi tên. Công cụ không bao giờ tự tạo các tên này."""
    thu_muc = os.path.join(str(drive), THU_MUC_GOI)
    try:
        ten = os.listdir(duong_dai(thu_muc))
    except FileNotFoundError:
        return []
    return sorted(os.path.join(thu_muc, t) for t in ten
                  if not (MAU_GOI.fullmatch(t) or MAU_MANIFEST.fullmatch(t) or TEN_TAM.fullmatch(t))
                  and t.lower() not in _BO_QUA_LA)


def _ghi_manifest(ngoai, dich, nhat_ky, lam):
    p, f = _tep_moi(lam, "manifest-")
    try:
        with f:
            f.write(json.dumps(ngoai, ensure_ascii=False, indent=1).encode("utf-8"))
        _cong_bo(p, dich, nhat_ky)
    finally:
        _xoa_tep_chup(p)


def _cong_bo(tep_cuc_bo, ten_drive, nhat_ky):
    """Tạo `ten_drive` mới từ tệp cục bộ (không bao giờ đè). Tên đã có mà CÙNG sha256 thì coi như đã công bố
    (lượt trước bị ngắt sau khi tạo). Trả (sha256, số byte, stat lúc đọc lại kiểm)."""
    bam, n = _bam_tep(tep_cuc_bo)
    try:
        st = tao_moi(tep_cuc_bo, bam, n, ten_drive, nhat_ky)
    except FileExistsError:
        bam2, n2, st = bam_on_dinh(ten_drive)
        if (bam2, n2) != (bam, n):
            raise LoiChep(f"{ten_drive} đã có với nội dung khác: không đè") from None
    return bam, n, st


# ---------------------------------------------------------------- một lượt lưu
def dong_goi(nguon, drive, lam_viec, lich=(), bao=None, du_trong=5 * 10**9, du_trong_drive=10**9, bay_gio=None,
             muc_nen=MUC_NEN, da_doc=None):
    """Một lượt lưu: đóng một gói bất biến cho mọi tệp cần lưu rồi đưa lên Drive. Trả dict số liệu."""
    lam_viec = str(lam_viec)
    loi_tach = kiem_tach_roi(drive, lam_viec)
    if loi_tach:
        raise ValueError(loi_tach)
    os.makedirs(lam_viec, exist_ok=True)
    bat_dau = time.monotonic()
    luc = time.time_ns() if bay_gio is None else int(bay_gio * 10**9)
    kq = {"tep_nguon": 0, "can_xet": 0, "tep_vao_goi": 0, "tep_dang_ghi": 0, "hoan_nguong": 0,
          "byte_cho": 0, "tuoi_cho_giay": 0, "byte_nguon_vao_goi": 0, "goi": None, "goi_byte": 0, "chi_cap_nhat": 0, "goi_mat": [],
          "goi_nhan_lai": [], "goi_la_hong": [], "manifest_tao_lai": [], "tam_da_don": 0, "canh_bao": [], "loi": []}
    giu = khoa_mot_ban(os.path.join(lam_viec, "goi.khoa"))  # hai lượt cùng thư mục làm việc: một lượt dừng
    if giu is None:
        kq["loi"] = ["dừng: đã có một lượt đóng gói khác đang chạy trên thư mục làm việc này"]
        return kq
    with giu, closing(DanhMuc(os.path.join(lam_viec, TEN_DANH_MUC), drive)) as dm:
        _dong_goi(nguon, drive, lam_viec, lich, du_trong, du_trong_drive,
                  luc, muc_nen, kq, dm, da_doc)
    kq["giay"] = round(time.monotonic() - bat_dau, 1)
    return kq


def _bam_neu_yen(p, *moc):
    """bam_on_dinh, hoặc (None, 0, None...) khi tệp đổi đúng lúc đọc: phiên đang ghi, để chup() lo."""
    try:
        return bam_on_dinh(p, *moc)
    except DangDoi:
        return (None, 0, None, *(None for _ in moc))


def _giu_nguon(dm, ds, lam, luc, du_trong, kq, bat_buoc=()):
    """Chụp trước khi đụng Drive. Tệp chờ nằm ngoài mẫu dọn tạm của lam/."""
    cu, da = dm.thay(), dm.tep()
    cho = defaultdict(list)
    for row in dm.cho():
        cho[row[0]].append(row)
    with dm.db:
        dm.db.executemany("INSERT OR IGNORE INTO thay VALUES(?,?,?,?,NULL,NULL,?)",
                          [(dm.goc, k, st.st_size, st.st_mtime_ns, luc) for k, _, st in ds])
    for k, p, st in ds:
        t, c = da.get(k), cu.get(k)
        try:
            # Không ghi lại 6 GiB bản đã lưu mỗi lượt. Stat không bao giờ thay được băm.
            if cho[k] and c and c[0] == st.st_size and c[2] == c[0]:
                sha, n, _ = _bam_neu_yen(p)
                if (n, sha) == c[2:4] and any(
                        row[1:3] == (n, sha) and os.path.isfile(q := duong_dai(os.path.join(lam, row[3])))
                        and _dau_trung(q, n, sha) for row in cho[k]):
                    continue
            if t and t[4] not in bat_buoc and st.st_size == t[0] and c and c[0] <= st.st_size and \
                    c[2:4] in ((None, None), t[:2]):
                sha, n, yen = _bam_neu_yen(p)
                if (n, sha) == t[:2]:
                    mt = yen.st_mtime_ns
                    if c[:4] != (n, mt, n, sha) or t[5]:
                        with dm.db:
                            dm.db.execute("UPDATE thay SET size=?,mtime_ns=?,n=?,sha256=? WHERE goc=? AND khoa=?",
                                          (n, mt, n, sha, dm.goc, k))
                            dm.db.execute("UPDATE tep SET mtime_ns=?,dang_ghi=0 WHERE goc=? AND khoa=?",
                                          (mt, dm.goc, k))
                        kq["chi_cap_nhat"] += 1
                    continue
            if shutil.disk_usage(lam).free < du_trong + 2 * st.st_size:
                kq["loi"].append("dừng: ổ làm việc không đủ chỗ")
                continue  # vẫn còn chỗ cho các phiên nhỏ phía sau
            cut = []
            ban, n, sha, mo, sau, dg = chup(p, lam, luc, k.endswith(".zst"), cut)
            # Dấu đã thấy gồm cả nửa dòng cuối đã đọc mà bản chụp (n) chưa lấy.
            dau = (n, sha) if n == mo.st_size else (mo.st_size, _bam_dau(ban, mo.st_size))
            kq["can_xet"] += 1
            if cut:
                kq["loi"].append(f"{k}: tệp nén cụt đã đứng yên, lưu nguyên byte")
                with dm.db:
                    dm.db.execute("INSERT OR IGNORE INTO nen_cut VALUES(?,?,?,?)", (dm.goc, k, n, sha))
            try:
                if not _dau_trung(ban, n, sha):
                    raise LoiChep("bản chụp không khớp manifest")
                trung = t and t[:2] == (n, sha) and t[4] not in bat_buoc
                # Cỡ đã thấy là bằng chứng kể cả khi lượt trước chưa kịp băm (hết chỗ, tệp bị khóa).
                lech = bool(c) and (mo.st_size < c[0] or (c[3] is not None and not _dau_trung(ban, c[2], c[3])))
                if lech:
                    kq["loi"].append(f"{k}: nguồn bị cắt hoặc đổi phần đã thấy")
                thay_the = [x for x in cho[k] if x[1] <= n and _dau_trung(ban, x[1], x[2])]
                with dm.db:
                    if not lech:
                        dm.db.execute("INSERT OR REPLACE INTO thay VALUES(?,?,?,?,?,?,?)",
                                      (dm.goc, k, dau[0], sau.st_mtime_ns, *dau, luc))
                    if trung:
                        kq["chi_cap_nhat"] += 1
                    elif n or not dg:
                        # Chỉ bỏ bản cũ khi giao dịch trỏ sang tệp mới đã fsync và đọc lại.
                        dm.db.executemany("DELETE FROM cho WHERE goc=? AND ten=?", [(dm.goc, x[3]) for x in thay_the])
                        dm.db.execute("INSERT INTO cho VALUES(?,?,?,?,?,?,?,?,?)",
                                      (dm.goc, k, n, sha, os.path.basename(ban), mo.st_size, mo.st_mtime_ns,
                                       getattr(mo, "st_birthtime_ns", mo.st_mtime_ns), luc))
                        ban = None
                if ban is None:
                    for x in thay_the:
                        _xoa_cuc_bo(os.path.join(lam, x[3]), os.path.dirname(lam))
            finally:
                if ban:
                    _xoa_tep_chup(ban)
        except OSError as e:
            kq["loi"].append(f"{k}: {e}")


def _dong_goi(nguon, drive, lam_viec, lich, du_trong, du_trong_drive, luc, muc_nen, kq, dm, da_doc):
    lam = _thu_muc_lam(lam_viec)
    # Dọn trước khi đo chỗ trống và trước nhánh Drive vắng: rác lượt bị ngắt không được chặn lượt này.
    kq["canh_bao"] += _don_lam(lam_viec, dm)
    nho = {}
    # Bản mồ côi đã có bản chờ thay thế trong danh mục: thu hồi trước khi đo chỗ trống để chụp.
    _thu_hoi_mo_coi(lam_viec, dm, set(), kq, nho)
    ds = chi_muc.liet_ke(nguon, loi=kq["loi"])
    kq["tep_nguon"] = len(ds)
    # SQLite và manifest cùng cần khóa UTF-8. Giữ lỗi để không báo đủ.
    hop_le = []
    for muc in ds:
        try:
            muc[0].encode("utf-8")
        except UnicodeEncodeError:
            kq["loi"].append(f"Tên tệp không hợp lệ UTF-8: {muc[0]!a}")
        else:
            hop_le.append(muc)
    ds = hop_le
    with dm.db:
        dm.db.executemany("INSERT OR IGNORE INTO lich VALUES(?,?)", [(dm.goc, x) for x in lich])
    _giu_nguon(dm, ds, lam, luc, du_trong, kq)
    _thu_hoi_mo_coi(lam_viec, dm, set(), kq, nho)  # sau khi chụp: so với bản chờ đã ghi nhận; không cần Drive
    if not Path(drive).parent.exists():
        kq["drive_vang"] = True
        kq["loi"].append("dừng: Drive chưa chạy, bản chờ ở ổ làm việc")
        return
    thu_muc_goi = os.path.join(str(drive), THU_MUC_GOI)
    nhat_ky = NhatKyTam(lam_viec)
    try:
        kq["tam_da_don"], loi_don, canh = nhat_ky.don()
        kq["canh_bao"] += canh
        kq["loi"] += loi_don
        kiem_doi_ten(thu_muc_goi, nhat_ky)
    except OSError as e:
        kq["loi"].append(f"dừng: {e}")
        return
    kho = Kho(dm, drive, kq, nhat_ky, lam, da_doc)
    _thu_hoi_mo_coi(lam_viec, dm, {x for m in kho.muc.values() for x in m}, kq, nho)
    mat = {x[0] for x in dm.cac_goi()} - kho.tot
    kq["goi_mat"] = sorted(mat)
    if mat:
        da = dm.tep()
        _giu_nguon(dm, [x for x in ds if x[0] in da and da[x[0]][4] in mat], lam, luc, du_trong, kq, mat)
    ban_chup, chon = [], set()
    con = {k: st.st_mtime_ns for k, _, st in ds}
    co_st = {k: st for k, _, st in ds}
    cho_ds = dm.cho()
    so_ban = Counter(x[0] for x in cho_ds)
    da_cut = set(dm._q("SELECT khoa,n,sha FROM nen_cut WHERE goc=?"))
    for k, n, sha, ten, size, mt, tao, _ in cho_ds:
        p = os.path.join(lam, ten)
        if (n, sha) in kho.muc[k]:
            continue
        if not os.path.isfile(duong_dai(p)) or not _dau_trung(p, n, sha):
            kq["loi"].append(f"{k}: bản chờ sai băm")
            continue
        # Bản cụt đã ghi nhận lúc chụp (đã đứng yên khi đó): đưa lên luôn, kể cả khi nguồn đã bị dọn.
        if k.endswith(".zst") and (k, n, sha) not in da_cut:
            try:
                _kiem_zst(p, n)  # bản chờ do phiên bản cũ tạo
            except ThieuZstd as e:
                kq["loi"].append(f"{k}: {e}")
                continue
            except OSError as e:
                kq["loi"].append(f"{k}: {e}")
                st = co_st.get(k)
                # Đưa lên khi bản cụt này đã đứng yên và nguồn vẫn đúng bản đó, hoặc nguồn đã mất (bản chờ là
                # bản duy nhất còn lại). Nguồn còn đang đổi thì chờ bản trọn.
                yen = mt <= luc - DANG_GHI_GIAY * 10**9
                if not (yen and (st is None or (st.st_size, st.st_mtime_ns) == (n, mt))):
                    continue
                with dm.db:
                    dm.db.execute("INSERT OR IGNORE INTO nen_cut VALUES(?,?,?,?)", (dm.goc, k, n, sha))
        dg = k in con and con[k] > luc - DANG_GHI_GIAY * 10**9
        cu = max(kho.muc[k], key=lambda x: (kho.muc[k][x], x[0]), default=None)  # cùng lúc: bản dài hơn
        # Nghỉ giữa hai tin ngắn không đồng nghĩa phải chép lại cả phiên lớn.
        noi_it = cu and 100 * (n - cu[0]) <= cu[0]
        if (k in con and (dg or noi_it) and cu and cu[0] and so_ban[k] == 1 and 0 < n - cu[0] < CHUP_LAI_BYTE and
                0 <= luc - kho.muc[k][cu] < CHUP_LAI_GIAY * 10**9 and _dau_trung(p, *cu)):
            kq["hoan_nguong"] += 1
            kq.setdefault("phien_hoan", {})[k] = (n, sha)
            kq["byte_cho"] += n - cu[0]
            kq["tuoi_cho_giay"] = max(kq["tuoi_cho_giay"], (luc - kho.muc[k][cu]) // 10**9)
        elif k not in chon:
            st = SimpleNamespace(st_size=size, st_mtime_ns=mt, st_birthtime_ns=tao)
            ban_chup.append((k, p, n, sha, st, dg))
            chon.add(k)
    if ban_chup or dm.lich() - kho.lich:
        try:
            tar, m = _dong_tar(ban_chup, lam, lam_viec, muc_nen, sorted(dm.lich()), luc)
            try:
                goi = _dua_len(tar, m, thu_muc_goi, nhat_ky, lam, du_trong_drive, kq)
            finally:
                _xoa_cuc_bo(tar, lam_viec)
            if goi:
                dm.ghi_goi(goi, m)
                kq.update(tep_vao_goi=len(ban_chup), tep_dang_ghi=sum(x[5] for x in ban_chup),
                          byte_nguon_vao_goi=sum(x[2] for x in ban_chup))
                kho.them(goi[0], m)
        except _LOI_GOI as e:
            kq["loi"].append(f"dừng: đóng gói hỏng, bỏ cả gói lượt này: {e}")
    for k, n, sha, ten, *_ in dm.cho():
        if (n, sha) in kho.muc[k]:
            with dm.db:
                dm.db.execute("DELETE FROM cho WHERE goc=? AND ten=?", (dm.goc, ten))
            _xoa_cuc_bo(os.path.join(lam, ten), lam_viec)


def _dong_tar(ban_chup, lam, lam_viec, muc_nen, lich, luc):
    """Đóng tar nén cục bộ: MANIFEST.json là mục đầu, các tệp theo thứ tự tạo. Đọc lại kiểm từng mục trước khi
    trả. Lỗi bất kỳ khi đang ghi -> ném lên (bỏ CẢ gói). Trả (đường tar, manifest)."""
    ban_chup = sorted(ban_chup, key=lambda x: (getattr(x[4], "st_birthtime_ns", x[4].st_mtime_ns), x[0]))
    manifest = {"phien_ban": PHIEN_BAN_MANIFEST, "nen": NEN, "luc": datetime.fromtimestamp(luc / 10**9, VN).isoformat(timespec="seconds"),
                "luc_ns": luc, "lich": lich,
                "tep": [{"khoa": k, "size": n, "sha256": s, "size_nguon": st.st_size, "mtime_ns": st.st_mtime_ns,
                         "tao_ns": getattr(st, "st_birthtime_ns", st.st_mtime_ns), "dang_ghi": bool(dg)}
                        for k, _, n, s, st, dg in ban_chup]}
    duong_tar, ra = _tep_moi(lam, "goi-")
    try:
        with ra:
            with tarfile.open(fileobj=ra, mode="w:" + NEN,
                              **({"level": muc_nen} if NEN == "zst" else {"preset": 6})) as tar:  # xz 9 cần ~674 MiB RAM
                du_lieu = json.dumps(manifest, ensure_ascii=False, indent=1).encode("utf-8")
                ti = tarfile.TarInfo(TEN_MANIFEST_TRONG)
                ti.size, ti.mtime, ti.mode = len(du_lieu), luc // 10**9, 0o644
                tar.addfile(ti, io.BytesIO(du_lieu))
                for khoa, ban, n, _, st, _ in ban_chup:
                    ti = tarfile.TarInfo(khoa)
                    ti.size, ti.mtime, ti.mode = n, st.st_mtime_ns // 10**9, 0o644
                    with open(duong_dai(ban), "rb") as f:
                        tar.addfile(ti, io.BufferedReader(_DocGioiHan(f, n)))
            ra.flush()
            os.fsync(ra.fileno())
        _kiem_tar(duong_tar, manifest)
    except BaseException:
        _xoa_cuc_bo(duong_tar, lam_viec)
        raise
    return duong_tar, manifest


def _kiem_tar(duong_tar, manifest):
    """Đọc lại gói CỤC BỘ trước khi đưa lên: manifest trong đúng là manifest này, từng mục khớp. Sai -> LoiChep."""
    kq = doc_goi(duong_tar)
    if kq.loi or kq.manifest != manifest:
        raise LoiChep(f"gói cục bộ không khớp manifest ({kq.loi or 'manifest trong khác'})")


def _dua_len(duong_tar, manifest, thu_muc_goi, nhat_ky, lam, du_trong_drive, kq):
    """Đưa gói rồi manifest ngoài lên Drive. Trả (tên, sha, size, mtime_ns) khi CẢ HAI đã đọc lại khớp, không
    thì None (lỗi ghi vào kq['loi'])."""
    bam, n = _bam_tep(duong_tar)
    if shutil.disk_usage(thu_muc_goi).free < n + du_trong_drive:
        kq["loi"].append(f"dừng: Drive còn dưới {(n + du_trong_drive) / 1e9:.1f} GB, chưa đưa gói lên")
        return None
    ten = f"{datetime.now(VN):%Y%m%d-%H%M%S}-{bam[:12]}{DUOI_GOI}"
    try:
        bam, n, st = _cong_bo(duong_tar, os.path.join(thu_muc_goi, ten), nhat_ky)
        ngoai = dict(manifest, goi=ten, sha256=bam, size=n)
        _ghi_manifest(ngoai, os.path.join(thu_muc_goi, ten_manifest(ten)), nhat_ky, lam)
    except OSError as e:
        kq["loi"].append(f"đưa gói lên Drive: {e}")
        return None
    kq.update(goi=ten, goi_byte=n)
    return ten, bam, n, st.st_mtime_ns


# ---------------------------------------------------------------- kiểm
BAO_DONG = ("goi_thieu", "goi_hong", "manifest_le", "manifest_loi", "danh_muc_trong", "chua_co_ban",
            "chua_luu", "mat_chua_luu", "mat_duoi_dang_ghi", "loi_duyet", "luc_tuong_lai", "goi_chua_nhan",
            "nguon_lech", "nguon_vang", "lich_thieu", "ton_cu", "cho", "tep_la", "nen_cut", "cho_mo_coi")


# Báo động thử lại không gỡ được: cần người xem rồi xử lý tay.
_GO_MAT = ("phần đã thấy ở nguồn nay mất hay bị sửa: tìm lại tệp, xem các gói cũ; chấp nhận thì chạy "
           "dong-bo.py --xac-nhan-mat <khóa> --nguoi \"...\" --ly-do \"...\"")
XU_LY_TAY = {
    "tep_la": "tên lạ trong goi/ (bản sao xung đột Drive?): so với gói gốc rồi dời ra ngoài goi/",
    "nen_cut": "tệp .zst nguồn cụt, đã lưu nguyên byte: dời nguồn cụt ra khỏi thư mục phiên khi đã xem",
    "cho_mo_coi": "bản chờ không còn trong danh mục: so với gói trên Drive rồi mới xóa tay",
    "nguon_lech": _GO_MAT,
    "nguon_vang": "nguồn đã vắng trên máy (bản đã lưu còn trong gói): kiểm tra rồi chạy dong-bo.py --xac-nhan-vang <khóa> --ly-do \"...\"",
    "mat_duoi_dang_ghi": _GO_MAT, "mat_chua_luu": _GO_MAT,
    "danh_muc_trong": "mất lịch sử danh mục: khôi phục bản sao danh mục, hoặc đối chiếu độc lập toàn bộ lịch sử rồi chạy dong-bo.py --da-doi-chieu-lich-su --ly-do \"...\"",
}


# Kết luận về kho: ba trạng thái. Chỉ DU mới là day_du=True.
DU, DU_TRU_CODEX_VANG, CHUA_DU = "du", "du_tru_codex_vang", "chua_du"


def dat_ket_luan(kq, thieu):
    """Ghi trang_thai, day_du và ket_luan (câu cho người đọc) vào kq từ một chỗ. Phiên codex/ đã vắng không bao
    giờ được tính là «đã lưu đủ»: không biết nó có ghi thêm sau bản lưu gần nhất hay không."""
    n = len(kq["codex_vang"])
    kq["trang_thai"] = CHUA_DU if thieu else DU_TRU_CODEX_VANG if n else DU
    kq["day_du"] = kq["trang_thai"] == DU
    kq["ket_luan"] = {
        DU: "Đủ",
        DU_TRU_CODEX_VANG: f"Đủ, trừ {n} phiên Codex không còn trên máy; bản lưu gần nhất vẫn còn, "
                           "phần ghi sau đó (nếu có) thì không biết",
        CHUA_DU: "Chưa đủ: còn phần chờ, báo động hoặc lỗi"}[kq["trang_thai"]]


def _dau_tep(st):
    return st.st_dev, st.st_ino, st.st_size, st.st_mtime_ns, st.st_ctime_ns


def _goi_chua_dau(p, sha_goi, khoa, n, sha):
    """n byte đầu của mục `khoa` có đúng băm không. Đọc gói một lượt, băm cả gói trong cùng lượt đó."""
    h, dung = hashlib.sha256(), False
    try:
        with open(duong_dai(p), "rb") as f:
            with tarfile.open(fileobj=io.BufferedReader(_DocBam(f, h), _KHOI), mode="r|*") as t:
                for m in t:
                    if m.name == khoa:
                        fo, dau, con = t.extractfile(m), hashlib.sha256(), n
                        while con and (k := fo.read(min(_KHOI, con))):
                            dau.update(k)
                            con -= len(k)
                        dung = not con and dau.hexdigest() == sha
            while k := f.read(_KHOI):
                h.update(k)
    except _LOI_GOI:
        return False
    return dung and h.hexdigest() == sha_goi


class Kho:
    """Tập bằng chứng dùng chung. Chỉ gói đã so băm toàn vẹn mới được trừ khỏi nghĩa vụ."""

    def __init__(self, dm, drive, luot=None, nhat_ky=None, lam=None, da_doc=None):
        self.dc = dc = {k: [] for k in BAO_DONG + ("codex_vang",)}
        self.muc, self.lich, self.tot, self.ds = defaultdict(dict), set(), set(), []
        goi, dc["manifest_le"] = cac_goi_tren_drive(drive)
        dc["tep_la"] = tep_la_tren_drive(drive)
        lich_su = dm.cac_goi()
        biet = {r[0]: r[1] for r in lich_su}
        nhap_cu = {r[0] for r in lich_su if not r[4]}  # đời 1 chưa điền tep, lich
        dc.update(goi_danh_muc=len(biet), goi_tren_drive=len(goi))
        co_bang = dm.co_bang("kho")
        if luot is not None:
            with dm.db:
                dm.db.execute("INSERT OR IGNORE INTO kho VALUES(?,?)",
                              (dm.goc, int(not biet and bool(goi or dc["manifest_le"]))))
        if not co_bang or dm._q("SELECT thieu FROM kho WHERE goc=?") != [(0,)]:
            dc["danh_muc_trong"].append("thiếu lịch sử, cần đối chiếu danh mục gốc hoặc bản sao lưu")
        if co_bang:
            dc["ton_cu"] = [x[0] for x in dm._q("SELECT khoa FROM ton WHERE goc=?")]
        mong = set(biet)
        for pm in dc["manifest_le"]:
            try:
                ten = json.loads(Path(duong_dai(pm)).read_bytes())["goi"]
                if isinstance(ten, str) and MAU_GOI.fullmatch(ten):
                    mong.add(ten)
            except _LOI_GOI:
                pass
        for ten, (p, pm) in goi.items():
            # Chỉ dùng lại băm của chính lượt chép đang giữ khóa. Luôn duyệt lại
            # tên, manifest và đọc gói mới, gói đổi hoặc chưa xác minh được.
            try:
                dau = _dau_tep(os.stat(duong_dai(p)))
            except OSError:
                dau = None
            kg = None
            if luot is None and da_doc and ten in da_doc:
                truoc, da_kiem = da_doc[ten]
                if dau and dau == truoc and da_kiem.sha == biet.get(ten):
                    kg = da_kiem
            if kg is None:
                kg = xac_minh(p, biet.get(ten))
            m = kg.manifest
            if not kg.loi and not kg.sha.startswith(MAU_GOI.fullmatch(ten)[2]):
                kg.loi = "băm lệch tên gói"
                m = None  # nội dung không phải gói mang tên này: không dựng lại, không khôi phục từ nó
            if m:
                self.ds.append((ten, p, biet.get(ten) or kg.sha, m))
                mong.update(m.get("goi_truoc", ()))  # chỉ bản cũ
                if m.get("luc_ns", 0) > time.time_ns() + 300 * 10**9:
                    dc["luc_tuong_lai"].append(ten)
            if kg.loi:
                dc["goi_hong"].append(f"{ten}: {kg.loi}")
                if luot is not None and ten not in biet:
                    luot["goi_la_hong"].append(dc["goi_hong"][-1])
                continue
            # Windows có thể cho ctime khác nhau giữa fstat và stat sau đổi tên.
            if da_doc is not None and luot is not None and dau and dau[:4] == _dau_tep(kg.st)[:4]:
                da_doc[ten] = (dau, kg)
            if ten in nhap_cu and luot is not None:
                dm.ghi_goi((ten, kg.sha, kg.size, kg.st.st_mtime_ns), m, moi_dong=False)
            if ten not in biet:
                if luot is None:
                    dc["goi_chua_nhan"].append(ten)
                else:
                    dm.ghi_goi((ten, kg.sha, kg.size, kg.st.st_mtime_ns), m, moi_dong=False)
                    luot["goi_nhan_lai"].append(ten)
            self.them(ten, m)
            ngoai = dict(m, goi=ten, sha256=kg.sha, size=kg.size)
            try:
                if not pm and luot is not None:
                    pm = os.path.join(os.path.dirname(p), ten_manifest(ten))
                    _ghi_manifest(ngoai, pm, nhat_ky, lam)
                    luot["manifest_tao_lai"].append(ten)
                if not pm or json.loads(Path(duong_dai(pm)).read_bytes()) != ngoai:
                    dc["manifest_loi"].append(ten)
            except _LOI_GOI as e:
                dc["manifest_loi"].append(f"{ten}: {e}")
        self.ds.sort(key=lambda x: (x[3].get("luc_ns", 0), x[0]))
        dc["goi_thieu"] = sorted(mong - goi.keys())

    def them(self, ten, m):
        self.tot.add(ten)
        self.lich.update(m.get("lich", ()))
        for x in m["tep"]:
            self.muc[x["khoa"]][x["size"], x["sha256"]] = m.get("luc_ns", 0)

    def chua_dau(self, khoa, n, sha):
        """Có bản nào của `khoa` trong gói tốt mà n byte đầu đúng băm `sha` không, chỉ xét byte nằm trong gói."""
        return (n, sha) in self.muc[khoa] or any(
            _goi_chua_dau(p, sha_goi, khoa, n, sha) for ten, p, sha_goi, m in reversed(self.ds)
            if ten in self.tot and any(x["khoa"] == khoa and x["size"] > n for x in m["tep"]))

    def doi_chieu(self, dm, nguon, hoan=None):
        """So nguồn trên máy và các gói tốt với DẤU ĐÃ THẤY của từng khóa: (n, sha256) trong bảng thay, là đoạn đầu dài
        nhất từng đọc ổn định. Nguồn phải còn chứa đúng đoạn đầu ấy, không thì nguon_lech; nguồn vắng thì gói tốt phải
        có đúng dấu ấy, không thì là mất.

        hoan: {khóa: (cỡ, băm)} bản lượt chép NÀY hoãn đưa lên; None khi không nằm trong lượt chép. Trong lượt chép,
        phần dài thêm của khóa đã có bản giữ chắc (gói tốt hay bản hoãn), hoặc tệp sinh sau lúc chụp, vào cho_luot_sau
        {khóa: số byte đã giữ chắc}: không báo động nhưng chưa đủ. dau_moi {khóa: dấu} để người gọi ghi_da_thay."""
        dc, thay = self.dc, dm.thay()
        chep, hoan = hoan is not None, hoan or {}
        dc["cho_luot_sau"], dc["dau_moi"] = {}, {}
        if dm.lich() - self.lich:
            dc["lich_thieu"].append("còn lịch chưa có trong gói tốt")
        con = set()
        # Chỉ các bản đã ghi nhận là cụt lúc chép (giải nén mọi .zst mỗi lượt quá tốn).
        cut = set(dm._q("SELECT khoa,n,sha FROM nen_cut WHERE goc=?")) if dm.co_bang("nen_cut") else set()
        for k, p, _ in chi_muc.liet_ke(nguon, loi=dc["loi_duyet"]):
            con.add(k)
            try:
                c = thay.get(k)
                # Băm cả tệp và băm đoạn đầu lấy từ một lần đọc: tệp có thể bị thay giữa hai lần.
                moc = c[2] if c and c[3] else 0
                sha, n, _, dau = _bam_neu_yen(p, moc) if chep else bam_on_dinh(p, moc)
                if sha is None:  # đang đổi: không có bằng chứng gì mới, chỉ xem đoạn đầu đã thấy còn không
                    n = os.stat(duong_dai(p)).st_size
                    dau = c[3] if c and c[3] and _dau_trung(p, c[2], c[3]) else None
                lech = c and (n < c[0] or (c[3] is not None and dau != c[3]))
                if lech:
                    dc["nguon_lech"].append(k)
                    if not chep:  # chỉ xac_nhan_mat dùng
                        dc["dau_moi"][k] = n, sha
                if (k, n, sha) in cut:
                    dc["nen_cut"].append(k)
                if (n, sha) in self.muc[k]:
                    continue
                if chep and not lech and (self.muc[k] or k in hoan if c else not chi_muc._ten_loi_utf8(k)):
                    dc["cho_luot_sau"][k] = max(x[0] for x in [*self.muc[k], hoan.get(k, (0,))])
                    if sha:
                        dc["dau_moi"][k] = n, sha
                else:
                    dc["chua_luu" if self.muc[k] else "chua_co_ban"].append(k)
            except OSError as e:
                dc["loi_duyet"].append(f"{k}: {e}")
        da_nhan = set(dm._q("SELECT khoa,sha FROM xac_nhan WHERE goc=? AND loai='vang'")) \
            if dm.co_bang("xac_nhan") else set()
        con_codex = any(k.startswith("codex/") for k in con)  # mất cả gốc thì không phải ứng dụng tự dọn
        for k in sorted(thay.keys() - con):
            size, _, n, sha, _ = thay[k]
            du = (n, sha) in self.muc[k] and size <= n  # size > n chỉ có ở danh mục cũ: thấy cỡ mà chưa đọc
            la_codex, lt = k.startswith("codex/"), "codex-luu-tru/" + k.rsplit("/", 1)[-1]
            if la_codex and sha and size <= n and self.chua_dau(lt, n, sha):
                continue  # đã chuyển sang thư mục lưu trữ, và bản đó nằm trọn trong gói tốt
            if not du:
                dc["mat_duoi_dang_ghi" if self.muc[k] else "mat_chua_luu"].append(k)
            if nguon and (k, sha) not in da_nhan:
                rieng = (la_codex and con_codex and (n, sha) in self.muc[k]
                         and (k, n, sha) not in cut)
                dc["codex_vang" if rieng else "nguon_vang"].append(k)
        if dm.co_bang("cho"):
            # Tệp chờ không còn hàng nào trỏ tới (mọi gốc): lượt chép chỉ thu hồi khi danh mục đáng tin.
            giu = {ten for ten, in dm.db.execute("SELECT ten FROM cho")}
            if os.path.isdir(duong_dai(dm.lam)):
                dc["cho_mo_coi"] = sorted(t for t in os.listdir(duong_dai(dm.lam))
                                          if re.fullmatch(r"cho-[0-9a-f]{32}", t) and t not in giu)
            for k, n, sha, ten, *_ in dm.cho():
                p = dm.lam / ten
                if (n, sha) not in self.muc[k] and not (k in con and hoan.get(k) == (n, sha) and
                                                        os.path.isfile(duong_dai(p)) and _dau_trung(p, n, sha)):
                    dc["cho"].append(k)
        dat_ket_luan(dc, any(dc[k] for k in BAO_DONG + ("cho_luot_sau",)))
        return dc


def ghi_da_thay(drive, lam_viec, dau):
    """Nâng dấu đã thấy ({khóa: (cỡ, băm)}) cho phần lượt này đọc ổn định mà chưa chụp. doi_chieu đã kiểm nguồn còn
    chứa dấu cũ, nên dấu mới luôn dài hơn và bao dấu cũ."""
    with closing(DanhMuc(Path(lam_viec) / TEN_DANH_MUC, drive)) as dm, dm.db:
        _ghi_dau(dm, dau)


def _ghi_dau(dm, dau):
    dm.db.executemany("INSERT OR REPLACE INTO thay VALUES(?,?,?,0,?,?,?)",
                      [(dm.goc, k, n, n, sha, time.time_ns()) for k, (n, sha) in dau.items()])


def xac_nhan_mat(nguon, drive, lam_viec, khoa, nguoi, ly_do):
    """Người dùng chấp nhận mất phần chưa lưu của ĐÚNG MỘT khóa: chuyển dấu đã thấy của nó sang nhật ký xac_nhan. Nguồn
    còn thì trong cùng giao dịch nội dung đang có (đọc ổn định) thành dấu mới, nên mất tiếp là báo; chỉ xóa dấu khi
    nguồn vắng thật. Trong hai khóa của dong-bo."""
    if not nguoi.strip() or not ly_do.strip() or not (Path(lam_viec) / TEN_DANH_MUC).is_file():
        raise ValueError("Cần tên người xác nhận, lý do và danh mục")
    with closing(DanhMuc(Path(lam_viec) / TEN_DANH_MUC, drive)) as dm, dm.db:
        dc = Kho(dm, drive).doi_chieu(dm, nguon)
        if any(dc[t] for t in ("danh_muc_trong", "loi_duyet", "goi_thieu", "goi_hong", "goi_chua_nhan", "manifest_le")):
            raise ValueError("Chưa đọc đủ nguồn, gói hay danh mục: xử lý báo động đó trước")
        if khoa in dc["cho"] and khoa not in dc["dau_moi"]:
            raise ValueError("Khóa còn bản chờ: chạy --chep trước")
        if khoa not in dc["mat_chua_luu"] + dc["mat_duoi_dang_ghi"] + dc["nguon_lech"]:
            raise ValueError("Khóa này không nằm trong báo động mất hay lệch phần đã thấy")
        size, _, n, sha, _ = dm.thay()[khoa]
        dm.db.execute("INSERT INTO xac_nhan VALUES(?,?,'mat',?,?,?)", (
            dm.goc, time.time_ns(), khoa, f"{n or size}:{sha}",
            json.dumps({"nguoi": nguoi, "ly_do": ly_do}, ensure_ascii=False)))
        if khoa in dc["dau_moi"]:
            _ghi_dau(dm, {khoa: dc["dau_moi"][khoa]})
            return
        nhan, _, rel = khoa.partition("/")
        goc = next(str(g) for x, g, _ in nguon if x == nhan)
        if not os.path.isdir(duong_dai(goc)) or os.path.lexists(duong_dai(os.path.join(goc, rel))):
            raise ValueError("Chưa chứng minh được nguồn vắng: không thấy thư mục nguồn, hoặc tệp vừa hiện lại")
        dm.db.execute("DELETE FROM thay WHERE goc=? AND khoa=?", (dm.goc, khoa))


def xac_nhan(nguon, drive, lam_viec, khoa, ly_do):
    """Trong hai khóa của dong-bo. khoa=None khi chủ kho đã đối chiếu lịch sử độc lập."""
    if not ly_do.strip() or not (Path(lam_viec) / TEN_DANH_MUC).is_file():
        raise ValueError("Cần lý do và danh mục đã nhận gói")
    with closing(DanhMuc(Path(lam_viec) / TEN_DANH_MUC, drive)) as dm, dm.db:
        kho = Kho(dm, drive)
        dc = kho.doi_chieu(dm, nguon)
        if any(dc[t] for t in BAO_DONG if t not in ("danh_muc_trong", "nguon_vang")):
            raise ValueError("Còn báo động khác, chưa thể xác nhận")
        if khoa is None:
            if not kho.tot or dm._q("SELECT thieu FROM kho WHERE goc=?") != [(1,)]:
                raise ValueError("Cần kho có gói đã kiểm và đang thiếu lịch sử")
            dm.db.execute("UPDATE kho SET thieu=0 WHERE goc=?", (dm.goc,))
            loai, sha = "lich_su", json.dumps(sorted(kho.tot))
        else:
            if khoa not in dc["nguon_vang"] + dc["codex_vang"] or dc["danh_muc_trong"]:
                raise ValueError("Cần nguồn đang vắng và danh mục đáng tin")
            loai, sha = "vang", dm.thay()[khoa][3]
        dm.db.execute("INSERT INTO xac_nhan VALUES(?,?,?,?,?,?)",
                      (dm.goc, time.time_ns(), loai, khoa, sha, ly_do))


def _doc_kho(drive, lam_viec, nguon=(), hoan=None, da_doc=None):
    with closing(DanhMuc(os.path.join(str(lam_viec), TEN_DANH_MUC) if lam_viec else None,
                        drive, chi_doc=True)) as dm:
        kho = Kho(dm, drive, da_doc=da_doc)
        kho.doi_chieu(dm, nguon, hoan)
        return kho


def kiem(nguon, drive, lam_viec, hoan=None, da_doc=None):
    dc = _doc_kho(drive, lam_viec, nguon, hoan, da_doc).dc
    dc["tep_tam_tren_drive"] = [os.path.join(d, t) for d, _, ts in os.walk(duong_dai(drive)) for t in ts
                                if TEN_TAM.fullmatch(t)]
    dc.update(ban_cu_tren_drive(drive))
    return dc


def ban_cu_tren_drive(drive):
    """Bản `.n-*` (đoạn nối) và `.v-*` của các thiết kế trước còn trong hoi-thoai (không dùng, không xóa)."""
    ra = {"doan_noi_cu": 0, "doan_noi_cu_byte": 0, "ban_v_cu": 0, "ban_v_cu_byte": 0, "thu_muc_ban_cu": []}
    thu_muc = set()
    for d, _, ts in os.walk(duong_dai(os.path.join(str(drive), "hoi-thoai"))):
        for t in ts:
            loai = "doan_noi_cu" if DOAN_NOI_CU.search(t) else "ban_v_cu" if ".v-" in t and BAN_LUU.search(t) else None
            if loai:
                ra[loai] += 1
                ra[loai + "_byte"] += os.path.getsize(os.path.join(d, t))
                thu_muc.add(d)
    ra["thu_muc_ban_cu"] = sorted(thu_muc)
    return ra


# ---------------------------------------------------------------- khôi phục
def khoi_phuc(drive, mau, ra, ten_goi=None, lam_viec=None, nguon=()):
    """Lấy một phiên ra tệp MỚI `ra` (có rồi thì từ chối) từ gói mới nhất còn tốt chứa nó. Gói đọc không khớp
    manifest trong (hay sha256 danh mục) thì lùi về gói cũ hơn, có ghi rõ. Lỗi ĐẦU RA (tạo/ghi/đổi tên) thì dừng
    ngay, mã 1, không lùi. Ghi ra tệp tạm cạnh `ra`, cả gói khớp mới đổi tên KHÔNG đè. Trả (mã ra, thông báo)."""
    if os.path.lexists(duong_dai(ra)):
        raise FileExistsError(f"{ra} đã có: không đè")
    if lam_viec and _thuc(ra).startswith(_thuc(os.path.join(str(lam_viec), "lam")) + os.sep):
        return 2, f"từ chối ghi {ra}: thư mục làm tạm của công cụ được dọn tự động"
    kho = _doc_kho(drive, lam_viec, nguon)
    ds = [x for x in reversed(kho.ds) if not ten_goi or x[0] == ten_goi]
    loi_goi = kho.dc["goi_hong"]
    tat_ca = {x["khoa"] for _, _, _, m in ds for x in m["tep"]}
    khop = [mau] if mau in tat_ca else sorted(k for k in tat_ca if mau in k)
    lui = [f"{k}: {len(kho.dc[k])}" for k in BAO_DONG if kho.dc[k]]
    if not khop and (loi_goi or kho.dc["goi_thieu"] or kho.dc["manifest_le"]):  # có gói đọc không được: có thể chính nó chứa tệp cần lấy
        return 1, f"không thấy «{mau}» trong gói đọc được; {'; '.join(lui)}"
    if len(khop) != 1:
        return 2, (f"{len(khop)} tệp khớp «{mau}»: cần đúng 1" + (": " + ", ".join(khop[:10]) if khop else "")
                   + (f" ({'; '.join(lui)})" if lui else ""))
    khoa = khop[0]
    for ten, p, sha_dm, m in ds:
        x = next((t for t in m["tep"] if t["khoa"] == khoa), None)
        if not x:
            continue
        tam = os.path.join(os.path.dirname(os.path.abspath(ra)), f"{TIEN_TO_TAM}{uuid.uuid4().hex}{DUOI_TAM}")

        def mo(ten_muc, tam=tam):
            if ten_muc != khoa:
                return None
            try:
                return open(duong_dai(tam), "xb")  # 'xb': không bao giờ đè tệp có sẵn
            except OSError as e:
                raise LoiDauRa(e) from e

        try:
            kg = xac_minh(p, sha_dm, mo)
            if kg.muc.get(khoa) != (x["sha256"], x["size"]):
                lui.append(f"{ten}: {kg.loi or 'mục lấy ra lệch manifest'}")
                _xoa_tam(duong_dai(tam))
                continue
            if kg.loi:  # chính mục này đọc trọn và khớp manifest trong: dùng được, nhưng báo phần hỏng
                lui.append(f"{ten} (lấy được mục này nhưng gói có lỗi: {kg.loi})")
            _doi_ten_khong_de(duong_dai(tam), duong_dai(ra))
        except LoiDauRa as e:
            _xoa_tam(duong_dai(tam))
            return 1, f"LỖI ĐẦU RA khi ghi {ra}: {e.__cause__ or e} (gói không có lỗi; không lùi sang gói khác)"
        except OSError as e:  # đổi tên sang `ra` (đích xuất hiện xen vào, thiếu quyền): lỗi đầu ra
            _xoa_tam(duong_dai(tam))
            return 1, f"LỖI ĐẦU RA khi đổi tên thành {ra}: {e}"
        if kho.dc["goi_thieu"]:
            lui.append("có gói đang vắng")
        if khoa in kho.dc["codex_vang"]:
            lui.append("phiên không còn trên máy, phần ghi sau bản lưu gần nhất (nếu có) thì không biết")
        if lui:  # đã ghi ra, nhưng có thể không phải bản mới nhất / gói có lỗi: mã riêng, khác 0
            return 4, (f"đã khôi phục {khoa} ({x['size']} byte, sha256 khớp) từ {ten} ra {ra}; CẢNH BÁO, có thể "
                       f"không phải bản mới nhất: {'; '.join(lui)}")
        return 0, f"đã khôi phục {khoa} ({x['size']} byte, sha256 khớp) từ {ten} ra {ra}"
    return 1, f"không gói nào lấy ra đúng {khoa}: {'; '.join(lui)}"


# ---------------------------------------------------------------- dựng lại chỉ mục
def dung_lai_chi_muc(drive, lam_viec, ra_db, nguon_mau, bao=None, du_phong=None):
    """Dựng chỉ mục MỚI `ra_db` (có rồi thì từ chối) chỉ từ các gói trên Drive (và thư mục hoi-thoai cũ nếu
    `du_phong`). Mỗi gói đọc TUẦN TỰ một lượt vào thư mục xếp riêng, khớp manifest trong mới đưa vào; gói từ
    cũ tới mới; một khóa có sha256 mới thì buộc đọc lại (chỉ mục chỉ THÊM tin nên bản cũ hơn không làm mất tin).
    Trả dict; kq['day_du'] False khi: gói trong danh mục vắng, manifest ngoài không có gói, gói/mục lỗi, hay
    đọc tệp lỗi khi lập chỉ mục (kq['can_thu_lai'] ghi rõ)."""
    if os.path.lexists(duong_dai(ra_db)):
        raise FileExistsError(f"{ra_db} đã có: không đè")
    lam = _thu_muc_lam(lam_viec)
    cha = os.path.dirname(os.path.abspath(ra_db))
    os.makedirs(duong_dai(cha), exist_ok=True)
    if os.stat(duong_dai(cha)).st_dev != os.stat(duong_dai(lam)).st_dev:
        # Đổi tên không đè không đi qua ổ khác: dừng ngay, trước khi đọc cả kho gói.
        raise ValueError(f"{ra_db}: phải cùng ổ với thư mục làm việc {lam_viec}")
    tam = os.path.join(lam, f"dung-lai-{uuid.uuid4().hex}")
    os.makedirs(duong_dai(tam))
    db_tam = duong_dai(os.path.join(tam, "chi-muc.db"))
    db = None
    kq = {"goi": 0, "goi_thieu": [], "manifest_le": [], "goi_loi": [], "loi_doc": [], "tep": 0}
    try:
        kho = _doc_kho(drive, lam_viec, nguon_mau)
        for k in ("goi_thieu", "manifest_le"):
            kq[k] = kho.dc[k]
        kq["goi_loi"] = kho.dc["goi_hong"][:]
        db = chi_muc.mo_db(db_tam)
        nguon_tam = [(nhan, os.path.join(tam, nhan), duoi) for nhan, _, duoi in nguon_mau]
        sha_cuoi, lich = {}, set()
        for ten, p, sha, _ in kho.ds:
            xep = os.path.join(lam, f"xep-{uuid.uuid4().hex}")
            os.makedirs(duong_dai(xep))
            try:
                def mo(khoa, xep=xep):
                    if not _khoa_an_toan(khoa):
                        raise LoiChep(f"khóa lạ trong gói: {khoa}")
                    d = os.path.join(xep, *khoa.split("/"))
                    try:
                        os.makedirs(duong_dai(os.path.dirname(d)), exist_ok=True)
                        return open(duong_dai(d), "xb")
                    except OSError as e:  # lỗi ở thư mục tạm cục bộ: lỗi đầu ra, không phải lỗi gói
                        raise LoiDauRa(e) from e

                kg = xac_minh(p, sha, mo)
                dung = muc_dung(kg)
                if kg.loi:  # gói hỏng một phần: vẫn đưa vào các mục đã đọc trọn và khớp, ghi rõ chưa đủ
                    kq["goi_loi"].append(f"{ten}: {kg.loi} (dùng được {len(dung)} mục)")
                if not dung and not (kg.manifest and not kg.loi):
                    continue
                kq["goi"] += 1
                lich |= set(kg.manifest.get("lich", []))
                for x in dung.values():  # chỉ mục đọc TRỌN và khớp manifest trong
                    k = x["khoa"]
                    dich = os.path.join(tam, *k.split("/"))
                    os.makedirs(duong_dai(os.path.dirname(dich)), exist_ok=True)
                    if os.path.lexists(duong_dai(dich)):
                        _xoa_cuc_bo(dich, lam_viec)
                    os.rename(duong_dai(os.path.join(xep, *k.split("/"))), duong_dai(dich))  # tệp tạm cục bộ
                    os.utime(duong_dai(dich), ns=(x["mtime_ns"], x["mtime_ns"]))  # tệp tạm cục bộ
                    if sha_cuoi.get(k) != x["sha256"]:
                        db.execute("DELETE FROM tep WHERE khoa=?", (k,))  # bản khác nội dung: buộc đọc lại
                    sha_cuoi[k] = x["sha256"]
                    kq["tep"] += 1
            except LoiDauRa as e:
                kq["loi_doc"].append(f"{ten}: lỗi ghi thư mục tạm: {e}")
                continue
            finally:
                _xoa_cuc_bo(xep, lam_viec)
            db.executemany("INSERT OR IGNORE INTO lich VALUES(?)", [(x,) for x in lich])
            r = chi_muc.cap_nhat(db, nguon_tam, lich=sorted(lich), du_phong=du_phong)
            kq["loi_doc"] += r["loi_doc"] + r["loi_duyet"] + r["ban_cut"] + r["ban_hong"]
            if bao:
                bao(f"dựng lại: xong gói {ten}")
        if not kho.ds and du_phong:
            r = chi_muc.cap_nhat(db, nguon_tam, lich=sorted(lich), du_phong=du_phong)
            kq["loi_doc"] += r["loi_doc"] + r["loi_duyet"] + r["ban_cut"] + r["ban_hong"]
        kq.update(chi_muc.thong_ke(db, sorted(lich)))
        db.commit()
        db.close()
        db = None
        # Như gói hỏng một phần: vẫn giữ phần đọc được, day_du=False và can_thu_lai nói rõ phần thiếu.
        # Một tệp cũ hỏng vĩnh viễn không được chặn mãi việc dựng lại chỉ mục.
        os.makedirs(duong_dai(os.path.dirname(os.path.abspath(ra_db))), exist_ok=True)
        _doi_ten_khong_de(db_tam, duong_dai(ra_db))
    finally:
        if db is not None:
            db.close()
        _xoa_cuc_bo(tam, lam_viec)
    kq["can_xu_ly_tay"] = [f"{k}: {x}" for k in XU_LY_TAY for x in kho.dc[k]]
    kq["can_thu_lai"] = [f"{k}: {x}" for k in BAO_DONG if k != "goi_hong" and k not in XU_LY_TAY for x in kho.dc[k]]
    kq["can_thu_lai"] += kq["loi_doc"] + kq["goi_loi"]
    if not kq["goi"]:
        kq["can_thu_lai"].append("không có gói nào đọc được trên Drive (Drive chưa đồng bộ, hay sai thư mục?)")
    kq["codex_vang"] = kho.dc["codex_vang"]
    dat_ket_luan(kq, kq["can_thu_lai"] or kq["can_xu_ly_tay"])
    return kq
