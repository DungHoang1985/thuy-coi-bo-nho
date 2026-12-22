"""Chỉ mục SQLite FTS5 của riêng lời anh, quét tăng dần theo kích thước + mtime.

Một phiên (khóa 'nhãn/đường/dẫn.jsonl') có nhiều bản lưu, MỖI BẢN LÀ MỘT TỆP ĐẦY ĐỦ: tệp trên máy, bản chính
trên Drive và các bản lưu thêm `.v-*` (cùng `.cu-*` của thiết kế trước). Đoạn nối `.n-*` của thiết kế lần 3
không phải bản đầy đủ: bỏ qua. Lời anh của phiên là HỢP mọi bản, khử trùng theo ĐỊNH DANH
bản ghi (uuid của Claude, id tin của Codex; thiếu thì phiên + thời điểm + vai + băm chữ), không theo độ dài
tệp. Chỉ mục chỉ THÊM tin: bản mới/đổi được đọc và chèn bổ sung; tin của phiên chỉ bị xóa khi lập lại theo
luật lọc mới, và khi đó đọc lại ĐỦ mọi bản (bản Drive đã biết mà vắng thì hoãn lập lại, chỉ thêm).
"""
import collections
import hashlib
import io
import json
import os
import re
import sqlite3
import time
from pathlib import Path

from chung import BAN_LUU, chuan_utc, duong_dai, tach_tu
from loc import (PHIEN_BAN_LUAT, bang_chung_nguoi, chu_tho_claude, dau_may, la_loi_giao_worker, loc_claude, loi_orca,
                 loc_codex, mo_phien_api_cli)

_SO_DO = """
CREATE TABLE IF NOT EXISTS tep(khoa TEXT PRIMARY KEY, size INTEGER, mtime_ns INTEGER, luat INTEGER);
CREATE TABLE IF NOT EXISTS phien(khoa TEXT PRIMARY KEY, ma TEXT, du_an TEXT, bat_dau TEXT, ket_thuc TEXT);
CREATE TABLE IF NOT EXISTS tin(id INTEGER PRIMARY KEY, uuid TEXT UNIQUE, khoa TEXT, ts TEXT, goc TEXT, kd TEXT,
    nguon TEXT DEFAULT '');
CREATE INDEX IF NOT EXISTS tin_khoa ON tin(khoa);
CREATE INDEX IF NOT EXISTS tin_ts ON tin(ts);
CREATE VIRTUAL TABLE IF NOT EXISTS tim USING fts5(kd, content='tin', content_rowid='id',
    tokenize='unicode61 remove_diacritics 0');
CREATE TRIGGER IF NOT EXISTS tin_them AFTER INSERT ON tin BEGIN
    INSERT INTO tim(rowid, kd) VALUES (new.id, new.kd); END;
CREATE TRIGGER IF NOT EXISTS tin_xoa AFTER DELETE ON tin BEGIN
    INSERT INTO tim(tim, rowid, kd) VALUES ('delete', old.id, old.kd); END;
CREATE TABLE IF NOT EXISTS lich(prompt TEXT PRIMARY KEY);
CREATE TABLE IF NOT EXISTS bi_danh(phu TEXT PRIMARY KEY, chinh TEXT);
"""
NGUOI = "nguoi"  # tin có bằng chứng người gõ ngoài chữ (xem loc.bang_chung_nguoi)


DINH_DANH = 2  # cách đặt định danh tin; đổi thì chỉ mục cũ không gộp được với tin mới


def mo_db(duong_dan):
    """Mở chỉ mục làm việc (ổ D). Chỉ mục có cách đặt định danh cũ thì cất sang bên (không xóa), dựng mới.
    Bảng `lich` (prompt lịch Orca đã nhớ, kể cả lịch đã xóa khỏi Orca) không dựng lại được từ hội thoại:
    lần mở nào cũng nhận lại lịch từ mọi chỉ mục đã cất bên cạnh (ngắt giữa lúc cất và lúc dựng vẫn không mất)."""
    os.makedirs(os.path.dirname(str(duong_dan)), exist_ok=True)
    db = sqlite3.connect(str(duong_dan))
    cot = {r[1] for r in db.execute("PRAGMA table_info(tin)")}
    if cot:
        db.execute("CREATE TABLE IF NOT EXISTS cai_dat(ten TEXT PRIMARY KEY, gia_tri INTEGER)")
        r = db.execute("SELECT gia_tri FROM cai_dat WHERE ten='dinh_danh'").fetchone()
        if not r or r[0] != DINH_DANH:
            db.close()
            cat = f"{duong_dan}.dinh-danh-cu-{int(time.time())}"
            os.rename(str(duong_dan), cat)  # chỉ mục cục bộ; không ghi đè tên đã có
            for duoi in ("-journal", "-wal", "-shm"):  # nhật ký SQLite đi theo tệp của nó
                if os.path.exists(f"{duong_dan}{duoi}"):
                    os.rename(f"{duong_dan}{duoi}", f"{cat}{duoi}")
            db = sqlite3.connect(str(duong_dan))
    db.executescript(_SO_DO)
    db.execute("CREATE TABLE IF NOT EXISTS cai_dat(ten TEXT PRIMARY KEY, gia_tri INTEGER)")
    db.execute("INSERT OR REPLACE INTO cai_dat VALUES('dinh_danh', ?)", (DINH_DANH,))
    _nhan_lich_cu(db, duong_dan)
    db.commit()
    return db


def _nhan_lich_cu(db, duong_dan):
    """Chép (chỉ thêm) bảng lịch từ các chỉ mục cũ đã cất `<chỉ mục>.dinh-danh-cu-<giây>`, mở chỉ đọc."""
    thu_muc, ten = os.path.split(os.path.abspath(str(duong_dan)))
    for t in sorted(os.listdir(thu_muc)):
        if not re.fullmatch(re.escape(ten) + r"\.dinh-danh-cu-\d+", t):
            continue
        try:
            cu = sqlite3.connect(f"{Path(thu_muc, t).as_uri()}?mode=ro", uri=True)
            try:
                if cu.execute("SELECT 1 FROM sqlite_master WHERE name='lich'").fetchone():
                    db.executemany("INSERT OR IGNORE INTO lich VALUES(?)", cu.execute("SELECT prompt FROM lich"))
            finally:
                cu.close()
        except sqlite3.Error:
            pass  # chỉ mục cũ hỏng: bỏ qua, không chặn


try:
    from compression import zstd  # Python >= 3.14
    _LOI_NOI_DUNG = (EOFError, zstd.ZstdError)
except ImportError:
    zstd = None
    _LOI_NOI_DUNG = (EOFError,)
_LOI_DOC = (OSError,) + _LOI_NOI_DUNG


def _cac_dong(f, cut):
    """Các dòng của tệp; tệp nén bị cụt (chụp đúng lúc đang ghi) thì lấy phần đọc được và ghi vào `cut`.
    Hỏng ngay từ đầu (không đọc được dòng nào) thì ném lỗi."""
    n = 0
    try:
        for dong in f:
            n += 1
            yield dong
    except _LOI_NOI_DUNG as e:
        if not n:
            raise
        if cut is not None:
            cut.append(f"cụt sau {n} dòng: {e}")

_LA_USER = re.compile(rb'"type"\s*:\s*"user"')  # chịu khoảng trắng JSON; kiểu thật xét sau khi đọc


def _mo_dong(duong_dan, nen):
    """Mở theo dòng (không nạp cả tệp); nén zstd thì giải nén dòng chảy."""
    if nen:
        if zstd is None:
            raise OSError("cần Python >= 3.14 để đọc .zst")
        return io.BufferedReader(zstd.open(duong_dai(duong_dan), "rb"))
    return open(duong_dai(duong_dan), "rb")


def _sach_unicode(x):
    if isinstance(x, str):
        return re.sub(r"[\ud800-\udfff]", "\ufffd", x)
    if isinstance(x, list):
        return [_sach_unicode(v) for v in x]
    if isinstance(x, dict):
        return {_sach_unicode(k): _sach_unicode(v) for k, v in x.items()}
    return x


def _json(dong):
    try:
        o = json.loads(dong)
        # json.loads ghép cặp hợp lệ nhưng giữ nửa UTF-16 lẻ. Làm sạch cả metadata
        # trước khi băm và ghi SQLite, chỉ duyệt thêm khi có escape khả nghi.
        if b"\\ud" in dong or b"\\uD" in dong:
            o = _sach_unicode(o)
    except (ValueError, UnicodeDecodeError):  # dòng cuối đang ghi dở
        return None
    return o if isinstance(o, dict) else None


def _gio_cuoi(dong_co_gio):
    """Mốc hợp lệ cuối: tìm lùi qua các dòng có trường giờ (dòng cuối có thể đang ghi dở)."""
    for dong in reversed(dong_co_gio):
        o = _json(dong)
        ts = chuan_utc(o.get("timestamp")) if o else ""
        if ts:
            return ts
    return ""


def _ten_loi_utf8(s):
    try:
        s.encode("utf-8")
        return False
    except UnicodeEncodeError:
        return True


def _ma(duong_dan):
    return _sach_unicode(os.path.basename(str(duong_dan)).split(".")[0])


class _DinhDanh:
    """Định danh dự phòng khi bản ghi không có uuid/id: phiên + thời điểm + vai + băm chữ, thêm #k nếu cùng
    (thời điểm, chữ) lặp lại trong một tệp. Không dùng số dòng (lệch giữa các bản lưu)."""

    def __init__(self, ma):
        self.ma, self.dem = ma, collections.Counter()

    def __call__(self, ts, chu, vai="user"):
        goc = f"{self.ma}:{vai}:{chuan_utc(ts) or ts or '-'}:{hashlib.sha256(chu.encode()).hexdigest()[:12]}"
        self.dem[goc] += 1
        return goc if self.dem[goc] == 1 else f"{goc}#{self.dem[goc]}"


def _tho(o):
    """Nội dung thô của bản ghi (trước khi lọc) để băm định danh dự phòng."""
    return json.dumps((o.get("message") or {}).get("content") if o.get("type") == "user"
                      else (o.get("attachment") or {}).get("prompt"), ensure_ascii=False, sort_keys=True)


def doc_claude(duong_dan, nen=False, da_xet=None, cut=None, bi_danh=None, orca=None):
    """Trả (mã phiên, dự án, bắt đầu, kết thúc, [(định danh, giờ, chữ, nguồn)]).

    da_xet: tập nhận định danh của MỌI bản ghi tin người dùng đã xét (kể cả bị lọc).
    orca: danh sách nhận phần lời có thể là người gõ của tin phiên Orca (loc.loi_orca), chỉ để kiểm trích đoạn."""
    ma = _ma(duong_dan)
    du_an, dau, tin, api_cli, worker = "", "", [], False, False
    co_gio = collections.deque(maxlen=16)
    dinh_danh = _DinhDanh(ma)
    with _mo_dong(duong_dan, nen) as f:
        for dong in _cac_dong(f, cut):
            gio = b'"timestamp"' in dong
            if gio:
                co_gio.append(dong)
            can = _LA_USER.search(dong) or b"queued_command" in dong
            if not can and not (gio and (not dau or not du_an)):
                continue
            o = _json(dong)
            if o is None:
                continue
            dau = dau or chuan_utc(o.get("timestamp"))
            du_an = du_an or o.get("cwd") or ""
            if not can:
                continue
            api_cli = api_cli or mo_phien_api_cli(o)
            worker = worker or la_loi_giao_worker(chu_tho_claude(o))
            chu, _ = loc_claude(o, api_cli=api_cli, worker=worker)
            if orca is not None and chu and (x := loi_orca(o, worker)):
                orca.append(x)
            uid = o.get("uuid") or dinh_danh(o.get("timestamp"), _tho(o))
            if da_xet is not None:
                da_xet.add(uid)
            if chu:
                tin.append((uid, chuan_utc(o.get("timestamp")), chu, NGUOI if bang_chung_nguoi(o) else ""))
    ket = _gio_cuoi(co_gio)
    return ma, du_an, dau, ket or dau, tin


def doc_codex(duong_dan, nen=False, da_xet=None, cut=None, bi_danh=None):
    """Hai dạng tin người dùng: item_completed/UserMessage (bản mới, có id) và event_msg/user_message (bản
    cũ, không id). Khử trùng theo id thật khi có. Dạng cũ (định danh dự phòng = phiên + thời điểm + vai + băm
    chữ) chỉ là bản sao của một tin dạng mới khi CÙNG LƯỢT và cùng chữ. Lượt của một sự kiện: turn_id ghi
    ngay trên sự kiện nếu có, không thì mốc task_started đang mở; hai ID lượt khác nhau không bao giờ ghép;
    không có mốc lượt thì không ghép. Ghép thì tin mang định danh của dạng mới, định danh dự phòng của dạng cũ thành BÍ DANH (bi_danh[phụ] = chính) để
    một bản chụp chỉ có dạng cũ (đọc riêng, hay đã vào chỉ mục từ trước) không thành tin thứ hai."""
    ma = _ma(duong_dan)
    meta, du_an, dau = {}, "", ""
    su_kien = []  # [(dạng 'moi'|'cu', ts, chữ, item|None, lượt|None)] theo thứ tự trong tệp
    co_gio = collections.deque(maxlen=16)
    luot, so_luot = None, 0
    with _mo_dong(duong_dan, nen) as f:
        for so, dong in enumerate(_cac_dong(f, cut)):
            if b'"timestamp"' in dong:
                co_gio.append(dong)
            if so and dau and not any(x in dong for x in _CODEX_CAN):
                continue
            o = _json(dong)
            if o is None:
                continue
            p = o.get("payload") or {}
            dau = dau or chuan_utc(o.get("timestamp"))
            if o.get("type") == "session_meta" and not meta:
                meta = p
                du_an = p.get("cwd") or ""
                ma = p.get("id") or ma
            item = p.get("item") or {}
            if o.get("type") == "event_msg" and p.get("type") == "task_started":
                so_luot += 1
                luot = p.get("turn_id") or f"#{so_luot}"
            elif o.get("type") == "event_msg" and p.get("type") in ("task_complete", "turn_aborted"):
                luot = None
            elif p.get("type") == "item_completed" and item.get("type") == "UserMessage":
                # ID lượt ghi ngay trên sự kiện thắng mốc task_started còn mở (mốc cũ sót, phiên nối lại)
                su_kien.append(("moi", o.get("timestamp") or "", _chu_codex(item), item, p.get("turn_id") or luot))
            elif o.get("type") == "event_msg" and p.get("type") == "user_message":
                su_kien.append(("cu", o.get("timestamp") or "", p.get("message") or "", None,
                                p.get("turn_id") or luot))
    dinh_danh = _DinhDanh(ma)
    du_phong = [dinh_danh(ts, chu) if dang == "cu" or not (item or {}).get("id") else None
                for dang, ts, chu, item, _ in su_kien]  # theo thứ tự tệp: giống nhau ở mọi bản chụp
    ghep = {}  # chỉ số dạng cũ -> chỉ số dạng mới cùng lượt, cùng chữ
    da_ghep = set()
    for i, (dang, _, chu, _, lt) in enumerate(su_kien):
        if dang != "cu" or lt is None:
            continue
        j = next((j for j, x in enumerate(su_kien) if x[0] == "moi" and x[4] == lt and x[2] == chu
                  and j not in da_ghep), None)
        if j is not None:
            ghep[i] = j
            da_ghep.add(j)
    uid = [f"{ma}:{item.get('id')}" if dang == "moi" and item.get("id") else du_phong[i]
           for i, (dang, _, _, item, _) in enumerate(su_kien)]
    if bi_danh is not None:
        for i, j in ghep.items():
            bi_danh[uid[i]] = uid[j]
    tin, worker = [], False
    for i, (dang, ts, chu, item, _) in enumerate(su_kien):
        worker = worker or la_loi_giao_worker(chu)
        if da_xet is not None:
            da_xet.add(uid[i])  # cả bí danh: lập lại thì bản sao cũ trong chỉ mục cũng được xét lại
        if i in ghep:
            continue
        if dang == "cu":
            item = {"content": [{"type": "text", "text": chu}]}
        chu_loc, _ = loc_codex(item, meta, worker)
        if chu_loc:
            tin.append((uid[i], chuan_utc(ts), chu_loc, ""))
    ket = _gio_cuoi(co_gio)
    return ma, du_an, dau, ket or dau, tin


_CODEX_CAN = (b"UserMessage", b"user_message", b'"task_started"', b'"task_complete"', b'"turn_aborted"')


def _chu_codex(item):
    c = item.get("content")
    if not isinstance(c, list):
        return c or ""
    return "\n".join(b.get("text", "") for b in c if isinstance(b, dict) and b.get("text"))


def liet_ke(nguon, loi=None, lich_su=False):
    """[(khóa 'nhãn/đường/dẫn', đường dẫn, stat)] của mọi tệp hội thoại trong các nguồn.

    loi: danh sách nhận lỗi duyệt cây (mất quyền đọc...). Thư mục gốc chưa tạo không phải lỗi.
    lich_su: lấy cả bản lưu thêm `.v-*` / `.cu-*` (chỉ dùng cho thư mục trên Drive)."""
    ra = []
    for nhan, goc, duoi in nguon:
        g = duong_dai(goc)
        if not os.path.isdir(g):
            continue

        def ghi_loi(e, nhan=nhan):
            if loi is not None:
                loi.append(f"{nhan}: không duyệt được {getattr(e, 'filename', '')}: {e.strerror or e}")

        for thu_muc, _, ten_tep in os.walk(g, onerror=ghi_loi):
            for ten in ten_tep:
                if not (ten.endswith(duoi) or (lich_su and BAN_LUU.search(ten)
                                               and ten[:BAN_LUU.search(ten).start()].endswith(duoi))):
                    continue
                p = os.path.join(thu_muc, ten)
                rel = os.path.relpath(p, g).replace("\\", "/")
                try:
                    ra.append((f"{nhan}/{rel}", p, os.stat(duong_dai(p))))
                except FileNotFoundError:
                    pass
                except OSError as e:
                    if loi is not None:
                        loi.append(f"{nhan}/{rel}: {e}")
    return ra


def _moi_ban(phien_ban):
    """MỌI bản của một phiên: máy, bản chính Drive, các bản lưu thêm. [(khóa bản, đường dẫn, stat)]"""
    may, drive = phien_ban.get("may"), phien_ban.get("drive")
    return ([may] if may else []) + ([drive] if drive else []) + sorted(phien_ban.get("cu", []))


def _gop(khoa, ket_qua, bi_danh=None):
    """Hợp kết quả đọc của các bản, khử trùng theo định danh (bí danh của một tin đã có định danh chính thì bỏ)."""
    ma = du_an = ""
    dau, ket, tin, thay = [], [], [], set(bi_danh or ())
    for m, d, a, b, t in ket_qua:
        ma = ma or m
        du_an = du_an or d
        dau += [a] if a else []
        ket += [b] if b else []
        for x in t:
            if x[0] not in thay:
                thay.add(x[0])
                tin.append(x)
    tin.sort(key=lambda x: x[1])
    return ma, du_an, min(dau, default=""), max(ket, default=""), tin


def cap_nhat(db, nguon, lich=(), bao=None, du_phong=None):
    """Chỉ đọc bản mới/đổi; tin chỉ được THÊM. Tệp đã biến mất khỏi máy thì GIỮ NGUYÊN trong chỉ mục.

    du_phong: thư mục hoi-thoai trên Drive (bản chính + bản lưu thêm `.v-*`, `.cu-*`).
    Lập lại một phiên (xét lại theo luật mới mọi bản ghi đọc được) chỉ khi luật lọc đổi, không thiếu bản Drive
    đã biết (thiếu thì hoãn: chỉ thêm, bản vắng giữ luật cũ để lần sau lập lại) và đọc được đủ mọi bản.
    Bản trên Drive hỏng hẳn (không giải nén được dòng nào) thì không bao giờ sửa được: ghi vào ban_hong,
    đánh dấu đã đọc, không chặn phiên. Bản cụt: lấy phần đọc được, ghi vào ban_cut.
    Trả {'phien_can_quet', 'phien_da_quet', 'loi_doc', 'loi_duyet', 'bo_lich', 'ban_vang', 'ban_hong', 'ban_cut'}."""
    cu = {k: (s, m, l) for k, s, m, l in db.execute("SELECT khoa,size,mtime_ns,luat FROM tep")}
    da_biet = {}  # phiên -> các khóa bản đã từng đọc (máy và Drive)
    for k in cu:
        g = k[len("drive:"):] if k.startswith("drive:") else k
        m = BAN_LUU.search(g)
        da_biet.setdefault(g[:m.start()] if m else g, set()).add(k)
    lich_kd = {tach_tu(x) for x in lich if x.strip()}
    loi_duyet, loi_doc, ban_vang, ban_hong, ban_cut = [], [], [], [], []
    phien = {}
    for k, p, st in liet_ke(nguon, loi=loi_duyet):
        phien.setdefault(k, {})["may"] = (k, p, st)
    if du_phong:
        for k, p, st in liet_ke([(nhan, du_phong / nhan, duoi) for nhan, _, duoi in nguon],
                                loi=loi_duyet, lich_su=True):
            m = BAN_LUU.search(k)
            if m:
                phien.setdefault(k[:m.start()], {}).setdefault("cu", []).append((f"drive:{k}", p, st))
            else:
                phien.setdefault(k, {})["drive"] = (f"drive:{k}", p, st)
    doi = []
    for khoa, pb in phien.items():
        ban = _moi_ban(pb)
        co = {x[0] for x in ban}
        # bản Drive đã biết mà vắng (Drive tạm mất, duyệt lỗi, bị dời tay): chỉ báo; tin của nó vẫn giữ
        vang = {k for k in da_biet.get(khoa, set()) - co if k.startswith("drive:")} if du_phong else set()
        lam_lai = not vang and any(cu[k][2] != PHIEN_BAN_LUAT for k in da_biet.get(khoa, set()) if k in cu)
        can_doc = ban if lam_lai else [b for b in ban if cu.get(b[0]) != (b[2].st_size, b[2].st_mtime_ns,
                                                                          PHIEN_BAN_LUAT)]
        if can_doc:
            st0 = ban[0][2]
            doi.append((getattr(st0, "st_birthtime_ns", st0.st_mtime_ns), khoa, can_doc,
                        da_biet.get(khoa, set()) - co if lam_lai else None))
        if vang:
            ban_vang.append(f"{khoa}: chưa thấy {len(vang)} bản lưu đã biết trên Drive (chỉ thêm, hoãn lọc lại)")
    # tệp tạo trước đứng trước: phiên gốc giữ tin, phiên rẽ nhánh chỉ còn tin mới
    doi.sort(key=lambda x: (x[0], x[1]))
    xong = 0
    for so, (_, khoa, ban, khoa_mat) in enumerate(doi, 1):
        loi_ten = [b[0] for b in ban if _ten_loi_utf8(b[0])]
        if _ten_loi_utf8(khoa) or loi_ten:
            for t in loi_ten or [khoa]:
                msg = f"{_sach_unicode(t)}: tên tệp không phải UTF-8 hợp lệ"
                loi_doc.append(msg)
                if bao:
                    bao(f"bỏ qua {msg}")
            continue
        lam_lai = khoa_mat is not None
        da_xet, ket_qua, da_doc, hong, bi_danh = set(), [], [], False, {}
        doc = doc_claude if khoa.startswith("claude/") else doc_codex
        for b in ([] if "/subagents/" in khoa else ban):
            cut = []
            try:
                ket_qua.append(doc(b[1], khoa.endswith(".zst"), da_xet, cut, bi_danh))
            except _LOI_DOC as loi:
                if b[0].startswith("drive:") and not isinstance(loi, OSError):
                    ban_hong.append(f"{b[0]}: {loi}")  # bản Drive hỏng hẳn: không bao giờ đọc được
                else:  # tệp bị khóa, nén dở trên máy: giữ chỉ mục cũ của bản này, lần sau đọc lại
                    loi_doc.append(f"{b[0]}: {loi}")
                    hong = True
                    if bao:
                        bao(f"bỏ qua {b[0]}: {loi}")
                    continue
            ban_cut += [f"{b[0]}: {x}" for x in cut]
            da_doc.append(b)
        if "/subagents/" in khoa:
            da_doc = list(ban)
        if hong and not da_doc:
            continue  # không bản nào đọc được: chưa tính là đã quét
        if hong and lam_lai:  # lập lại cần đủ mọi bản: lượt này hạ xuống chỉ thêm, không xóa gì
            lam_lai = False
        ban = da_doc
        ma, du_an, dau, ket, tin = _gop(khoa, ket_qua, bi_danh)
        cu_phien = db.execute("SELECT ma,du_an,bat_dau,ket_thuc FROM phien WHERE khoa=?", (khoa,)).fetchone()
        if lam_lai:
            # lọc lại theo luật mới đúng những bản ghi vừa đọc lại được; tin mà mọi bản chứa nó đều đã
            # vắng (máy xóa, Drive tạm mất) thì giữ nguyên, không có gì để xét lại
            db.executemany("DELETE FROM tin WHERE khoa=? AND uuid=?", [(khoa, u) for u in da_xet])
            db.executemany("DELETE FROM tep WHERE khoa=?", [(k,) for k in khoa_mat])
        if cu_phien:  # giữ mốc rộng nhất
            ma, du_an = ma or cu_phien[0], du_an or cu_phien[1]
            dau = min([x for x in (dau, cu_phien[2]) if x], default="")
            ket = max(ket or "", cu_phien[3] or "")
        db.execute("DELETE FROM phien WHERE khoa=?", (khoa,))
        # bí danh (dạng cũ của một tin Codex đã có id thật): nhớ lại, bỏ bản sao đã vào chỉ mục từ bản chụp trước
        db.executemany("INSERT OR IGNORE INTO bi_danh VALUES(?,?)", bi_danh.items())
        db.executemany("DELETE FROM tin WHERE khoa=? AND uuid=?", [(khoa, u) for u in bi_danh])
        for uid, ts, chu, nguon_tin in tin:
            kd = tach_tu(chu)
            if db.execute("SELECT 1 FROM bi_danh WHERE phu=?", (uid,)).fetchone():
                continue
            if kd and (nguon_tin == NGUOI or kd not in lich_kd):
                db.execute("INSERT OR IGNORE INTO tin(uuid,khoa,ts,goc,kd,nguon) VALUES(?,?,?,?,?,?)",
                           (uid, khoa, ts, chu, kd, nguon_tin))
        con_tin = db.execute("SELECT 1 FROM tin WHERE khoa=? LIMIT 1", (khoa,)).fetchone()
        if con_tin:
            if not du_an:
                du_an = khoa.split("/")[1]
            db.execute("INSERT INTO phien VALUES(?,?,?,?,?)", (khoa, ma, du_an, dau, ket))
        for vk, _, st in ban:
            db.execute("INSERT OR REPLACE INTO tep VALUES(?,?,?,?)",
                       (vk, st.st_size, st.st_mtime_ns, PHIEN_BAN_LUAT))
        xong += 1
        if so % 100 == 0:
            db.commit()
            if bao:
                bao(f"chỉ mục {so}/{len(doi)}")
    bo_lich = bo_tin_lich(db, lich_kd)
    db.commit()
    return {"phien_can_quet": len(doi), "phien_da_quet": xong, "loi_doc": loi_doc, "loi_duyet": loi_duyet,
            "bo_lich": bo_lich, "ban_vang": ban_vang, "ban_hong": ban_hong, "ban_cut": ban_cut}


def bo_tin_lich(db, lich_kd):
    """Lịch Orca biết muộn: bỏ tin đã lưu trùng prompt lịch (trừ tin có bằng chứng người gõ)."""
    if not lich_kd:
        return 0
    xoa = [i for i, kd in db.execute("SELECT id,kd FROM tin WHERE nguon!=?", (NGUOI,)) if kd in lich_kd]
    db.executemany("DELETE FROM tin WHERE id=?", [(i,) for i in xoa])
    if xoa:
        db.execute("DELETE FROM phien WHERE khoa NOT IN (SELECT DISTINCT khoa FROM tin)")
    return len(xoa)


def thong_ke(db, lich=()):
    mot = lambda q: db.execute(q).fetchone()[0]
    lich_kd = {tach_tu(x) for x in lich if x.strip()}
    # tự kiểm: tin còn mang dấu của máy, hoặc trùng prompt lịch, nghĩa là luật lọc đang để lọt
    nghi = sum(1 for goc, kd, ng in db.execute("SELECT goc,kd,nguon FROM tin")
               if dau_may(goc) or (ng != NGUOI and kd in lich_kd))
    return {
        "tep_da_quet": mot("SELECT COUNT(*) FROM tep"),
        "phien_co_loi_anh": mot("SELECT COUNT(DISTINCT khoa) FROM tin"),
        "so_tin_anh": mot("SELECT COUNT(*) FROM tin"),
        "nghi_lot": nghi,
    }
