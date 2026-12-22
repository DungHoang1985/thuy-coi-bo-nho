"""Mục lục nhớ (việc 3). Chỉ chuyển nguyên dòng theo kế hoạch ngoài kho.

tach tạo bản chụp và nháp. kiem có --nhap kiểm trước khi áp, không có thì kiểm
các tệp đã áp theo chứng từ ở <lam-viec>/chung-tu. co chỉ đo MEMORY.md.
lap cần duyệt riêng. Không dùng Orca cho bản sao thử.
"""
import argparse
from contextlib import contextmanager
import collections
import errno
import json
import os
import re
import subprocess
import sys
import time
import unicodedata
from datetime import datetime
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import an_toan  # noqa: E402
import nho_chung as nc  # noqa: E402
from chung import CauHinh, VN  # noqa: E402

CHINH = "MEMORY.md"
GOC = "MEMORY.goc.md"
NHAP = "MEMORY.nhap.md"
BANG = "anh-xa.json"
LOI = "memory/bai-hoc/loi.md"
LUAT = (
    "- Đầu mỗi phiên đọc [lõi bài học](memory/bai-hoc/loi.md) trước khi làm việc.",
    "- Điều mới ghi vào tệp chủ đề, hồ sơ hoặc sổ bài học. MEMORY.md chỉ thêm một dòng trỏ tối đa 300 byte, nêu làm gì và khi nào.",
)
TOI_DA, CANH_BAO = 25000, 22000
TRO = re.compile(r"- \[([^\[\]\r\n]+)\]\((memory/[^()\s]+\.md)\) — (\S[^\r\n]*)")
BOTS = Path.home() / ".orca" / "bots"


def can(dung, loi):
    if not dung:
        raise nc.LoiNho(loi)


def doc(p):
    du, _ = nc.doc_tep(p)
    can(du is not None, f"thiếu tệp {p.name}")
    return du


def dong(du):
    # Chỉ CR/LF phân dòng. Không cắt thụt lề, dấu cách cuối hay đổi chữ Unicode.
    return du.decode("utf-8-sig").replace("\r\n", "\n").replace("\r", "\n").split("\n")


def ma_dong(du):
    return {f"D{i:04}": d for i, d in enumerate(dong(du), 1) if d.strip()}


def duong(ten, moi=False):
    can(isinstance(ten, str) and ten.startswith("memory/") and ten.endswith(".md"), "đích phải ở memory/*.md")
    phan = ten[7:-3].split("/")
    can(not moi or len(phan) == 1, "chủ đề mới phải ngay dưới memory/")
    for x in phan:
        try:
            nc.kiem_ten(x)
        except nc.LoiDoiSo as e:
            raise nc.LoiNho(str(e)) from e
    return ten


def neo(dich, cau):
    m = TRO.fullmatch(cau) if isinstance(cau, str) else None
    can(m and m[1].strip() and m[2] == dich and len(cau.encode()) <= 300, f"dòng trỏ không hợp lệ: {dich}")
    return m[1]


def lap_bang(goc, ke_hoach):
    tat_ca = ma_dong(goc)
    chuyen = {}
    dich_da_co = set()
    can(isinstance(ke_hoach, list), "kế hoạch phải là danh sách")
    for nhom in ke_hoach:
        can(isinstance(nhom, dict) and set(nhom) == {"dich", "ten", "moc", "ma"}, "sai trường kế hoạch")
        dich = duong(nhom["dich"], moi=True)
        can(dich not in dich_da_co, f"trùng chủ đề {dich}")
        dich_da_co.add(dich)
        can(all(isinstance(nhom[k], str) for k in ("ten", "moc")), "tên và câu móc phải là chữ")
        cau = f"- [{nhom['ten']}]({dich}) — {nhom['moc']}"
        neo(dich, cau)
        can(isinstance(nhom["ma"], list) and nhom["ma"], f"chủ đề rỗng: {dich}")
        for ma in nhom["ma"]:
            can(isinstance(ma, str) and ma in tat_ca and ma not in chuyen, f"mã thừa hoặc lặp: {ma}")
            chuyen[ma] = (dich, cau)
    ds = []
    for ma in tat_ca:
        dich, cau = chuyen.get(ma, (CHINH, ""))
        ds.append(dict(ma=ma, che_do="chuyen" if ma in chuyen else "giu", dich=dich, neo=cau))
    # Thứ tự trỏ theo kế hoạch, thứ tự nội dung từng tệp theo bản gốc.
    return dict(sha256=nc.bam(goc), dong=ds, thu_tu=[n["dich"] for n in ke_hoach])


def dung(goc, bang):
    """Tái lập từ chứng từ, không lấy nội dung nháp làm chuẩn."""
    can(isinstance(bang, dict) and bang.get("sha256") == nc.bam(goc), "bản chụp sai băm")
    ds, thu_tu = bang.get("dong"), bang.get("thu_tu")
    nguon = ma_dong(goc)
    can(nguon and isinstance(ds, list) and len(ds) == len(nguon), "thiếu hoặc thừa mã dòng")
    muc, tro, chuyen = {}, {}, {}
    for (ma, d), e in zip(nguon.items(), ds):
        can(isinstance(e, dict) and set(e) == {"ma", "che_do", "dich", "neo"} and e["ma"] == ma,
            f"mã dòng thiếu, lặp hoặc sai thứ tự tại {ma}")
        if e["che_do"] == "giu":
            can(e["dich"] == CHINH and e["neo"] == "", f"{ma}: sai đích giữ")
            continue
        can(e["che_do"] == "chuyen", f"{ma}: chỉ được giữ hoặc chuyển")
        dich = duong(e["dich"], moi=True)
        ten = neo(dich, e["neo"])
        can(tro.setdefault(dich, e["neo"]) == e["neo"], f"{ma}: neo không nhất quán")
        muc.setdefault(dich, ["# " + ten, ""]).append(d)
        chuyen[ma] = d
    can(isinstance(thu_tu, list) and all(isinstance(x, str) for x in thu_tu)
        and sorted(thu_tu) == sorted(tro), "danh sách chủ đề khác bảng ánh xạ")
    giu = [d for i, d in enumerate(dong(goc), 1) if f"D{i:04}" not in chuyen]
    them = [c for c in LUAT if c not in giu] + [tro[x] for x in thu_tu]
    muc[CHINH] = giu + them
    return {k: ("\n".join(v) + "\n").encode() for k, v in muc.items()}, chuyen


def tach(that, nhap, ke_hoach):
    goc = doc(that / CHINH)
    if ke_hoach is None:
        nhom = []
    else:
        can(isinstance(ke_hoach, dict) and set(ke_hoach) == {"sha256", "nhom"}
            and ke_hoach["sha256"] == nc.bam(goc), "kế hoạch không khớp MEMORY.md, chụp và lập lại kế hoạch")
        nhom = ke_hoach["nhom"]
    bang = lap_bang(goc, nhom)
    tep, _ = dung(goc, bang)
    out = {GOC: goc, BANG: (json.dumps(bang, ensure_ascii=False, indent=2) + "\n").encode(),
           NHAP: tep.pop(CHINH), **tep}
    for ten in out:
        can(not (nhap / ten).exists(), f"đã có {ten}, chọn thư mục nháp mới")
    for ten, du in out.items():
        nc.ghi_an_toan(nhap / ten, du, None)
    print(f"Đã chụp {len(bang['dong'])} dòng có mã, nháp {len(out[NHAP])} byte, {len(tep)} chủ đề")
    print(f"SHA-256: {bang['sha256']}")


def kiem_co(du, ten):
    if ten == CHINH:
        can(len(du) <= TOI_DA, f"{ten} vượt {TOI_DA} byte")
        can(len(dong(du)) - int(du.endswith((b'\r', b'\n'))) <= 200, f"{ten} vượt 200 dòng")
    else:
        can(len(du) <= 15000, f"{ten} vượt 15000 byte")
        can(dong(du)[0].startswith("# "), f"{ten} thiếu tiêu đề")


def _da_ghi_khop(dich, du, ten):
    an_toan.kiem_lien_ket(dich)
    can(dich.is_file() and nc.doc_tep(dich)[1] == nc.bam(du), f"trùng tên đã có: {ten}")


def _noi_dung(d, mau):
    # Không xóa phần nguồn vốn có trong bản gốc, kể cả khi nó giống hậu tố Orca.
    if d == mau:
        return d
    truoc, dau, nguon = d.rpartition(" · from: ")
    return truoc if dau and truoc.strip() and nguon.strip() else d


def _dong_orca(thuc, dich, truoc=False):
    for d in thuc:
        if TRO.fullmatch(d):
            can(len(d.encode()) <= 300, "dòng trỏ kể cả hậu tố vượt 300 byte")
    if not truoc and len(thuc) == len(dich):
        thuc = [_noi_dung(d, mau) for d, mau in zip(thuc, dich)]
    return thuc


def _luot(lv, that):
    return lv / "chung-tu" / (nc.bam(os.fsencode(str(that))) + ".txt")


def _luu_bang(lv, sao, goc, bang):
    sha = nc.bam(goc)
    dich = lv / "chung-tu" / sha / (sao.stem + ".json")
    nc.ghi_an_toan(dich, bang, None)
    return f"{sao.stem} {sha} {nc.bam(bang)}".encode()


def _doc_luot(lv, that, cho):
    if cho is None:
        cho = nc.doc_tep(_luot(lv, that))[0]
        can(cho is not None, "thiếu chứng từ lượt áp cho thư mục này")
    m = re.fullmatch(rb"(MEMORY-[0-9]{8}-[0-9]{6}-[0-9]{6}) ([a-f0-9]{64}) ([a-f0-9]{64})", cho)
    can(m, "mốc chứng từ lượt áp không hợp lệ")
    ten, sha, ma_bang = (x.decode("ascii") for x in m.groups())
    goc = doc(lv / "sao-luu" / (ten + ".md"))
    bang = doc(lv / "chung-tu" / sha / (ten + ".json"))
    can(nc.bam(goc) == sha, "băm bản sao lưu khác chứng từ lượt áp")
    can(nc.bam(bang) == ma_bang, "băm bảng ánh xạ khác chứng từ lượt áp")
    return goc, bang


def kiem(that, ho_so, truoc, cho=None):
    """Tệp mới đọc đúng nơi, liên kết sẵn có đọc ở bot. Sau áp chỉ đọc đầu ra tại bot."""
    goc, bang = (doc(ho_so / GOC), doc(ho_so / BANG)) if truoc else _doc_luot(ho_so, that, cho)
    mau, chuyen = dung(goc, json.loads(bang))
    can((that / LOI).is_file(), "chưa áp sổ bài học lên bot thật: thiếu " + LOI)
    tep = {}
    for ten in mau:
        if truoc and ten != CHINH and os.path.lexists(that / ten):
            _da_ghi_khop(that / ten, mau[ten], ten)
        p = ho_so / (NHAP if ten == CHINH else ten) if truoc else that / ten
        tep[ten] = doc(p)
        kiem_co(tep[ten], ten)

    # Dòng gốc luôn được đếm, kể cả khi tình cờ có dạng tiêu đề hoặc dòng trỏ.
    dem = collections.Counter()
    goc_dem = collections.Counter(nc.chuan(x) for x in ma_dong(goc).values())
    for ten, du in tep.items():
        thuc = list(ma_dong(du).values())
        dich = list(ma_dong(mau[ten]).values())
        if ten == CHINH:
            thuc = _dong_orca(thuc, dich, truoc)
        can(thuc == dich, f"{ten}: thiếu, thừa, đổi chữ, sai thứ tự hoặc sai đích")
        dem.update(nc.chuan(x) for x in thuc)
    can(all(dem[d] == n for d, n in goc_dem.items()), "bội số dòng gốc đã thay đổi")
    lien_ket = set()
    for du in tep.values():
        for d in ma_dong(du).values():
            for link in re.findall(r"\]\((memory/[^)]*)\)", d):
                duong(link)
                lien_ket.add(link)
                can(link in tep or (that / link).is_file(), f"liên kết hỏng: {link}")
    for p in (that / "memory").iterdir():
        if p.is_file() and p.suffix.lower() == ".md":
            can("memory/" + p.name in lien_ket, f"chủ đề mồ côi: {p.name}")
    return goc, tep, chuyen, bang


def _con_nguyen(p, cu):
    hien = doc(p)
    if nc.bam(hien) != nc.bam(cu):
        moi = collections.Counter(ma_dong(hien).values()) - collections.Counter(ma_dong(cu).values())
        for d in moi.elements():
            print(f"Dòng mới: {d}")
        raise nc.LoiNho("MEMORY.md đã đổi so với bản chụp hoặc vừa bị ghi chen, dừng và tách lại")


def _kiem_ten_orca(ten):
    if not isinstance(ten, str) or not ten.strip() or ten != ten.strip() or ten.startswith("-"):
        raise nc.LoiDoiSo("tên Orca không hợp lệ. Chép đúng tên từ orca bot list, không thêm khoảng trắng")
    if any(unicodedata.category(c)[0] == "C" or unicodedata.category(c) in ("Zl", "Zp") for c in ten):
        raise nc.LoiDoiSo("tên Orca không được chứa ký tự điều khiển")
    return ten


def _loi_orca(e):
    if isinstance(e, subprocess.TimeoutExpired):
        return f"quá giờ ({e.timeout}s)"
    if isinstance(e, subprocess.CalledProcessError):
        # Không in argv, stderr thô hay tên bot. Chỉ dịch các lỗi đã biết.
        loi = str(e.stderr or "").lower()
        goi_y = next((s for k, s in (("no bot named", "không tìm thấy bot"),
                                     ("permission denied", "thiếu quyền"),
                                     ("invalid_argument", "đối số không hợp lệ"))
                      if k in loi), "không có mô tả an toàn")
        return f"mã thoát {e.returncode}, {goi_y}"
    return type(e).__name__


def _kiem_bot_orca(ten_orca, that):
    try:
        r = subprocess.run(["orca", "bot", "list", "--json"], check=True, capture_output=True, timeout=30)
    except (OSError, subprocess.SubprocessError) as e:
        raise nc.LoiNho(f"orca bot list: {_loi_orca(e)}, chưa ghi gì") from e
    raw = r.stdout.decode("utf-8-sig") if isinstance(r.stdout, (bytes, bytearray)) else (r.stdout or "")
    try:
        du = json.loads(raw)
    except ValueError as e:
        raise nc.LoiNho("không đọc được danh sách bot Orca") from e
    bots = (du.get("result", {}).get("bots")
            if isinstance(du, dict) and du.get("ok") is True and isinstance(du.get("result"), dict) else None)
    if isinstance(bots, list):
        trung = [b for b in bots if isinstance(b, dict) and isinstance(b.get("name"), str)
                 and nc.chuan(b["name"]).casefold() == nc.chuan(ten_orca).casefold()]
        if len(trung) == 1 and trung[0]["name"] == ten_orca:
            meta = json.loads(doc(that / "bot.json"))
            ma = trung[0].get("id")
            can(isinstance(meta, dict) and isinstance(ma, str) and ma.strip()
                and meta.get("id") == ma and meta.get("name") == ten_orca,
                "bot Orca không khớp bot.json trong thư mục đích")
            return ma
    if isinstance(bots, list) and any(isinstance(item, dict) and isinstance(item.get("name"), str)
                                      and nc.chuan(item["name"]) == nc.chuan(ten_orca) for item in bots):
        raise nc.LoiNho("Tên khác dạng Unicode hoặc khoảng trắng. Chép đúng tên từ orca bot list, chưa ghi gì")
    raise nc.LoiNho("không thấy bot Orca, dừng trước khi ghi")


def _forget(ten_orca, fact):
    args = ["--fact=" + fact] if fact.startswith("-") else ["--fact", fact]
    subprocess.run(["orca", "bot", "memory", "forget", "--bot", ten_orca, *args],
                   check=True, capture_output=True, timeout=90)


@contextmanager
def _nhat_ky(sao, i, tong, ma):
    """Một tệp mỗi lệnh. Mã dòng trỏ vào bản sao, kể cả nhóm trùng."""
    p = sao.with_suffix(f".forget-{i}.json")
    if p.exists():  # giữ nguyên nhật ký lần gọi bị ngắt
        p = sao.with_suffix(f".forget-{i}-{time.time_ns()}.json")
    buoc = f"forget {i}/{tong}"
    print(f"{buoc}: {p.name}", file=sys.stderr, flush=True)
    cho = json.dumps(dict(dong=ma, tong=tong, xong=False)).encode()
    nc.ghi_an_toan(p, cho, None)
    try:
        yield
    except (OSError, subprocess.SubprocessError) as e:
        raise nc.LoiNho(f"{buoc}: {_loi_orca(e)}. Đối chiếu bản sao trước khi tiếp tục") from e
    nc.ghi_an_toan(p, json.dumps(dict(dong=ma, tong=tong, xong=True)).encode(), nc.bam(cho))
    print(f"{buoc} thành công, đang kiểm các dòng còn lại", file=sys.stderr, flush=True)


def _con_lai(du, fact):
    return [d for d in dong(du) if d != fact]


def _gia(p, fact):
    du = doc(p)
    nc.ghi_an_toan(p, "\n".join(_con_lai(du, fact)).encode(), nc.bam(du))


def _tao_moi(nguon, dich, du):
    nc.ngoai_drive(dich.parent)
    an_toan.tao_moi(nguon, nc.bam(du), len(du), dich)


def _dang_do(moc):
    du, bam = nc.doc_tep(moc.with_suffix(".cho"))
    if du is None:
        return None, bam
    cho, _, du = du.partition(b"\n")
    buoc, _, bot = du.partition(b"\n")
    can(re.fullmatch(rb"[0-9]+", buoc), "mốc chờ hỏng")
    if cho == nc.doc_tep(moc)[0]:
        return None, bam
    return (cho, int(buoc), bot), bam


def _tiep(p, goc, dich, bo, buoc):
    """Mốc ghi trước lệnh i. Máy có thể dừng ngay trước hoặc ngay sau lệnh."""
    hien = doc(p)
    can(0 <= buoc <= len(bo), "sai bước trong mốc chờ")
    if buoc == len(bo) and hien == dich:
        return hien, [], []
    ds = list(bo)
    for da_xong in (buoc, buoc - 1):
        if da_xong < 0:
            continue
        da_bo = set(ds[:da_xong])
        con = [d for d in ma_dong(goc).values() if d not in da_bo]
        if _dong_orca(list(ma_dong(hien).values()), con) == con:
            return hien, con, ds[da_xong:]
    raise nc.LoiNho("MEMORY.md khác trạng thái cho phép của lượt dở")


def lap(a, that, nhap, lv):
    p = that / CHINH
    thu = that / "memory"
    can(thu.resolve() == thu, "không lập qua thư mục memory liên kết")
    ten_orca = None
    if a.mo_phong:
        can(not a.bot and not a.ten_orca and not that.is_relative_to(BOTS.resolve()),
            "mô phỏng chỉ dùng trên bản sao ngoài thư mục bot")
    else:
        if not a.bot or not a.xac_nhan:
            raise nc.LoiDoiSo("áp thật cần --bot <tên> và --xac-nhan sau khi duyệt")
        nc.kiem_ten(a.bot)
        ten_orca = _kiem_ten_orca(a.ten_orca if a.ten_orca is not None else a.bot)
        can(that == (BOTS / a.bot).resolve(), "tên bot không khớp thư mục thật")
    nc.ngoai_drive(that)
    an_toan.kiem_lien_ket(p)
    goc, tep, chuyen, bang = kiem(that, nhap, True)
    moc = _luot(lv, that)
    bam_cu = nc.doc_tep(moc)[1]
    dang_do, bam_cho = _dang_do(moc)
    if a.tiep:
        can(dang_do, "không có lượt dở")
        cho, buoc, bot_cu = dang_do
        can(_doc_luot(lv, that, cho) == (goc, bang), "nháp khác lượt dở")
        sao = lv / "sao-luu" / (cho.split()[0].decode() + ".md")
    else:
        can(not dang_do, "có lượt dở, dùng lap --tiep với nháp cũ")
        _con_nguyen(p, goc)
    # Orca bỏ mọi dòng trùng. Không bao giờ dựa vào việc viết lại để cứu bản giữ.
    bo = collections.Counter(chuyen.values())
    luot = {d: (i, []) for i, d in enumerate(bo, 1)}
    for ma, d in chuyen.items():
        luot[d][1].append(ma)
    cu = collections.Counter(ma_dong(goc).values())
    can(all(bo[x] == cu[x] for x in bo), "phải chuyển cả nhóm dòng trùng hoặc giữ tất cả")
    if not a.mo_phong:
        ma_bot = _kiem_bot_orca(ten_orca, that)
    bot = b"" if a.mo_phong else ma_bot.encode()
    if a.tiep:
        can(bot_cu == bot, "bot khác lượt dở")
        hien, con, viec = _tiep(p, goc, tep[CHINH], bo, buoc)
    else:
        hien, con, viec = goc, list(ma_dong(goc).values()), list(bo)
        sao = lv / "sao-luu" / f"MEMORY-{datetime.now(VN):%Y%m%d-%H%M%S-%f}.md"
        _tao_moi(nhap / GOC, sao, goc)
        cho = _luu_bang(lv, sao, goc, bang)
        dau = cho + b"\n0\n" + bot
        nc.ghi_an_toan(moc.with_suffix(".cho"), dau, bam_cho)
        bam_cho = nc.bam(dau)
    print(f"Sao lưu: {sao}")
    for ten, du in tep.items():
        if ten != CHINH:
            dich = that / ten
            if os.path.lexists(dich):
                _da_ghi_khop(dich, du, ten)
            else:
                _tao_moi(nhap / ten, dich, du)

    for fact in viec:
        i, ma = luot[fact]
        dau = cho + b"\n" + str(i).encode() + b"\n" + bot
        nc.ghi_an_toan(moc.with_suffix(".cho"), dau, bam_cho)
        bam_cho = nc.bam(dau)
        _con_nguyen(p, hien)
        if a.mo_phong:
            _gia(p, fact)
        else:
            with _nhat_ky(sao, i, len(bo), ma):
                _forget(ten_orca, fact)
        sau = doc(p)
        con = [d for d in con if d != fact]
        can(_dong_orca(list(ma_dong(sau).values()), con) == con,
            "sau forget có dòng khác bị mất, đổi hoặc thêm, dừng ngay")
        hien = sau
    for ten in tep:
        if ten != CHINH:
            can(doc(that / ten) == tep[ten], f"chủ đề bị đổi: {ten}")
    can((that / LOI).is_file(), "đã mất tệp lõi")
    if hien != tep[CHINH]:
        for lan in range(3):
            try:
                nc.ghi_an_toan(p, tep[CHINH], nc.bam(hien))
                break
            except (PermissionError, nc.LoiNho) as e:
                if lan == 2 or not isinstance(e.__cause__ or e, PermissionError):
                    raise
                time.sleep(0.2)
    kiem(that, lv, False, cho)
    nc.ghi_an_toan(moc, cho, bam_cu)
    print(("Mô phỏng" if a.mo_phong else "Áp") + f" đạt: {len(tep[CHINH])} byte")


def bo_do(that, lv):
    nc.ngoai_drive(lv)
    moc = _luot(lv, that)
    cho_p = moc.with_suffix(".cho")
    an_toan.kiem_lien_ket(cho_p)
    dang_do, bam_cho = _dang_do(moc)
    can(dang_do, "không có lượt dở")
    cho, _, _ = dang_do
    goc, bang = _doc_luot(lv, that, cho)
    tep_chinh = that / CHINH
    an_toan.kiem_lien_ket(tep_chinh)
    mau, _ = dung(goc, json.loads(bang))
    # Thư mục POSIX thường có nhiều liên kết cứng. Hai gốc đã resolve ở main.
    for thu in (that / "memory", lv / "sao-luu"):
        can(thu.resolve() == thu, f"từ chối dời qua thư mục liên kết: {thu}")
        nc.ngoai_drive(thu)
    # Kiểm lại cả hai mốc trước mỗi lần dời và lần cuối trước khi bỏ mốc chờ.
    mau.pop(CHINH)
    vua_doi = None
    for ten in [*mau, None]:
        try:
            can(nc.bam(doc(tep_chinh)) == nc.bam(goc),
                "MEMORY.md đã khác bản sao lưu, không thể bỏ lượt dở; đối chiếu bản sao lưu rồi dùng lap --tiep hoặc xử lý tay")
            can(nc.doc_tep(cho_p)[1] == bam_cho, "mốc chờ vừa bị thay đổi")
        except (OSError, nc.LoiNho):
            if vua_doi:
                an_toan._doi_ten_khong_de(*vua_doi)
            raise
        if vua_doi:
            print(f"Đã dời {vua_doi[1].name} vào {vua_doi[0]}")
            vua_doi = None
        if ten is None:
            break
        chu_de = that / ten
        if not os.path.lexists(chu_de):
            continue
        sao = lv / "sao-luu" / (cho.split()[0].decode() + "-" + chu_de.name)
        bam = nc.bam(mau[ten])
        try:
            # POSIX có thể dừng giữa link và unlink. Chỉ nhận đúng hai tên
            # của cùng tệp, không nhận liên kết ngoài hoặc liên kết mềm.
            da_co = os.path.lexists(sao)
            hai_ten = False
            if da_co:
                a, b = os.lstat(chu_de), os.lstat(sao)
                hai_ten = (a.st_nlink == b.st_nlink == 2 and a.st_ino != 0
                           and (a.st_dev, a.st_ino) == (b.st_dev, b.st_ino)
                           and chu_de.resolve() == chu_de and sao.resolve() == sao)
            if not hai_ten:
                an_toan.kiem_lien_ket(chu_de)
                an_toan.kiem_lien_ket(sao)
            can(chu_de.is_file() and ten.casefold() not in goc.decode().casefold()
                and nc.bam(doc(chu_de)) == bam, "chủ đề đã đổi hoặc đang được trỏ tới")
            if not da_co:
                try:
                    an_toan._doi_ten_khong_de(chu_de, sao)
                except OSError as e:
                    if e.errno != errno.EXDEV and (os.name != "nt" or e.winerror != 17):
                        raise
                    _tao_moi(chu_de, sao, mau[ten])
                else:
                    if nc.bam(doc(sao)) != bam:
                        an_toan._doi_ten_khong_de(sao, chu_de)
                        raise nc.LoiNho("có ghi chen trong lúc dời")
                    # Đầu vòng kế kiểm lại cả hai mốc trước khi xác nhận.
                    vua_doi = sao, chu_de
                    continue
            # Bản chép mới hoặc lượt trước dừng sau khi tạo tên đích.
            can(doc(tep_chinh) == goc and nc.doc_tep(cho_p)[1] == bam_cho, "mốc hoặc MEMORY.md đã đổi")
            can(nc.bam(doc(sao)) == bam, "bản sao lưu khác băm")
            can(nc.bam(doc(chu_de)) == bam, "nguồn đổi trước khi gỡ")
            chu_de.unlink()
        except (OSError, nc.LoiNho):
            print(f"Giữ mốc, đối chiếu {ten} với {sao} và MEMORY.md. Nếu còn trỏ tới tệp, dùng lap --tiep "
                  "với nháp cũ. Nếu không, dời thủ công tệp còn lại ra nơi an toàn rồi chạy lại bo-do.")
            raise
        print(f"Đã dời {ten} vào {sao}")
    cho_p.unlink()
    print("Đã bỏ mốc lượt dở")


def co(that):
    du = doc(that / CHINH)
    n = len(du)
    print(("CẢNH BÁO " if n >= CANH_BAO else "") + f"MEMORY.md {n} byte")
    kiem_co(du, CHINH)
    return int(n >= TOI_DA)


def parser():
    p = argparse.ArgumentParser(description=__doc__)
    sub = p.add_subparsers(dest="lenh", required=True)
    for ten in ("tach", "kiem", "lap", "co", "bo-do"):
        q = sub.add_parser(ten)
        q.add_argument("--that", type=Path, required=True, help="thư mục bot hoặc bản sao")
        if ten != "co":
            q.add_argument("--lam-viec", type=Path)
        if ten in ("tach", "kiem", "lap"):
            q.add_argument("--nhap", type=Path, help="với kiem, bỏ cờ này để kiểm bản đã áp")
        if ten == "tach":
            q.add_argument("--ke-hoach", type=Path, help="JSON các nhóm chuyển, mặc định giữ nguyên tất cả")
        if ten == "lap":
            q.add_argument("--tiep", action="store_true", help="tiếp tục đúng lượt dở với cùng nháp")
            q.add_argument("--mo-phong", action="store_true", help="chỉ dùng bản sao, không gọi Orca")
            q.add_argument("--bot", help="tên thư mục bot [a-z0-9-]")
            q.add_argument("--ten-orca", help="tên hiển thị bot trong Orca (mặc định bằng --bot)")
            q.add_argument("--xac-nhan", action="store_true", help="chỉ sau khi bản nháp đã được duyệt")
    return p


def main(argv=None):
    a = parser().parse_args(argv)
    try:
        that = a.that.resolve()
        if a.lenh == "co":
            return co(that)
        lv = (a.lam_viec or Path(CauHinh().lam_viec)).resolve()
        nhap = (a.nhap or lv / "goi-nho").resolve() if a.lenh != "bo-do" else None
        if a.lenh == "kiem":
            _, tep, chuyen, _ = kiem(that, nhap if a.nhap else lv, a.nhap is not None)
            if not a.nhap:
                can(not _dang_do(_luot(lv, that))[0], "còn lượt dở, dùng lap --tiep")
            print(f"Đạt: {len(tep[CHINH])} byte, chuyển {len(chuyen)} dòng, {len(tep)-1} chủ đề")
            return 0
        # Bản sao thử được đặt trong goi-nho/thu-... nhưng không được dùng chung cây chủ đề.
        if nhap is not None:
            can(not nhap.is_relative_to(that) and not that.is_relative_to(nhap / "memory"),
                "bản nháp và dữ liệu bot phải tách rời")
        can(not lv.is_relative_to(that) and not lv.is_relative_to(BOTS.resolve())
            and (nhap is None or not nhap.is_relative_to(BOTS.resolve())), "thư mục làm việc và nháp phải ngoài bot")
        with nc.giu_khoa(lv, "goi-nho"):
            if a.lenh == "tach":
                tach(that, nhap, json.loads(doc(a.ke_hoach)) if a.ke_hoach else None)
            elif a.lenh == "bo-do":
                bo_do(that, lv)
            else:
                lap(a, that, nhap, lv)
        return 0
    except subprocess.SubprocessError:
        print("LỖI: Orca forget thất bại. Dừng, đối chiếu bản sao lưu trước khi làm tiếp.", file=sys.stderr)
        return 1
    except (OSError, ValueError, nc.LoiNho) as e:
        print(f"LỖI: {e}", file=sys.stderr)
        return e.ma if isinstance(e, nc.LoiNho) else 1


if __name__ == "__main__":
    sys.exit(main())
