"""Thao tác tệp an toàn dùng chung: trên Drive CHỈ TẠO tệp mới, không bao giờ ghi đè, cắt, đổi tên đè hay xóa
tệp đã có. Ngoại lệ duy nhất: xóa tệp tạm `.bo-nho-tam-<uuid32>.tam` do chính công cụ tạo (_xoa_tam, NhatKyTam).

MÔ HÌNH ĐE DỌA: công cụ cá nhân, MỘT người dùng trên máy riêng; không tính kẻ tấn công cục bộ cố tình đặt liên
kết cứng/mềm hay chiếm thư mục làm việc của công cụ (vẫn có kiểm rẻ, xem kiem_lien_ket). Trong phạm vi: máy tắt
giữa chừng, ghi chen, Drive đồng bộ chậm hay xen vào, chạy hai lượt cùng lúc, hết chỗ ổ.

tao_moi: ghi ra tệp tạm tên ngẫu nhiên mở độc quyền ('xb'), đọc lại so sha256, đổi tên sang tên chính thức bằng
thao tác KHÔNG ghi đè (Windows os.rename; nơi khác os.link), đọc lại tên chính thức so sha256. Tên chính thức đã
có -> FileExistsError, tệp đó giữ nguyên. Phép thử `test_kho_drive.py::test_ma_khong_co_thao_tac_pha` quét mã để
chặn thao tác phá lọt vào.
"""
import hashlib
import json
import os
import re
import stat
import uuid

from chung import duong_dai

_KHOI = 1 << 20
TIEN_TO_TAM = ".bo-nho-tam-"
DUOI_TAM = ".tam"
TEN_TAM = re.compile(r"\.bo-nho-tam-[0-9a-f]{32}\.tam\Z")  # luôn dùng fullmatch
TEN_NHAT_KY = "tam-drive.txt"


class LoiChep(OSError):
    """Kiểm băm không khớp, hay không tạo được tệp mới: không có tệp nào đã có bị đụng."""


class LoiDoiTen(OSError):
    """Hệ thống tệp đích ghi đè khi đổi tên: không được chép lên đó."""


class LoiLienKet(OSError):
    """Tệp cục bộ của công cụ là liên kết mềm/điểm nối hoặc có nhiều liên kết cứng: từ chối ghi."""


# ---------------------------------------------------------------- thao tác tệp được phép
def _bam_tep(p):
    """(sha256 hex, số byte) của tệp, đọc theo khối."""
    h, n = hashlib.sha256(), 0
    with open(duong_dai(p), "rb") as f:
        while khoi := f.read(_KHOI):
            h.update(khoi)
            n += len(khoi)
    return h.hexdigest(), n


def _doi_ten_khong_de(tam, dich):
    """Đổi tên; đích đã có -> FileExistsError, đích giữ nguyên."""
    if os.name == "nt":
        os.rename(tam, dich)  # MoveFileEx không có REPLACE_EXISTING: không bao giờ ghi đè
    else:
        os.link(tam, dich)  # POSIX rename ghi đè, link thì không
        os.unlink(tam)


def _xoa_tam(p):
    """Chỉ xóa được tệp tạm mang tên do mình sinh ra."""
    if not TEN_TAM.fullmatch(os.path.basename(str(p))):
        raise ValueError(f"từ chối xóa {p}: không phải tệp tạm của bộ nhớ")
    try:
        os.remove(p)
    except FileNotFoundError:
        pass


def _thuc(p):
    return os.path.normcase(os.path.realpath(str(p))).rstrip(os.sep)


def _nam_duoi(con, cha):
    return con == cha or con.startswith(cha + os.sep)


def kiem_tach_roi(drive, lam_viec, goc_drive=None):
    """Lỗi (chuỗi) nếu thư mục làm việc nằm trong Drive (hay trong gốc Drive `goc_drive`, ví dụ «My Drive»)
    hoặc Drive nằm trong thư mục làm việc: mọi thao tác ghi/đổi tên/xóa cục bộ (chỉ mục, sổ, trang-thai.json)
    khi đó sẽ đụng tệp trên Drive."""
    a, b = _thuc(drive), _thuc(lam_viec)
    goc = _thuc(goc_drive) if goc_drive is not None else None
    if goc is not None and (goc == os.path.splitdrive(goc)[0] or os.path.dirname(goc + os.sep) == goc + os.sep):
        goc = None  # Drive nằm ngay dưới gốc ổ: không coi cả ổ là Drive
    if _nam_duoi(b, a) or _nam_duoi(a, b) or (goc is not None and _nam_duoi(b, goc)):
        return f"thư mục làm việc {lam_viec} và Drive {drive} lồng nhau: từ chối chạy"
    return None


def trong_lam_viec(p, lam_viec, drive, settings=None):
    """Kiểm lúc chạy trước mỗi lần ghi cục bộ: `p` phải nằm dưới lam_viec, không dưới Drive, không phải
    settings.json. Sai thì ném ValueError. Trả p."""
    t = _thuc(p)
    if not _nam_duoi(t, _thuc(lam_viec)) or _nam_duoi(t, _thuc(drive)) or (
            settings is not None and t == _thuc(settings)):
        raise ValueError(f"từ chối ghi {p}: không nằm riêng trong thư mục làm việc")
    try:
        if os.stat(p).st_nlink > 1:  # liên kết cứng: ghi vào sẽ cắt tệp ở nơi khác
            raise ValueError(f"từ chối ghi {p}: là liên kết cứng")
    except FileNotFoundError:
        pass
    return p


def kiem_lien_ket(p):
    """Kiểm rẻ trước khi ghi một tệp cục bộ của công cụ (ngoài mô hình đe dọa, xem đầu tệp): từ chối liên kết
    mềm, điểm nối (reparse point) và tệp có nhiều liên kết cứng. Chưa có tệp thì thôi."""
    try:
        st = os.lstat(p)
    except FileNotFoundError:
        return
    if stat.S_ISLNK(st.st_mode) or getattr(st, "st_file_attributes", 0) & stat.FILE_ATTRIBUTE_REPARSE_POINT \
            or st.st_nlink > 1:
        raise LoiLienKet(f"từ chối ghi {p}: là liên kết (mềm, điểm nối hoặc nhiều liên kết cứng)")


class NhatKyTam:
    """Nhật ký tệp tạm trên Drive, ở ổ làm việc. Mỗi dòng một JSON: {"tam", "n", "bam"} ghi ngay sau khi tạo
    tệp tạm (trước khi ghi nội dung), {"xong": tên} ghi ngay sau khi đổi tên thành công hoặc đã tự dọn."""

    def __init__(self, lam_viec):
        self.p = os.path.join(str(lam_viec), TEN_NHAT_KY)

    def _ghi(self, muc):
        kiem_lien_ket(self.p)
        with open(self.p, "a", encoding="utf-8") as f:  # tệp cục bộ, không ở Drive
            if os.fstat(f.fileno()).st_nlink > 1:  # liên kết cứng tạo xen giữa lúc kiểm và lúc mở
                raise LoiLienKet(f"từ chối ghi {self.p}: có nhiều liên kết cứng")
            f.write(json.dumps(muc, ensure_ascii=False) + "\n")
            f.flush()
            os.fsync(f.fileno())

    def them(self, tam, n, bam):
        self._ghi({"tam": str(tam), "n": n, "bam": bam})

    def xong(self, tam):
        self._ghi({"xong": str(tam)})

    def don(self):
        """Xóa tệp tạm sót của các lượt trước: chỉ tệp chưa «xong», đúng mẫu tên, khớp CẢ số byte lẫn sha256
        đã ghi. Không khớp (ngắt giữa lúc ghi, hay tên bị dùng lại) thì để nguyên, báo, thôi theo dõi. Nhật ký
        chỉ được GHI NỐI («xong»), không viết lại; tệp chưa xóa được (đang bị khóa) còn trong nhật ký cho lượt
        sau; không còn mục nào chờ thì bỏ nhật ký. Trả (số đã xóa, [lỗi], [cảnh báo])."""
        kiem_lien_ket(self.p)
        try:
            with open(self.p, "rb") as f:  # đọc BYTE: dòng bị cắt giữa một ký tự UTF-8 không làm hỏng cả tệp
                dong = f.read().split(b"\n")
        except FileNotFoundError:
            return 0, [], []
        muc, xong, canh_bao = {}, set(), []
        for d in dong:
            if not d.strip():
                continue
            try:
                o = json.loads(d.decode("utf-8"))
            except (ValueError, UnicodeDecodeError):  # dòng hỏng (ngắt giữa lúc ghi): bỏ qua dòng đó
                o = None
            if not isinstance(o, dict) or not isinstance(o.get("xong", o.get("tam")), str):
                # dòng cũ chỉ có tên, hay dòng hỏng: không kiểm được băm, không xóa gì theo nó
                canh_bao.append(f"nhật ký tệp tạm: dòng không kiểm được, bỏ qua: {d[:120]!r}")
            elif "xong" in o:
                xong.add(o["xong"])
            elif "tam" in o:
                muc[o["tam"]] = o
        so, con, loi = 0, [], []
        for tam, o in muc.items():
            if tam in xong or not TEN_TAM.fullmatch(os.path.basename(tam)):
                continue
            try:
                if not os.path.exists(tam):
                    continue
                khop = os.stat(tam).st_size == o.get("n") and _bam_tep(tam) == (o.get("bam"), o.get("n"))
                if not khop:
                    canh_bao.append(f"tệp tạm {tam} không khớp số byte/băm đã ghi: để nguyên")
                    self.xong(tam)  # thôi theo dõi, không bao giờ xóa
                    continue
                _xoa_tam(tam)
                self.xong(tam)
                so += 1
            except OSError as e:
                con.append(o)
                loi.append(f"chưa dọn được tệp tạm {tam}: {e}")
        # chỉ GHI NỐI (không viết lại: ngắt giữa chừng không làm mất mục nào); xong hết thì bỏ nhật ký
        if not con:
            os.remove(self.p)  # nhật ký cục bộ
        return so, loi, canh_bao


def tao_moi(nguon_chup, bam, n, dich, nhat_ky=None):
    """Tạo tệp `dich` mới có đúng nội dung bản chụp (n byte, sha256 `bam`). Trả stat
    của đích lấy từ chính lần đọc lại kiểm băm. Đích đã có -> FileExistsError (không đụng nó)."""
    thu_muc = os.path.dirname(str(dich))
    os.makedirs(duong_dai(thu_muc), exist_ok=True)
    for _ in range(5):
        tam = duong_dai(os.path.join(thu_muc, f"{TIEN_TO_TAM}{uuid.uuid4().hex}{DUOI_TAM}"))
        try:
            ra = open(tam, "xb")  # độc quyền: tên đã có (kể cả liên kết cứng cài sẵn) thì báo lỗi
        except FileExistsError:
            continue  # trùng uuid hoặc tên bị chiếm: tên khác, không đụng tệp đang có
        if nhat_ky:  # chỉ ghi tên tệp CHÍNH MÌNH vừa tạo, kèm nội dung sẽ có
            try:
                nhat_ky.them(tam, n, bam)
            except BaseException:
                ra.close()
                _xoa_tam(tam)
                raise
        break
    else:
        raise LoiChep("không tạo được tệp tạm mới")
    da_doi = False
    try:
        with ra, open(nguon_chup, "rb") as vao:
            while khoi := vao.read(_KHOI):
                ra.write(khoi)
            ra.flush()
            os.fsync(ra.fileno())
        if _bam_tep(tam) != (bam, n):
            raise LoiChep(f"tệp tạm sai băm trước khi đổi tên ({os.path.basename(dich)})")
        _doi_ten_khong_de(tam, duong_dai(dich))
        da_doi = True
    finally:
        if not da_doi:
            _xoa_tam(tam)  # tệp tạm chính lượt này vừa tạo
        if nhat_ky:  # tên tạm đã được đổi hoặc đã dọn: lượt sau không bao giờ đụng tên này nữa
            nhat_ky.xong(tam)
    bam2, n2, st = bam_on_dinh(dich)
    if (bam2, n2) != (bam, n):
        raise LoiChep(f"{dich}: đọc lại sau khi đổi tên sai băm (tệp mới tạo, giữ nguyên để xem)")
    return st


def kiem_doi_ten(thu_muc, nhat_ky=None):
    """Thử trên chính thư mục đích: đổi tên vào tên đã có phải báo lỗi và giữ nguyên tệp đã có."""
    os.makedirs(duong_dai(thu_muc), exist_ok=True)
    a = duong_dai(os.path.join(str(thu_muc), f"{TIEN_TO_TAM}{uuid.uuid4().hex}{DUOI_TAM}"))
    b = duong_dai(os.path.join(str(thu_muc), f"{TIEN_TO_TAM}{uuid.uuid4().hex}{DUOI_TAM}"))
    tao = []
    try:
        for p, x in ((a, b"a"), (b, b"b")):
            with open(p, "xb") as f:
                tao.append(p)
                if nhat_ky:
                    nhat_ky.them(p, len(x), hashlib.sha256(x).hexdigest())
                f.write(x)
        try:
            _doi_ten_khong_de(a, b)
        except FileExistsError:
            with open(b, "rb") as f:
                if f.read() == b"b":
                    return
        raise LoiDoiTen(f"{thu_muc}: đổi tên ghi đè tệp đã có, dừng chép")
    finally:
        for p in tao:  # chỉ tệp lượt này đã tạo
            _xoa_tam(p)
            if nhat_ky:
                nhat_ky.xong(p)


class DangDoi(OSError):
    """Tệp đổi (cỡ hay mtime) ngay trong lúc đang đọc để băm: băm đó không gắn được với trạng thái nào."""


def bam_on_dinh(p, moc=None):
    """(sha256, số byte, stat) của tệp p. stat lấy từ CHÍNH tay cầm đã đọc, trước và sau khi đọc phải y nhau
    (cỡ, mtime_ns) và số byte đọc được phải đúng cỡ; không thì ném DangDoi. Sổ chỉ được ghi băm kèm stat này,
    không kèm một lần os.stat khác (tệp có thể bị thay giữa hai lần).
    moc: trả thêm sha256 của `moc` byte đầu, tính trong CÙNG lần đọc (None nếu tệp ngắn hơn)."""
    h, n, dau = hashlib.sha256(), 0, hashlib.sha256().hexdigest() if moc == 0 else None
    with open(duong_dai(p), "rb") as f:
        truoc = os.fstat(f.fileno())
        while k := f.read(_KHOI):
            if moc and n < moc <= n + len(k):
                h_dau = h.copy()
                h_dau.update(k[:moc - n])
                dau = h_dau.hexdigest()
            h.update(k)
            n += len(k)
        sau = os.fstat(f.fileno())
    if (truoc.st_size, truoc.st_mtime_ns) != (sau.st_size, sau.st_mtime_ns) or n != truoc.st_size:
        raise DangDoi(f"{p}: đổi trong lúc đọc")
    return (h.hexdigest(), n, truoc) if moc is None else (h.hexdigest(), n, truoc, dau)


def khoa_mot_ban(duong_dan):
    """Trả tệp đang giữ khóa, hoặc None nếu bản khác đang chạy. Tiến trình chết là nhả khóa."""
    os.makedirs(os.path.dirname(str(duong_dan)), exist_ok=True)
    f = open(duong_dan, "a+")
    try:
        if os.name == "nt":
            import msvcrt
            f.seek(0)
            msvcrt.locking(f.fileno(), msvcrt.LK_NBLCK, 1)
        else:
            import fcntl
            fcntl.flock(f, fcntl.LOCK_EX | fcntl.LOCK_NB)
    except OSError:
        f.close()
        return None
    return f
