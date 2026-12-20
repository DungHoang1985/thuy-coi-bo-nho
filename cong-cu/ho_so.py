"""Hồ sơ theo dự án/việc (việc 2, `docs/THIET-KE-VIEC-2.md`). Ghi CHỈ qua công cụ này; sửa tay bị `kiem` bắt.

Hồ sơ ở `<bot>/memory/ho-so/<du-an>--<viec>.md`, 7 mục: Từ khóa · Mục tiêu · Đã chốt · Đã bác và vì sao · Lỗi đã
mắc · Đang chờ · Nguồn. «Đang chờ» đã xong chuyển NGUYÊN VĂN sang `ho-so/luu-tru/<tên>.md`. Bản kê dòng, khóa và bộ
đệm nguồn đã xác minh ở thư mục làm việc (ổ D, ngoài repo).

    python -I -X utf8 cong-cu/ho_so.py tao <du-an>--<viec> --bot <thư mục bot> --tu-khoa "a, b" --muc-tieu "…"
    … them-chot <tên> --bot … --trich "<nguyên văn>" --ngay YYYY-MM-DD --nguon phien:<khóa> [--thay-cho C-1]
    … them-chot <tên> --bot … --trich "<phương án>" --cau "<câu hỏi>" --ngay … --nguon hoi:<khóa>:<uuid>
    … them-bac <tên> --bot … --phuong-an "…" --boi "<ai>" --ngay … --ly-do "…" --nguon … [--mo-lai B-1]
    … them-cho <tên> --bot … --noi-dung "…" --ngay … [--suy-ra]
    … xong-cho <tên> D-1 --bot … --ngay … [--ghi-chu "…"]
    … them-loi <tên> --bot … --noi-dung "…" --nguon phien:<khóa>
    … xem <tên> --bot … [--luu-tru]
    … kiem [<tên>] --bot … [--kiem-mang]          (không tên: mọi hồ sơ)
    … khoi-tao-lai <tên> --bot … --xac-nhan       (chỉ sau khi khôi phục từ bản sao Drive)

Mã thoát: 0 đạt, 1 vi phạm hay lỗi đọc, 2 sai đối số. Chung cho mọi lệnh: --lam-viec, --chi-muc <tệp>,
--nguon-phien <thư mục> (phép thử dùng chỉ mục và tệp phiên giả), --hom-nay YYYY-MM-DD (phép thử).
"""
import argparse
import os
import re
import sys
from datetime import datetime
from pathlib import Path

GOC = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(GOC))
import nho_chung as nc  # noqa: E402
from chung import VN, CauHinh  # noqa: E402

TOI_DA_DONG = 400
MUC = [("tu-khoa", "Từ khóa"), ("muc-tieu", "Mục tiêu"), ("chot", "Đã chốt"), ("bac", "Đã bác và vì sao"),
       ("loi", "Lỗi đã mắc"), ("cho", "Đang chờ"), ("nguon", "Nguồn")]
TIEN_TO = {"tu-khoa": "K", "muc-tieu": "M", "chot": "C", "bac": "B", "loi": "L", "cho": "D", "nguon": "N"}
CHO_PHEP_CHUYEN = {"cho": "luu-tru"}  # chỉ Đang chờ đã xong; Đã chốt, Đã bác cấm chuyển
_NGAY = r"(?P<ngay>\d{4}-\d{2}-\d{2})"
_TU_DO = r"[^—«»\[\]\n]+?"  # chữ tự do: không «—», «», [] (để tách trường không nhập nhằng)
MAU_DONG = {
    "tu-khoa": re.compile(rf"- K-(?P<so>\d+) (?P<noi>{_TU_DO})"),
    "muc-tieu": re.compile(rf"- M-(?P<so>\d+) \[SUY RA\] (?P<noi>{_TU_DO})"),
    "chot": re.compile(rf"- C-(?P<so>\d+) \[NGƯỜI DÙNG\] «(?P<trich>[^«»\n]+)» — {_NGAY} — (?P<nguon>\S+)"
                       r"(?: — câu «(?P<cau>[^«»\n]+)»)?(?: \[THAY CHO C-(?P<thay>\d+)\])?"),
    "bac": re.compile(rf"- B-(?P<so>\d+) (?:\[MỞ LẠI B-(?P<mo>\d+)\] )?(?P<pa>{_TU_DO}) — "
                      rf"(?P<dt>bác|mở) bởi (?P<ai>{_TU_DO}) {_NGAY} vì (?P<ly_do>{_TU_DO}) — (?P<nguon>\S+)"),
    "loi": re.compile(rf"- L-(?P<so>\d+) \[SUY RA\] (?P<noi>{_TU_DO}) — (?P<nguon>phien:\S+)"),
    "cho": re.compile(rf"- D-(?P<so>\d+) (?:\[SUY RA\] )?(?P<noi>{_TU_DO}) — {_NGAY}"),
    "nguon": re.compile(r"- N-(?P<so>\d+) (?P<nguon>\S+)"),
}
MAU_XONG = re.compile(rf"- X-(?P<so>\d+) xong D-(?P<d>\d+) — {_NGAY}(?: — (?P<ghi>{_TU_DO}))?")


def tieu_de(ten):
    du_an, viec = ten.split("--")
    return f"# Hồ sơ {du_an} / {viec}"


def tieu_de_luu(ten):
    du_an, viec = ten.split("--")
    return f"# Lưu trữ hồ sơ {du_an} / {viec}"


class HoSo:
    """Đường dẫn và trạng thái đọc của một hồ sơ. Mọi đường ghi đều dựng tại đây, dưới `<bot>/memory/ho-so/`."""

    def __init__(self, bot, ten, lam_viec):
        nc.kiem_ten(ten)
        if ten.count("--") != 1:
            raise nc.LoiDoiSo(f"tên hồ sơ phải là <du-an>--<viec> (đúng một «--»): {ten!r}")
        bot = Path(bot)
        nc.kiem_ten(bot.name)
        self.ten, self.lam_viec = ten, Path(lam_viec)
        self.thu_muc = bot / "memory" / "ho-so"
        self.chinh = self.thu_muc / f"{ten}.md"
        self.luu = self.thu_muc / "luu-tru" / f"{ten}.md"
        self.ten_so = f"ho-so--{bot.name}--{ten}"

    def doc(self):
        self.du_chinh, self.bam_chinh = nc.doc_tep(self.chinh)
        self.du_luu, self.bam_luu = nc.doc_tep(self.luu)
        co = self.du_chinh is not None or self.du_luu is not None
        self.so, self.bam_so = nc.doc_so(self.lam_viec, self.ten_so, co)
        if self.so is not None and self.so.get("goc") != str(self.thu_muc.resolve()):
            raise nc.LoiNho(f"bản kê {self.ten_so} thuộc thư mục khác: {self.so.get('goc')}")
        return self

    def dong(self):
        return {"chinh": nc.cac_dong(self.du_chinh), "luu-tru": nc.cac_dong(self.du_luu)}


# ---------------------------------------------------------------- phân tích
def phan_muc(dong_chinh):
    """[(mục, dòng)] theo tiêu đề mục, kèm [lỗi cấu trúc]. Dòng đầu là tiêu đề hồ sơ (mục 'dau')."""
    ra, loi, muc_hien = [], [], None
    tieu = {f"## {nhan}": m for m, nhan in MUC}
    thu_tu = []
    for d in dong_chinh:
        if d.startswith("# ") and not ra:
            ra.append(("dau", d))
        elif d in tieu:
            muc_hien = tieu[d]
            thu_tu.append(muc_hien)
            ra.append(("dau", d))
        elif muc_hien is None:
            loi.append(f"dòng nằm ngoài mục: {d[:80]}")
        else:
            ra.append((muc_hien, d))
    if thu_tu != [m for m, _ in MUC]:
        loi.append("thiếu, lặp hay đảo thứ tự tiêu đề mục (cần đủ 7 mục theo thứ tự)")
    return ra, loi


def kiem_dang(ho, hom_nay):
    """Kiểm định dạng và tham chiếu, chưa kiểm nguồn. Trả ([lỗi], [cảnh báo], {mục: [(match, dòng)]})."""
    loi, canh = [], []
    cac, l2 = phan_muc(nc.cac_dong(ho.du_chinh)) if ho.du_chinh is not None else ([], ["thiếu tệp hồ sơ chính"])
    loi += l2
    theo_muc = {m: [] for m, _ in MUC}
    so_da = {}
    for muc, d in cac:
        if muc == "dau":
            continue
        if "[SUY RA]" in d and muc not in ("muc-tieu", "cho", "loi"):
            loi.append(f"[SUY RA] không được ở mục {dict(MUC)[muc]}: {d[:80]}")
            continue
        if "[NGƯỜI DÙNG]" in d and muc != "chot":
            loi.append(f"[NGƯỜI DÙNG] chỉ dùng ở Đã chốt: {d[:80]}")
            continue
        m = MAU_DONG[muc].fullmatch(d)
        if not m:
            loi.append(f"dòng sai dạng ở mục {dict(MUC)[muc]}: {d[:100]}")
            continue
        ma = f"{TIEN_TO[muc]}-{m['so']}"
        if ma in so_da:
            loi.append(f"mã dòng lặp: {ma}")
        so_da[ma] = m
        if "ngay" in m.re.groupindex and m["ngay"]:
            try:
                nc.doc_ngay(m["ngay"], hom_nay)
            except nc.LoiDoiSo as e:
                loi.append(f"{ma}: {e}")
        theo_muc[muc].append((m, d))
    for m, _ in theo_muc["chot"]:
        if m["thay"] and not (f"C-{m['thay']}" in so_da and int(m["thay"]) < int(m["so"])):
            loi.append(f"C-{m['so']}: THAY CHO C-{m['thay']} không trỏ tới dòng Đã chốt có trước")
    for m, _ in theo_muc["bac"]:
        if bool(m["mo"]) != (m["dt"] == "mở"):
            loi.append(f"B-{m['so']}: dòng mở lại phải ghi «mở bởi», dòng bác ghi «bác bởi»")
        if m["mo"] and not (f"B-{m['mo']}" in so_da and int(m["mo"]) < int(m["so"])):
            loi.append(f"B-{m['so']}: MỞ LẠI B-{m['mo']} không trỏ tới dòng Đã bác có trước")
    if ho.du_luu is not None:
        dl = nc.cac_dong(ho.du_luu)
        if not dl or dl[0] != tieu_de_luu(ho.ten):
            loi.append("tệp lưu trữ thiếu tiêu đề")
        for d in dl[1:]:
            if not (MAU_DONG["cho"].fullmatch(d) or MAU_XONG.fullmatch(d)):
                loi.append(f"lưu trữ: chỉ nhận dòng Đang chờ đã xong và dòng «xong»: {d[:80]}")
    if len(nc.cac_dong(ho.du_chinh)) > TOI_DA_DONG:
        canh.append(f"hồ sơ quá {TOI_DA_DONG} dòng: nên tách việc (công cụ không tự cắt)")
    return loi, canh, theo_muc


def kiem_nguon_chot(m, ch, hom_nay):
    """Nguồn của một dòng Đã chốt (chế độ ngoại tuyến, trừ khi ch.kiem_mang). Trả (lỗi | None, cảnh báo | None)."""
    try:
        loai, d = nc.phan_tich_nguon(m["nguon"])
        ngay = nc.doc_ngay(m["ngay"], hom_nay)
    except nc.LoiDoiSo as e:
        return str(e), None
    if loai != "hoi" and m["cau"]:
        return "«câu» chỉ dùng với nguồn hoi:", None
    if loai == "phien":
        return nc.kiem_trich_phien(d["khoa"], m["trich"], ngay, ch.chi_muc, ch.nguon_phien, hom_nay)
    if loai == "hoi":
        if not m["cau"]:
            return "nguồn hoi: cần kèm «câu» (câu hỏi hay tiêu đề câu hỏi)", None
        kq = nc.kiem_hoi(d["khoa"], d["uuid"], m["cau"], m["trich"], ch.nguon_phien)
        if kq == "vang":  # tệp phiên gốc đã bị dọn: dựa vào lần xác minh lúc ghi
            if nc.da_xac_minh(ch.lam_viec, m["nguon"], _trich_hoi(m["cau"], m["trich"])):
                return None, None
            return f"không còn tệp phiên {d['khoa']} và chưa có bản xác minh lúc ghi", None
        return kq, None
    if ch.kiem_mang:
        loi = nc.kiem_mang(loai, d, m["trich"], ch.chay_gh)
        if loi is None:
            nc.luu_xac_minh(ch.lam_viec, m["nguon"], m["trich"])
        return loi, None
    if not nc.du_dai(m["trich"]):
        return "trích đoạn quá ngắn", None
    if nc.da_xac_minh(ch.lam_viec, m["nguon"], m["trich"]):
        return None, None
    return f"nguồn {m['nguon']}: trích đoạn chưa xác minh hay khác băm đã lưu (chạy lại với --kiem-mang)", None


def _trich_hoi(cau, pa):
    return f"{nc.chuan(cau)}\n{nc.chuan(pa)}"


def kiem_nguon_khac(muc, m, ch, hom_nay):
    """Nguồn không kèm trích đoạn (Đã bác, Lỗi đã mắc): đúng dạng; phien: phải có thật hay còn ân hạn."""
    try:
        loai, d = nc.phan_tich_nguon(m["nguon"])
    except nc.LoiDoiSo as e:
        return str(e), None
    if loai in ("phien", "hoi"):
        ngay = nc.doc_ngay(m["ngay"], hom_nay) if m.re.groupindex.get("ngay") else None
        return nc.phien_co_that(d["khoa"], ngay, ch.chi_muc, ch.nguon_phien, hom_nay)
    return None, None


def kiem_day_du(ho, ch, hom_nay, nguon=True):
    """Toàn bộ phép kiểm một hồ sơ. Trả ([lỗi], [cảnh báo])."""
    loi, canh = [], []
    if ho.so is None:
        return ["chưa có hồ sơ"], []
    td = nc.trang_thai_ghi_do(ho.so)
    if td is False:
        return ["lượt ghi trước bị ngắt và tệp bị sửa chen: xử lý tay"], []
    if td:
        canh.append("lượt ghi trước bị ngắt (tệp ở trạng thái do công cụ tạo): lệnh ghi kế tiếp sẽ hoàn tất")
        return loi, canh
    loi += nc.kiem_so(ho.so, ho.dong(), CHO_PHEP_CHUYEN)
    l2, c2, theo_muc = kiem_dang(ho, hom_nay)
    loi += l2
    canh += c2
    if nguon:
        for muc, ds in theo_muc.items():
            for m, _ in ds:
                if muc == "chot":
                    e, c = kiem_nguon_chot(m, ch, hom_nay)
                elif muc in ("bac", "loi"):
                    e, c = kiem_nguon_khac(muc, m, ch, hom_nay)
                else:
                    continue
                ma = f"{TIEN_TO[muc]}-{m['so']}"
                loi += [f"{ma}: {e}"] if e else []
                canh += [f"{ma}: {c}"] if c else []
    return loi, canh


# ---------------------------------------------------------------- ghi
def _ma_ke(so, muc):
    """Số kế tiếp cho tiền tố của mục: lớn nhất trong bản kê (cả dòng đã chuyển lưu trữ) cộng một, không tái dùng."""
    tt = TIEN_TO.get(muc, "X")
    n = [int(e["ma"].split("-")[1]) for e in so["dong"] if e.get("ma", "").startswith(tt + "-")]
    return max(n, default=0) + 1


def _chu_tu_do(ten, s):
    s = " ".join((s or "").split())
    if not s or re.search(r"[—«»\[\]]", s):
        raise nc.LoiDoiSo(f"--{ten}: không được rỗng hay chứa «—», «», [ ]")
    return s


def _nguyen_van(ten, s):
    """Trích đoạn nguyên văn: giữ đúng chữ (chỉ gộp khoảng trắng), chỉ cấm «» và xuống dòng."""
    s = " ".join((s or "").split())
    if not s or re.search(r"[«»]", s):
        raise nc.LoiDoiSo(f"--{ten}: không được rỗng hay chứa «»")
    return s


def _ghi(ho, cac_dong_chinh, cac_dong_luu, so_moi_dong):
    """Ghi tệp chính (và lưu trữ nếu đổi) cùng bản kê mới qua nhật ký ý định."""
    tep = []
    moi = ("\n".join(cac_dong_chinh) + "\n").encode("utf-8")
    if moi != ho.du_chinh:
        tep.append((ho.chinh, moi, ho.bam_chinh))
    if cac_dong_luu is not None:
        luu = ("\n".join(cac_dong_luu) + "\n").encode("utf-8")
        if luu != ho.du_luu:
            tep.insert(0, (ho.luu, luu, ho.bam_luu))  # lưu trữ trước: ngắt giữa chừng thì dòng có ở cả hai, không mất
    so_moi = {"phien_ban": nc.PHIEN_BAN_SO, "ten": ho.ten, "goc": str(ho.thu_muc.resolve()), "dong": so_moi_dong}
    nc.ghi_co_ban_ke(ho.lam_viec, ho.ten_so, ho.so, ho.bam_so, so_moi, tep)


def _them_dong(ho, muc, dong, nguon=None):
    """Chèn `dong` cuối mục, thêm nguồn mới vào mục Nguồn; trả (dòng chính mới, bản kê mới)."""
    cac, _ = phan_muc(nc.cac_dong(ho.du_chinh))
    so_dong = list(ho.so["dong"])
    them = [(muc, dong)]
    if nguon and not any(m == "nguon" and d.split(" ", 2)[2] == nguon for m, d in cac):
        so_n = _ma_ke({"dong": so_dong}, "nguon")
        them.append(("nguon", f"- N-{so_n} {nguon}"))
    for m, d in them:
        cuoi = max(i for i, (mm, dd) in enumerate(cac) if mm == m or dd == f"## {dict(MUC)[m]}")
        cac.insert(cuoi + 1, (m, d))
        so_dong.append({"tep": "chinh", "bam": nc.bam_dong(d), "muc": m, "ma": d.split(" ")[1]})
    return [d for _, d in cac], so_dong


def _mo_de_ghi(ch, ten):
    """Đọc hồ sơ, hoàn tất lượt ghi dở, kiểm bản kê và định dạng (chưa kiểm nguồn) trước khi ghi."""
    ho = HoSo(ch.bot, ten, ch.lam_viec).doc()
    if ho.so is None:
        raise nc.LoiNho(f"chưa có hồ sơ {ten}: chạy `tao` trước")
    ho.so, ho.bam_so, xong = nc.hoan_tat_ghi_do(ch.lam_viec, ho.ten_so, ho.so, ho.bam_so)
    if xong:
        print("đã hoàn tất lượt ghi bị ngắt trước đó")
        so, bam_so = ho.so, ho.bam_so
        ho.doc()
        ho.so, ho.bam_so = so, bam_so
    loi, _ = kiem_day_du(ho, ch, ch.hom_nay, nguon=False)
    if loi:
        raise nc.LoiNho("hồ sơ không qua kiểm, chưa ghi:\n  " + "\n  ".join(loi))
    return ho


def lenh_tao(ch, a):
    ho = HoSo(ch.bot, a.ten, ch.lam_viec).doc()
    if ho.du_chinh is not None or ho.du_luu is not None or ho.so is not None:
        raise nc.LoiNho(f"hồ sơ {a.ten} đã có")
    tu_khoa, muc_tieu = _chu_tu_do("tu-khoa", a.tu_khoa), _chu_tu_do("muc-tieu", a.muc_tieu)
    dong = [tieu_de(a.ten)]
    so = []
    for muc, nhan in MUC:
        dong.append(f"## {nhan}")
        so.append({"tep": "chinh", "bam": nc.bam_dong(dong[-1]), "muc": "dau", "ma": "dau"})
        x = {"tu-khoa": f"- K-1 {tu_khoa}", "muc-tieu": f"- M-1 [SUY RA] {muc_tieu}"}.get(muc)
        if x:
            dong.append(x)
            so.append({"tep": "chinh", "bam": nc.bam_dong(x), "muc": muc, "ma": x.split(" ")[1]})
    so.insert(0, {"tep": "chinh", "bam": nc.bam_dong(dong[0]), "muc": "dau", "ma": "dau"})
    with nc.giu_khoa(ch.lam_viec, ho.ten_so):
        ho.doc()
        if ho.du_chinh is not None or ho.so is not None:
            raise nc.LoiNho(f"hồ sơ {a.ten} đã có")
        _ghi(ho, dong, None, so)
    print(f"đã tạo {ho.chinh}")


def lenh_them_chot(ch, a):
    trich = _nguyen_van("trich", a.trich)
    loai, _ = nc.phan_tich_nguon(a.nguon)
    nc.doc_ngay(a.ngay, ch.hom_nay)
    cau = _nguyen_van("cau", a.cau) if a.cau else None
    if (loai == "hoi") != bool(cau):
        raise nc.LoiDoiSo("--cau bắt buộc với nguồn hoi: và chỉ dùng với nguồn đó")
    with nc.giu_khoa(ch.lam_viec, HoSo(ch.bot, a.ten, ch.lam_viec).ten_so):
        ho = _mo_de_ghi(ch, a.ten)
        so = _ma_ke(ho.so, "chot")
        thay = ""
        if a.thay_cho:
            if not re.fullmatch(r"C-\d+", a.thay_cho):
                raise nc.LoiDoiSo("--thay-cho dạng C-<số>")
            if not any(e.get("ma") == a.thay_cho for e in ho.so["dong"]):
                raise nc.LoiNho(f"không có {a.thay_cho} để thay")
            thay = f" [THAY CHO {a.thay_cho}]"
        dong = (f"- C-{so} [NGƯỜI DÙNG] «{trich}» — {a.ngay} — {a.nguon}" + (f" — câu «{cau}»" if cau else "")
                + thay)
        m = MAU_DONG["chot"].fullmatch(dong)
        ch_ghi = ch.ban_ghi()  # lúc ghi: nguồn mạng kiểm trực tuyến
        loi, canh = kiem_nguon_chot(m, ch_ghi, ch.hom_nay)
        if loi:
            raise nc.LoiNho(f"không nhận Đã chốt: {loi}")
        if loai == "hoi":
            nc.luu_xac_minh(ch.lam_viec, a.nguon, _trich_hoi(cau, trich))
        dong_chinh, so_dong = _them_dong(ho, "chot", dong, a.nguon)
        _ghi(ho, dong_chinh, None, so_dong)
    print(f"đã thêm C-{so}" + (f" (cảnh báo: {canh})" if canh else ""))


def lenh_them_bac(ch, a):
    pa, ai, ly_do = (_chu_tu_do(k, v) for k, v in (("phuong-an", a.phuong_an), ("boi", a.boi), ("ly-do", a.ly_do)))
    nc.phan_tich_nguon(a.nguon)
    nc.doc_ngay(a.ngay, ch.hom_nay)
    with nc.giu_khoa(ch.lam_viec, HoSo(ch.bot, a.ten, ch.lam_viec).ten_so):
        ho = _mo_de_ghi(ch, a.ten)
        so = _ma_ke(ho.so, "bac")
        mo = ""
        if a.mo_lai:
            if not re.fullmatch(r"B-\d+", a.mo_lai):
                raise nc.LoiDoiSo("--mo-lai dạng B-<số>")
            if not any(e.get("ma") == a.mo_lai for e in ho.so["dong"]):
                raise nc.LoiNho(f"không có {a.mo_lai} để mở lại")
            mo = f"[MỞ LẠI {a.mo_lai}] "
        dong = f"- B-{so} {mo}{pa} — {'mở' if mo else 'bác'} bởi {ai} {a.ngay} vì {ly_do} — {a.nguon}"
        m = MAU_DONG["bac"].fullmatch(dong)
        if not m:
            raise nc.LoiDoiSo("dòng Đã bác sai dạng")
        loi, canh = kiem_nguon_khac("bac", m, ch, ch.hom_nay)
        if loi:
            raise nc.LoiNho(f"không nhận Đã bác: {loi}")
        dong_chinh, so_dong = _them_dong(ho, "bac", dong, a.nguon)
        _ghi(ho, dong_chinh, None, so_dong)
    print(f"đã thêm B-{so}" + (f" (cảnh báo: {canh})" if canh else ""))


def lenh_them_cho(ch, a):
    noi = _chu_tu_do("noi-dung", a.noi_dung)
    nc.doc_ngay(a.ngay, ch.hom_nay)
    with nc.giu_khoa(ch.lam_viec, HoSo(ch.bot, a.ten, ch.lam_viec).ten_so):
        ho = _mo_de_ghi(ch, a.ten)
        so = _ma_ke(ho.so, "cho")
        dong = f"- D-{so} {'[SUY RA] ' if a.suy_ra else ''}{noi} — {a.ngay}"
        dong_chinh, so_dong = _them_dong(ho, "cho", dong)
        _ghi(ho, dong_chinh, None, so_dong)
    print(f"đã thêm D-{so}")


def lenh_them_loi(ch, a):
    noi = _chu_tu_do("noi-dung", a.noi_dung)
    loai, _ = nc.phan_tich_nguon(a.nguon)
    if loai != "phien":
        raise nc.LoiDoiSo("Lỗi đã mắc (dạng tạm trước việc 5) cần nguồn phien:<khóa>")
    with nc.giu_khoa(ch.lam_viec, HoSo(ch.bot, a.ten, ch.lam_viec).ten_so):
        ho = _mo_de_ghi(ch, a.ten)
        so = _ma_ke(ho.so, "loi")
        dong = f"- L-{so} [SUY RA] {noi} — {a.nguon}"
        loi, canh = kiem_nguon_khac("loi", MAU_DONG["loi"].fullmatch(dong), ch, ch.hom_nay)
        if loi:
            raise nc.LoiNho(f"không nhận Lỗi đã mắc: {loi}")
        dong_chinh, so_dong = _them_dong(ho, "loi", dong, a.nguon)
        _ghi(ho, dong_chinh, None, so_dong)
    print(f"đã thêm L-{so}")


def lenh_xong_cho(ch, a):
    if not re.fullmatch(r"D-\d+", a.ma):
        raise nc.LoiDoiSo("mã dòng Đang chờ dạng D-<số>")
    nc.doc_ngay(a.ngay, ch.hom_nay)
    ghi = _chu_tu_do("ghi-chu", a.ghi_chu) if a.ghi_chu else None
    with nc.giu_khoa(ch.lam_viec, HoSo(ch.bot, a.ten, ch.lam_viec).ten_so):
        ho = _mo_de_ghi(ch, a.ten)
        cac, _ = phan_muc(nc.cac_dong(ho.du_chinh))
        vt = [i for i, (m, d) in enumerate(cac) if m == "cho" and d.split(" ")[1] == a.ma]
        if not vt:
            raise nc.LoiNho(f"không có {a.ma} trong Đang chờ")
        _, dong = cac.pop(vt[0])
        so_x = _ma_ke(ho.so, "xong")
        xong = f"- X-{so_x} xong {a.ma} — {a.ngay}" + (f" — {ghi}" if ghi else "")
        luu = nc.cac_dong(ho.du_luu) or [tieu_de_luu(ho.ten)]
        so_dong = []
        if ho.du_luu is None:
            so_dong.append({"tep": "luu-tru", "bam": nc.bam_dong(luu[0]), "muc": "dau", "ma": "dau-luu"})
        luu += [dong, xong]  # chuyển NGUYÊN VĂN
        for e in ho.so["dong"]:
            if e.get("ma") == a.ma and e["tep"] == "chinh":
                e = dict(e, tep="luu-tru")
            so_dong.append(e)
        so_dong.append({"tep": "luu-tru", "bam": nc.bam_dong(xong), "muc": "xong", "ma": f"X-{so_x}"})
        _ghi(ho, [d for _, d in cac], luu, so_dong)
    print(f"đã chuyển {a.ma} sang lưu trữ")


def lenh_kiem(ch, a):
    ten = [a.ten] if a.ten else sorted(p.stem for p in (Path(ch.bot) / "memory" / "ho-so").glob("*.md"))
    ma = 0
    for t in ten:
        try:
            ho = HoSo(ch.bot, t, ch.lam_viec).doc()
            loi, canh = kiem_day_du(ho, ch, ch.hom_nay)
        except nc.LoiNho as e:
            loi, canh = [str(e)], []
        for c in canh:
            print(f"{t}: cảnh báo: {c}")
        for e in loi:
            print(f"{t}: LỖI: {e}")
        print(f"{t}: {'đạt' if not loi else 'KHÔNG ĐẠT'}")
        ma = max(ma, 1 if loi else 0)
    return ma


def hieu_luc(theo_muc):
    """({mã Đã chốt bị thay: mã thay}, {mã Đã bác được mở lại: mã mở})."""
    thay = {f"C-{m['thay']}": f"C-{m['so']}" for m, _ in theo_muc["chot"] if m["thay"]}
    mo = {f"B-{m['mo']}": f"B-{m['so']}" for m, _ in theo_muc["bac"] if m["mo"]}
    return thay, mo


def lenh_xem(ch, a):
    ho = HoSo(ch.bot, a.ten, ch.lam_viec).doc()
    loi, _ = kiem_day_du(ho, ch, ch.hom_nay, nguon=False)
    if loi:
        print("CẢNH BÁO: hồ sơ không qua kiểm, đọc thận trọng:\n  " + "\n  ".join(loi))
    if ho.du_chinh is None:
        return 1
    _, _, theo_muc = kiem_dang(ho, ch.hom_nay)
    thay, mo = hieu_luc(theo_muc)
    cac, _ = phan_muc(nc.cac_dong(ho.du_chinh))
    for muc, d in cac:
        ma = d.split(" ")[1] if muc != "dau" else ""
        if muc == "chot" and ma in thay:
            continue  # chỉ hiện dòng còn hiệu lực
        print(d + (f"   (đã mở lại bởi {mo[ma]})" if muc == "bac" and ma in mo else ""))
        if d == "## Đã chốt" and thay:
            print("  (không còn hiệu lực: " + ", ".join(f"{c} bị thay bởi {m}" for c, m in sorted(thay.items())) + ")")
    if a.luu_tru and ho.du_luu is not None:
        print()
        print(ho.du_luu.decode("utf-8").rstrip("\n"))
    return 1 if loi else 0


def lenh_khoi_tao_lai(ch, a):
    if not a.xac_nhan:
        raise nc.LoiDoiSo("khoi-tao-lai cần --xac-nhan (chỉ chạy sau khi khôi phục hồ sơ từ bản sao Drive)")
    ho = HoSo(ch.bot, a.ten, ch.lam_viec)
    with nc.giu_khoa(ch.lam_viec, ho.ten_so):
        ho.du_chinh, ho.bam_chinh = nc.doc_tep(ho.chinh)
        ho.du_luu, ho.bam_luu = nc.doc_tep(ho.luu)
        if ho.du_chinh is None:
            raise nc.LoiNho("không có tệp hồ sơ để dựng bản kê")
        cac, loi = phan_muc(nc.cac_dong(ho.du_chinh))
        if loi:
            raise nc.LoiNho("hồ sơ sai cấu trúc, không dựng bản kê: " + "; ".join(loi))
        so = [{"tep": "chinh", "bam": nc.bam_dong(d), "muc": m, "ma": d.split(" ")[1] if m != "dau" else "dau"}
              for m, d in cac]
        for d in nc.cac_dong(ho.du_luu):
            muc = "cho" if MAU_DONG["cho"].fullmatch(d) else "xong" if MAU_XONG.fullmatch(d) else "dau"
            so.append({"tep": "luu-tru", "bam": nc.bam_dong(d), "muc": muc,
                       "ma": d.split(" ")[1] if muc != "dau" else "dau-luu"})
        _, bam_so = nc.doc_tep(nc.duong_so(ch.lam_viec, ho.ten_so))
        moi = {"phien_ban": nc.PHIEN_BAN_SO, "ten": ho.ten, "goc": str(ho.thu_muc.resolve()), "dong": so}
        nc.ghi_an_toan(nc.duong_so(ch.lam_viec, ho.ten_so), nc._json_bytes(moi), bam_so)
    print(f"đã dựng lại bản kê {ho.ten_so} từ nội dung hiện tại ({len(so)} dòng)")


class Chung:
    """Tham số chung của một lần chạy."""

    def __init__(self, a, chay_gh=None):
        self.bot = a.bot
        self.lam_viec = Path(a.lam_viec or CauHinh().lam_viec)
        self.chi_muc = a.chi_muc or str(self.lam_viec / "chi-muc.db")
        self.nguon_phien = a.nguon_phien
        self.kiem_mang = getattr(a, "kiem_mang", False)
        self.hom_nay = nc.doc_ngay(a.hom_nay, datetime.now(VN).date()) if a.hom_nay else datetime.now(VN).date()
        self.chay_gh = chay_gh or nc._chay_gh

    def ban_ghi(self):
        """Bản dùng lúc ghi: nguồn mạng luôn kiểm trực tuyến."""
        b = object.__new__(Chung)
        b.__dict__ = dict(self.__dict__, kiem_mang=True)
        return b


def tao_parser():
    p = argparse.ArgumentParser(description="Hồ sơ theo dự án/việc (việc 2)")
    con = p.add_subparsers(dest="lenh", required=True)

    def lenh(ten, can_ten=True):
        q = con.add_parser(ten)
        if can_ten:
            q.add_argument("ten")
        q.add_argument("--bot", required=True, help="thư mục bot (chứa memory/)")
        q.add_argument("--lam-viec")
        q.add_argument("--chi-muc")
        q.add_argument("--nguon-phien")
        q.add_argument("--hom-nay")
        return q

    q = lenh("tao")
    q.add_argument("--tu-khoa", required=True)
    q.add_argument("--muc-tieu", required=True)
    q = lenh("them-chot")
    for x in ("--trich", "--ngay", "--nguon"):
        q.add_argument(x, required=True)
    q.add_argument("--cau")
    q.add_argument("--thay-cho")
    q = lenh("them-bac")
    for x in ("--phuong-an", "--boi", "--ngay", "--ly-do", "--nguon"):
        q.add_argument(x, required=True)
    q.add_argument("--mo-lai")
    q = lenh("them-cho")
    q.add_argument("--noi-dung", required=True)
    q.add_argument("--ngay", required=True)
    q.add_argument("--suy-ra", action="store_true")
    q = lenh("xong-cho")
    q.add_argument("ma")
    q.add_argument("--ngay", required=True)
    q.add_argument("--ghi-chu")
    q = lenh("them-loi")
    q.add_argument("--noi-dung", required=True)
    q.add_argument("--nguon", required=True)
    q = lenh("xem")
    q.add_argument("--luu-tru", action="store_true")
    q = lenh("kiem", can_ten=False)
    q.add_argument("ten", nargs="?")
    q.add_argument("--kiem-mang", action="store_true")
    q = lenh("khoi-tao-lai")
    q.add_argument("--xac-nhan", action="store_true")
    return p


LENH = {"tao": lenh_tao, "them-chot": lenh_them_chot, "them-bac": lenh_them_bac, "them-cho": lenh_them_cho,
        "xong-cho": lenh_xong_cho, "them-loi": lenh_them_loi, "xem": lenh_xem, "kiem": lenh_kiem,
        "khoi-tao-lai": lenh_khoi_tao_lai}


def main(argv=None, chay_gh=None):
    a = tao_parser().parse_args(argv)  # sai đối số: argparse thoát mã 2
    try:
        ch = Chung(a, chay_gh)
        return LENH[a.lenh](ch, a) or 0
    except nc.LoiNho as e:
        print(f"{'SAI ĐỐI SỐ' if e.ma == 2 else 'LỖI'}: {e}", file=sys.stderr)
        return e.ma


if __name__ == "__main__":
    sys.exit(main())
