"""Việc 2: hồ sơ theo việc, phần chung (nho_chung) và sao lưu thư mục nhớ (chep_nho).

Mọi chữ là câu tự đặt; mã phiên giả dùng tiền tố 00000000-0000-4000-8000-. Mỗi bất biến có đối chứng cố ý sai
(fixture `sai`): ca sai đảo kỳ vọng, phải trượt bằng AssertionError.
"""
import json
import os
import subprocess
import sys
import tarfile
from datetime import date, datetime
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).parent / "cong-cu"))
import chep_nho  # noqa: E402
import dot_bien  # noqa: E402
import chi_muc  # noqa: E402
import ho_so  # noqa: E402
import nho_chung as nc  # noqa: E402
from test_bat_bien import sai  # noqa: E402,F401

U = "00000000-0000-4000-8000-"
K1 = f"claude/du-an-gia/{U}000000000001.jsonl"
K2 = f"claude/du-an-gia/{U}000000000002.jsonl"
K_MOI = f"claude/du-an-gia/{U}000000000009.jsonl"  # phiên chưa vào chỉ mục, không có trên máy
CAU_1 = "chúng ta bỏ phương án dùng máy chủ riêng cho bản thử"
CAU_2 = "giữ nguyên cách đặt tên tệp theo ngày tháng như cũ"
HOM_NAY = "2026-06-15"
TEN = "du-an-thu--viec-mot"


def _tin_cl(chu, uid, ts="2026-06-14T03:00:00Z"):
    return json.dumps({"type": "user", "entrypoint": "claude-desktop", "origin": {"kind": "human"}, "uuid": uid, "timestamp": ts,
                       "message": {"role": "user", "content": chu}}, ensure_ascii=False) + "\n"


class Moi:
    """Môi trường giả: bot, thư mục làm việc, chỉ mục giả, tệp phiên giả."""

    def __init__(self, tmp, capsys):
        self.tmp, self.capsys = tmp, capsys
        self.bot = tmp / "bot-thu"
        (self.bot / "memory").mkdir(parents=True)
        self.lv = tmp / "lv"
        self.db = self.lv / "chi-muc.db"
        self.phien = tmp / "phien"
        db = chi_muc.mo_db(str(self.db))
        db.executemany("INSERT INTO tin(uuid,khoa,ts,goc,kd,nguon) VALUES(?,?,?,?,?,?)", [
            ("a1", K1, "2026-06-14T03:00:00Z", CAU_1, "", chi_muc.NGUOI),
            ("a2", K2, "2026-06-14T04:00:00Z", CAU_2, "", chi_muc.NGUOI)])
        db.commit()
        db.close()
        self.gh = {}

    def chay_gh(self, doi_so):
        duong = doi_so[-1]
        return subprocess.CompletedProcess(doi_so, 0 if duong in self.gh else 1,
                                           json.dumps(self.gh.get(duong)), "không có (giả)")

    def chay(self, *args, hom_nay=HOM_NAY):
        lenh, rest = args[0], list(args[1:])
        argv = [lenh, *rest, "--bot", str(self.bot), "--lam-viec", str(self.lv), "--chi-muc", str(self.db),
                "--nguon-phien", str(self.phien), "--hom-nay", hom_nay]
        self.capsys.readouterr()
        ma = ho_so.main(argv, chay_gh=self.chay_gh)
        self.ra = "".join(self.capsys.readouterr())
        return ma

    def tao(self, ten=TEN):
        assert self.chay("tao", ten, "--tu-khoa", "thử, hồ sơ", "--muc-tieu", "dựng hồ sơ mẫu") == 0, self.ra

    @property
    def chinh(self):
        return self.bot / "memory" / "ho-so" / f"{TEN}.md"

    @property
    def luu(self):
        return self.bot / "memory" / "ho-so" / "luu-tru" / f"{TEN}.md"

    def dong(self, p=None):
        return (p or self.chinh).read_text("utf-8").splitlines()

    def viet(self, dong, p=None):
        (p or self.chinh).write_text("\n".join(dong) + "\n", encoding="utf-8")  # sửa tay (giả)

    def phien_tep(self, khoa, noi_dung):
        p = self.phien / khoa
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_text(noi_dung, encoding="utf-8")


@pytest.fixture
def m(tmp_path, capsys, monkeypatch):
    monkeypatch.setenv("BO_NHO_THU", "1")  # cho dùng --chi-muc, --nguon-phien, --hom-nay ở lệnh ghi
    return Moi(tmp_path, capsys)


def _chot(m, trich=CAU_1, ngay="2026-06-14", nguon=f"phien:{K1}", *them, hom_nay=HOM_NAY):
    return m.chay("them-chot", TEN, "--trich", trich, "--ngay", ngay, "--nguon", nguon, *them, hom_nay=hom_nay)


def _bac(m, pa="dùng máy chủ riêng", *them):
    return m.chay("them-bac", TEN, "--phuong-an", pa, "--boi", "người dùng", "--ngay", "2026-06-14",
                  "--ly-do", "tốn kém khi thử", "--nguon", f"phien:{K1}", *them)


# ================================================================ tên, mã thoát
@pytest.mark.parametrize("ten", ["con", "a..b", "Hoa", "có-dấu", "a/b", "", "nul--x", "a_b"])
def test_ten_khong_hop_le(ten, sai):
    try:
        nc.kiem_ten(ten)
        bat = False
    except nc.LoiDoiSo:
        bat = True
    assert bat != sai


def test_ten_dung():
    assert nc.kiem_ten("du-an-1--viec-2") == "du-an-1--viec-2"


def test_ten_ho_so_can_mot_ngan(m, sai):
    assert (m.chay("tao", "khong-co-viec", "--tu-khoa", "a", "--muc-tieu", "b") == 2) != sai


def test_tao_va_kiem(m):
    m.tao()
    assert m.chay("kiem", TEN) == 0, m.ra
    assert m.dong()[0] == "# Hồ sơ du-an-thu / viec-mot"
    assert [d for d in m.dong() if d.startswith("## ")] == [f"## {n}" for _, n in ho_so.MUC]


# ================================================================ nguồn của Đã chốt
def test_chot_dung_phien(m):
    m.tao()
    assert _chot(m) == 0, m.ra
    assert m.chay("kiem", TEN) == 0, m.ra
    assert any(d.startswith("- N-1 phien:") for d in m.dong())  # nguồn tự vào mục Nguồn


def test_thieu_nguon(m, sai):
    m.tao()
    with pytest.raises(SystemExit) as e:
        m.chay("them-chot", TEN, "--trich", CAU_1, "--ngay", "2026-06-14")
    assert (e.value.code == 2) != sai


def test_trich_o_phien_khac(m, sai):
    m.tao()
    assert (_chot(m, CAU_2, nguon=f"phien:{K1}") == 1) != sai  # CAU_2 nằm ở K2, không phải K1


def test_trich_duoi_4_tu(m, sai):
    m.tao()
    assert (_chot(m, "bỏ phương án") == 1) != sai


def test_trich_lech_dau(m, sai):
    m.tao()
    lech = CAU_1.replace("bỏ", "bộ")
    assert (_chot(m, lech) == 1 and "lệch dấu" in m.ra) != sai


def _loi_dang(m, doi):
    """Lỗi định dạng của nội dung hồ sơ sau khi đổi (kiểm ở mức kiem_dang, không đụng bản kê)."""
    ho = ho_so.HoSo(m.bot, TEN, m.lv).doc()
    ho.du_chinh = ("\n".join(doi(d) for d in m.dong()) + "\n").encode()
    return ho_so.kiem_dang(ho, date(2026, 6, 15))[0]


@pytest.mark.parametrize("muc", ["chot", "bac"])
def test_suy_ra_trong_da_chot(m, muc, sai):
    _co_du(m)
    tt = {"chot": ("- C-1 [NGƯỜI DÙNG]", "- C-1 [SUY RA]"), "bac": ("- B-1 ", "- B-1 [SUY RA] ")}[muc]
    loi = _loi_dang(m, lambda d: d.replace(*tt) if d.startswith(tt[0]) else d)
    assert any("không được ở mục" in x for x in loi) != sai


def test_chot_khong_nhan(m, sai):
    _co_du(m)
    loi = _loi_dang(m, lambda d: d.replace(" [NGƯỜI DÙNG]", ""))
    assert any("sai dạng" in x for x in loi) != sai


def test_trich_co_suy_ra_khong_lam_ket_ho_so(m, sai):
    m.tao()
    m.phien_tep(K1, _tin_cl(CAU_1, "a1") + _tin_cl("ghi chú [SUY RA] nằm trong lời người dùng", "a4"))
    truoc = m.chinh.read_bytes()
    ma = _chot(m, "ghi chú [SUY RA] nằm trong lời người dùng")
    assert (ma == 2 and m.chinh.read_bytes() == truoc) != sai
    assert m.chay("them-cho", TEN, "--noi-dung", "x", "--ngay", "2026-06-15") == 0


def _hoi(m, chon="Phương án A"):
    m.phien_tep(K2, _tin_cl(CAU_2, "x1") + json.dumps({
        "type": "user", "uuid": f"{U}0000000000aa", "timestamp": "2026-06-14T05:00:00Z",
        "toolUseResult": {"questions": [{"question": "Chọn cách lưu nào?", "header": "Cách lưu",
                                         "options": [{"label": "Phương án A", "description": "x"},
                                                     {"label": "Phương án B", "description": "y"}],
                                         "multiSelect": False}],
                          "answers": {"Chọn cách lưu nào?": chon}},
        "message": {"role": "user", "content": [{"type": "tool_result", "content": "x", "tool_use_id": "t"}]}},
        ensure_ascii=False) + "\n")


def test_hoi_phuong_an_2_tu(m):
    m.tao()
    _hoi(m)
    nguon = f"hoi:{K2}:{U}0000000000aa"
    assert _chot(m, "Phương án A", "2026-06-14", nguon, "--cau", "Chọn cách lưu nào?") == 0, m.ra
    assert m.chay("kiem", TEN) == 0, m.ra
    (m.phien / K2).unlink()  # tệp phiên gốc bị dọn: dựa vào bản xác minh lúc ghi
    assert m.chay("kiem", TEN) == 0, m.ra


def test_hoi_phuong_an_khac(m, sai):
    m.tao()
    _hoi(m, chon="Phương án B")
    nguon = f"hoi:{K2}:{U}0000000000aa"
    assert (_chot(m, "Phương án A", "2026-06-14", nguon, "--cau", "Chọn cách lưu nào?") == 1) != sai


def test_hoi_tieu_de_cau_hoi(m):
    m.tao()
    _hoi(m)
    assert _chot(m, "Phương án A", "2026-06-14", f"hoi:{K2}:{U}0000000000aa", "--cau", "Cách lưu") == 0, m.ra


# ---- phiên chưa vào chỉ mục: ân hạn 2 ngày tính theo <ngày> trên dòng (chỉ khi kiểm), không có nhãn tạm
CAU_MOI = "một câu tự đặt đủ dài để kiểm"


def _chot_phien_moi(m):
    m.phien_tep(K_MOI, _tin_cl(CAU_MOI, "m1"))  # lúc ghi phiên đang chạy, có trên máy
    assert _chot(m, CAU_MOI, "2026-06-14", f"phien:{K_MOI}") == 0, m.ra
    (m.phien / K_MOI).unlink()  # rồi không còn thấy ở đâu (chưa vào chỉ mục)


def test_chua_chi_muc_1_ngay(m):
    m.tao()
    _chot_phien_moi(m)
    assert m.chay("kiem", TEN) == 0 and "cảnh báo" in m.ra


def test_chua_chi_muc_3_ngay(m, sai):
    m.tao()
    _chot_phien_moi(m)
    assert (m.chay("kiem", TEN, hom_nay="2026-06-17") == 1) != sai


def test_chua_chi_muc_ngay_tuong_lai(m, sai):
    m.tao()
    _chot_phien_moi(m)
    assert (m.chay("kiem", TEN, hom_nay="2026-06-10") == 1) != sai


@pytest.mark.parametrize("lenh", ["chot", "bac", "loi"])
def test_ghi_phai_thay_phien(m, lenh, sai):
    m.tao()
    if lenh == "chot":
        ma = _chot(m, CAU_MOI, "2026-06-14", f"phien:{K_MOI}")
    elif lenh == "bac":
        ma = m.chay("them-bac", TEN, "--phuong-an", "x", "--boi", "người dùng", "--ngay", "2026-06-14",
                    "--ly-do", "y", "--nguon", f"phien:{K_MOI}")
    else:
        ma = m.chay("them-loi", TEN, "--noi-dung", "x", "--nguon", f"phien:{K_MOI}")
    assert (ma == 1) != sai


def test_ghi_hoi_phai_doc_tep_phien(m, sai):
    m.tao()
    nc.luu_xac_minh(m.lv, f"hoi:{K_MOI}:{U}0000000000aa", "Chọn cách lưu nào?\nPhương án A")  # bộ đệm sửa tay
    ma = _chot(m, "Phương án A", "2026-06-14", f"hoi:{K_MOI}:{U}0000000000aa", "--cau", "Chọn cách lưu nào?")
    assert (ma == 1) != sai


def test_co_thu_can_bien_moi_truong(m, monkeypatch, sai):
    m.tao()
    monkeypatch.delenv("BO_NHO_THU")
    assert (_chot(m) == 2) != sai


@pytest.mark.parametrize("khoa", ["claude/..\\..\\x.jsonl", "claude/../x.jsonl", "claude/a/subagents/x.jsonl",
                                  "claude//x.jsonl"])
def test_khoa_phien_khong_an_toan(m, khoa, sai):
    m.tao()
    assert (_chot(m, CAU_1, "2026-06-14", f"phien:{khoa}") == 2) != sai


def test_trich_cat_giua_tu(m, sai):
    m.tao()
    assert (_chot(m, "úng ta bỏ phương án dùng máy") == 1) != sai


def test_ghi_ngay_tuong_lai_la_loi_doi_so(m, sai):
    m.tao()
    assert (_chot(m, CAU_1, "2026-06-16") == 2) != sai


# ---- [NHẸ Neon 2] phiên chạy dài: khóa đã có trong chỉ mục, câu mới chưa vào; đọc tệp phiên gốc
def test_phien_dang_chay_doc_tep_goc(m, sai):
    m.tao()
    moi = "câu mới chốt sau lần lập chỉ mục cuối"
    m.phien_tep(K1, _tin_cl(CAU_1, "a1") + _tin_cl(moi, "a3"))
    assert (_chot(m, moi) == 0) != sai


def test_phien_dang_chay_khong_co_trong_tep_goc(m, sai):
    m.tao()
    m.phien_tep(K1, _tin_cl(CAU_1, "a1"))
    assert (_chot(m, "câu không ai nói trong phiên này cả") == 1) != sai


# ---- nguồn PR/commit: kiểm mạng lúc ghi, ngoại tuyến so băm đã lưu
def _gh_pr(m, than):
    m.gh = {"repos/chu/kho/issues/7": {"number": 7, "title": "t", "body": than, "pull_request": {}},
            "repos/chu/kho/issues/7/comments": [[{"body": "bình luận"}]],
            "repos/chu/kho/pulls/7/reviews": [[]], "repos/chu/kho/pulls/7/comments": [[]]}


def test_nguon_pr(m):
    m.tao()
    _gh_pr(m, f"ghi chú: {CAU_1}.")
    assert _chot(m, CAU_1, "2026-06-14", "chu/kho#7") == 0, m.ra
    m.gh = {}  # ngoại tuyến
    assert m.chay("kiem", TEN) == 0, m.ra


def test_nguon_pr_khong_co_trich(m, sai):
    m.tao()
    _gh_pr(m, "nội dung khác hẳn")
    assert (_chot(m, CAU_1, "2026-06-14", "chu/kho#7") == 1) != sai


def test_nguon_pr_bam_khac_ngoai_tuyen(m, sai):
    m.tao()
    _gh_pr(m, f"ghi chú: {CAU_1}.")
    assert _chot(m, CAU_1, "2026-06-14", "chu/kho#7") == 0
    p = nc.duong_nguon_xac_minh(m.lv)
    o = json.loads(p.read_text("utf-8"))
    o["muc"][0]["sha256"] = "0" * 64
    p.write_text(json.dumps(o), encoding="utf-8")
    assert (m.chay("kiem", TEN) == 1) != sai


def test_nguon_pr_dau_tac_tu(m, sai):
    m.tao()
    _gh_pr(m, f"{CAU_1}.\n\nCo-Authored-By: một tác tử <x@y>")  # tác tử viết: không tính là lời người dùng
    assert (_chot(m, CAU_1, "2026-06-14", "chu/kho#7") == 1) != sai


def test_nguon_commit(m):
    m.tao()
    m.gh = {"repos/chu/kho/commits/abc1234": {"commit": {"message": f"Sửa: {CAU_2}"}}}
    assert _chot(m, CAU_2, "2026-06-14", "chu/kho@abc1234") == 0, m.ra


# ================================================================ chỉ thêm
def _co_du(m):
    m.tao()
    assert _chot(m) == 0, m.ra
    assert _bac(m) == 0, m.ra
    assert m.chay("them-cho", TEN, "--noi-dung", "đo lại dung lượng", "--ngay", "2026-06-14", "--suy-ra") == 0, m.ra
    assert m.chay("kiem", TEN) == 0, m.ra


@pytest.mark.parametrize("ma", ["C-1", "B-1"])
def test_xoa_dong(m, ma, sai):
    _co_du(m)
    m.viet([d for d in m.dong() if not d.startswith(f"- {ma} ")])
    assert (m.chay("kiem", TEN) == 1 and "mất hoặc bị sửa" in m.ra) != sai


@pytest.mark.parametrize("ma", ["C-1", "B-1"])
def test_sua_tai_cho(m, ma, sai):
    _co_du(m)
    m.viet([d.replace("bỏ", "giữ").replace("tốn kém", "rẻ") if d.startswith(f"- {ma} ") else d for d in m.dong()])
    assert (m.chay("kiem", TEN) == 1) != sai


@pytest.mark.parametrize("ma", ["C-1", "B-1"])
def test_chuyen_chot_bac_sang_luu_tru(m, ma, sai):
    _co_du(m)
    dong = [d for d in m.dong() if d.startswith(f"- {ma} ")][0]
    m.luu.parent.mkdir(parents=True, exist_ok=True)
    m.viet([ho_so.tieu_de_luu(TEN), dong], m.luu)
    m.viet([d for d in m.dong() if d != dong])
    assert (m.chay("kiem", TEN) == 1 and "cấm chuyển" in m.ra) != sai


def test_xong_cho_chuyen_luu_tru(m):
    _co_du(m)
    d1 = [d for d in m.dong() if d.startswith("- D-1 ")][0]
    assert m.chay("xong-cho", TEN, "D-1", "--ngay", "2026-06-15") == 0, m.ra
    assert d1 not in m.dong() and d1 in m.dong(m.luu)
    assert m.chay("kiem", TEN) == 0, m.ra
    assert m.chay("them-cho", TEN, "--noi-dung", "việc kế", "--ngay", "2026-06-15") == 0
    assert any(d.startswith("- D-2 ") for d in m.dong())  # không tái dùng D-1


def test_chuyen_tay_dang_cho_thieu_xong(m, sai):
    _co_du(m)
    assert m.chay("xong-cho", TEN, "D-1", "--ngay", "2026-06-15") == 0
    assert m.chay("them-cho", TEN, "--noi-dung", "việc kế", "--ngay", "2026-06-15") == 0
    d2 = [d for d in m.dong() if d.startswith("- D-2 ")][0]
    m.viet(m.dong(m.luu) + [d2], m.luu)  # chuyển tay việc CHƯA xong
    m.viet([d for d in m.dong() if d != d2])
    assert (m.chay("kiem", TEN) == 1 and "chưa có dòng «xong D-2»" in m.ra) != sai


def test_kiem_tat_ca_bat_xoa_ca_ho_so(m, sai):
    _co_du(m)
    assert m.chay("xong-cho", TEN, "D-1", "--ngay", "2026-06-15") == 0
    m.chinh.unlink()
    m.luu.unlink()
    assert (m.chay("kiem") == 1 and TEN in m.ra) != sai


def test_dong_la_sua_tay(m, sai):
    _co_du(m)
    m.viet(m.dong() + ["- C-9 [NGƯỜI DÙNG] «một câu thêm tay không qua công cụ» — 2026-06-14 — phien:" + K1])
    assert (m.chay("kiem", TEN) == 1 and "không có trong bản kê" in m.ra) != sai


@pytest.mark.parametrize("hong", ["thieu", "rong", "json-hong", "cau-truc"])
def test_ban_ke_thieu_hong(m, hong, sai):
    _co_du(m)
    p = nc.duong_so(m.lv, f"ho-so--bot-thu--{TEN}")
    if hong == "thieu":
        p.unlink()
    else:
        p.write_text({"rong": "", "json-hong": "{", "cau-truc": '{"phien_ban": 1, "dong": 3}'}[hong], "utf-8")
    assert (m.chay("kiem", TEN) == 1 and "không coi là rỗng" in m.ra) != sai
    assert (m.chay("them-cho", TEN, "--noi-dung", "x", "--ngay", "2026-06-15") == 1) != sai


def test_khoi_tao_lai_can_xac_nhan(m, sai):
    _co_du(m)
    assert (m.chay("khoi-tao-lai", TEN) == 2) != sai


def _sao_luu(m):
    (m.tmp / "dong-bo" / "drive").mkdir(parents=True, exist_ok=True)
    chep_nho.chep(m.bot, m.tmp / "dong-bo" / "drive", m.lv, du_trong_drive=0, bay_gio=datetime(2026, 6, 15, 1, 0, 0))
    return str(_goi_nho(m.tmp / "dong-bo" / "drive")[0])


def test_khoi_tao_lai_ban_ke_con_tot(m, sai):
    _co_du(m)
    goi = _sao_luu(m)
    i = m.dong().index("## Đã bác và vì sao")  # dòng thêm tay đúng dạng, nguồn đúng: chỉ phép «bản kê còn tốt» chặn
    m.viet(m.dong()[:i] + [f"- C-9 [NGƯỜI DÙNG] «{CAU_2}» — 2026-06-14 — phien:{K2}"] + m.dong()[i:])
    assert (m.chay("khoi-tao-lai", TEN, "--xac-nhan", "--tu-goi", goi) == 1) != sai
    assert m.chay("kiem", TEN) == 1


def test_khoi_tao_lai_doi_chieu_ban_sao(m, sai):
    _co_du(m)
    goi = _sao_luu(m)
    m.viet([d for d in m.dong() if not d.startswith("- B-1 ")])
    nc.duong_so(m.lv, f"ho-so--bot-thu--{TEN}").unlink()
    assert (m.chay("khoi-tao-lai", TEN, "--xac-nhan", "--tu-goi", goi) == 1 and "B-1" in m.ra) != sai


def test_khoi_tao_lai_tu_ban_sao(m):
    _co_du(m)
    goi = _sao_luu(m)
    assert m.chay("xong-cho", TEN, "D-1", "--ngay", "2026-06-15") == 0
    assert m.chay("them-cho", TEN, "--noi-dung", "việc sau bản sao", "--ngay", "2026-06-15") == 0
    nc.duong_so(m.lv, f"ho-so--bot-thu--{TEN}").write_text("{", "utf-8")  # bản kê hỏng
    assert m.chay("khoi-tao-lai", TEN, "--xac-nhan", "--tu-goi", goi) == 0, m.ra
    assert m.chay("kiem", TEN) == 0 and "dựng lại" in m.ra, m.ra
    m.viet([d for d in m.dong() if not d.startswith("- C-1 ")])
    assert m.chay("kiem", TEN) == 1  # bản kê dựng lại vẫn giữ các dòng cũ


def test_ghi_khi_ho_so_bi_sua_tay_bi_tu_choi(m, sai):
    _co_du(m)
    m.viet([d for d in m.dong() if not d.startswith("- B-1 ")])
    assert (m.chay("them-cho", TEN, "--noi-dung", "x", "--ngay", "2026-06-15") == 1) != sai


# ================================================================ ghi chen, khóa, ghi dở
def test_ghi_chen_bam_lech(tmp_path, sai):
    p = tmp_path / "a.md"
    p.write_bytes(b"goc\n")
    _, h = nc.doc_tep(p)
    p.write_bytes(b"phien thu hai\n")  # phiên khác ghi giữa lúc đọc và lúc ghi
    try:
        nc.ghi_an_toan(p, b"phien mot\n", h)
        de = True
    except nc.LoiNho:
        de = False
    assert (not de and p.read_bytes() == b"phien thu hai\n") != sai
    assert not [x for x in os.listdir(tmp_path) if x.endswith(".ghi-tam")]


def test_ghi_tep_chua_co_ma_da_co(tmp_path, sai):
    p = tmp_path / "a.md"
    p.write_bytes(b"da co\n")
    try:
        nc.ghi_an_toan(p, b"moi\n", None)
        de = True
    except nc.LoiNho:
        de = False
    assert (not de) != sai


def test_ghi_loi_quyen_windows_don_tam(tmp_path, monkeypatch, sai):
    p = tmp_path / "a.md"
    p.write_bytes(b"goc\n")
    _, h = nc.doc_tep(p)
    monkeypatch.setattr(nc.os, "replace", lambda a, b: (_ for _ in ()).throw(PermissionError(13, "bị giữ (giả)")))
    with pytest.raises(nc.LoiNho):
        nc.ghi_an_toan(p, b"moi\n", h)
    con = [x for x in os.listdir(tmp_path) if x.endswith(".ghi-tam")]
    assert (con == [] and p.read_bytes() == b"goc\n") != sai


def test_khoa_mot_ban(m, sai):
    m.tao()
    with nc.giu_khoa(m.lv, f"ho-so--bot-thu--{TEN}"):
        ma = m.chay("them-cho", TEN, "--noi-dung", "x", "--ngay", "2026-06-15")
    assert (ma == 1 and "phiên khác đang ghi" in m.ra) != sai


def test_ngat_giua_luot_ghi_lan_sau_hoan_tat(m, monkeypatch, sai):
    _co_du(m)
    goc = nc.ghi_an_toan
    dem = []

    def ngat(p, *a):
        dem.append(p)
        if len(dem) == 2:  # bước 1 (bản kê kèm ý định) xong, ngắt khi ghi tệp hồ sơ
            raise KeyboardInterrupt("tắt máy (giả)")
        return goc(p, *a)

    monkeypatch.setattr(nc, "ghi_an_toan", ngat)
    with pytest.raises(KeyboardInterrupt):
        m.chay("them-cho", TEN, "--noi-dung", "việc bị ngắt", "--ngay", "2026-06-15")
    monkeypatch.setattr(nc, "ghi_an_toan", goc)
    assert m.chay("kiem", TEN) == 0 and "bị ngắt" in m.ra, m.ra
    assert m.chay("them-cho", TEN, "--noi-dung", "việc sau", "--ngay", "2026-06-15") == 0, m.ra
    assert m.chay("kiem", TEN) == 0, m.ra
    co = [d for d in m.dong() if d.startswith("- D-")]
    assert (any("việc bị ngắt" in d for d in co) and any("việc sau" in d for d in co)) != sai


def test_ghi_do_roi_bi_sua_chen(m, monkeypatch, sai):
    _co_du(m)
    goc = nc.ghi_an_toan
    dem = []

    def ngat(p, *a):
        dem.append(p)
        if len(dem) == 2:
            raise KeyboardInterrupt
        return goc(p, *a)

    monkeypatch.setattr(nc, "ghi_an_toan", ngat)
    with pytest.raises(KeyboardInterrupt):
        m.chay("them-cho", TEN, "--noi-dung", "việc bị ngắt", "--ngay", "2026-06-15")
    monkeypatch.setattr(nc, "ghi_an_toan", goc)
    m.viet(m.dong() + ["- D-7 sửa chen bằng tay — 2026-06-15"])
    assert (m.chay("kiem", TEN) == 1) != sai


def test_dang_ghi_rong(m, sai):
    _co_du(m)
    p = nc.duong_so(m.lv, f"ho-so--bot-thu--{TEN}")
    o = json.loads(p.read_text("utf-8"))
    o["dang_ghi"] = {"tep": [], "dong_truoc": []}
    p.write_text(json.dumps(o), "utf-8")
    m.viet([d for d in m.dong() if not d.startswith("- C-1 ")])
    assert (m.chay("kiem", TEN) == 1) != sai


def test_ghi_do_van_kiem_tep_khac(m, monkeypatch, sai):
    _co_du(m)
    assert m.chay("xong-cho", TEN, "D-1", "--ngay", "2026-06-15") == 0
    goc = nc.ghi_an_toan
    dem = []

    def ngat(p, *a):
        dem.append(p)
        if len(dem) == 2:
            raise KeyboardInterrupt
        return goc(p, *a)

    monkeypatch.setattr(nc, "ghi_an_toan", ngat)
    with pytest.raises(KeyboardInterrupt):
        m.chay("them-cho", TEN, "--noi-dung", "việc bị ngắt", "--ngay", "2026-06-15")
    monkeypatch.setattr(nc, "ghi_an_toan", goc)
    m.viet(m.dong(m.luu)[:1], m.luu)  # xóa tay cả việc đã xong khỏi tệp ngoài lượt ghi
    assert (m.chay("kiem", TEN) == 1) != sai


def test_don_tam_sot(tmp_path, sai):
    p = tmp_path / "a.md"
    p.write_bytes(b"goc\n")
    sot = tmp_path / f".a.md.{'0' * 32}.ghi-tam"
    sot.write_bytes(b"do dang")  # tắt máy giữa lúc ghi lượt trước
    nc.ghi_an_toan(p, b"moi\n", nc.doc_tep(p)[1])
    assert (not sot.exists()) != sai


# ================================================================ thay thế, mở lại, xem
def test_xem_an_dong_bi_thay(m, sai):
    _co_du(m)
    assert _chot(m, CAU_2, "2026-06-14", f"phien:{K2}", "--thay-cho", "C-1") == 0, m.ra
    assert m.chay("kiem", TEN) == 0, m.ra
    assert m.chay("xem", TEN) == 0
    dong_c1 = [d for d in m.dong() if d.startswith("- C-1 ")][0]
    assert (dong_c1 not in m.ra and "C-1 bị thay bởi C-2" in m.ra) != sai
    assert dong_c1 in m.dong()  # dòng cũ vẫn nằm nguyên trong tệp (chỉ thêm)


def test_thay_cho_khong_co(m, sai):
    _co_du(m)
    assert (_chot(m, CAU_2, "2026-06-14", f"phien:{K2}", "--thay-cho", "C-5") == 1) != sai


def test_mo_lai_da_bac(m):
    _co_du(m)
    assert _bac(m, "dùng máy chủ riêng", "--mo-lai", "B-1") == 0, m.ra
    assert m.chay("kiem", TEN) == 0, m.ra
    assert any(d.startswith("- B-2 [MỞ LẠI B-1] dùng máy chủ riêng — mở bởi") for d in m.dong())
    assert m.chay("xem", TEN) == 0 and "đã mở lại bởi B-2" in m.ra


def test_them_loi_dang_tam(m):
    _co_du(m)
    assert m.chay("them-loi", TEN, "--noi-dung", "quên kiểm băm", "--nguon", f"phien:{K1}") == 0, m.ra
    assert any(d.startswith("- L-1 [SUY RA] quên kiểm băm — phien:") for d in m.dong())
    assert m.chay("kiem", TEN) == 0, m.ra


def test_qua_400_dong_canh_bao(m):
    m.tao()
    ho = ho_so.HoSo(m.bot, TEN, m.lv).doc()
    them = [f"- D-{i} việc {i} — 2026-06-14" for i in range(1, 402)]
    ho.du_chinh = ("\n".join(m.dong() + them) + "\n").encode()
    _, canh, _ = ho_so.kiem_dang(ho, date(2026, 6, 15))
    assert any("400" in c for c in canh)


# ================================================================ bất biến 4: không đụng bàn giao cũ
def test_khong_dung_ban_giao(m, sai):
    bg = m.bot / "memory" / "ban-giao-2026-06-14.md"
    bg.write_text("bàn giao tự đặt\n", encoding="utf-8")
    truoc = (bg.read_bytes(), os.stat(bg).st_mtime_ns)
    _co_du(m)
    m.chay("xong-cho", TEN, "D-1", "--ngay", "2026-06-15")
    m.chay("khoi-tao-lai", TEN, "--xac-nhan")
    co = sorted(str(p.relative_to(m.bot)).replace("\\", "/") for p in m.bot.rglob("*") if p.is_file())
    assert ((bg.read_bytes(), os.stat(bg).st_mtime_ns) == truoc and co == [
        "memory/ban-giao-2026-06-14.md", f"memory/ho-so/{TEN}.md", f"memory/ho-so/luu-tru/{TEN}.md"]) != sai


# ================================================================ sao lưu thư mục nhớ lên Drive
@pytest.fixture
def nho(tmp_path):
    bot = tmp_path / "bot-thu"
    (bot / "memory" / "ho-so").mkdir(parents=True)
    (bot / "MEMORY.md").write_text("mục lục tự đặt\n", encoding="utf-8")
    (bot / "memory" / "ho-so" / "a--b.md").write_text("# hồ sơ tự đặt\n", encoding="utf-8")
    lv = tmp_path / "lv"
    (lv / "so-dong").mkdir(parents=True)
    (lv / "so-dong" / "x.json").write_text("{}", encoding="utf-8")
    (lv / nc.TEN_NGUON_XAC_MINH).write_text('{"muc": []}', encoding="utf-8")
    (tmp_path / "dong-bo" / "drive").mkdir(parents=True)
    return bot, tmp_path / "dong-bo" / "drive", lv


def _goi_nho(drive):
    return sorted((drive / "nho" / "bot-thu").glob("nho-*.tar.zst"))


def test_chep_nho_hai_lan_khong_doi(nho, sai):
    bot, drive, lv = nho
    a = chep_nho.chep(bot, drive, lv, du_trong_drive=0, bay_gio=datetime(2026, 6, 15, 1, 0, 0))
    b = chep_nho.chep(bot, drive, lv, du_trong_drive=0, bay_gio=datetime(2026, 6, 15, 1, 0, 1))
    assert a["goi"] and (b["goi"] is None and len(_goi_nho(drive)) == 1) != sai


def test_chep_nho_doi_thi_goi_moi(nho):
    bot, drive, lv = nho
    chep_nho.chep(bot, drive, lv, du_trong_drive=0, bay_gio=datetime(2026, 6, 15, 1, 0, 0))
    (bot / "MEMORY.md").write_text("mục lục tự đặt, đã sửa\n", encoding="utf-8")
    chep_nho.chep(bot, drive, lv, du_trong_drive=0, bay_gio=datetime(2026, 6, 15, 1, 0, 1))
    ds = _goi_nho(drive)
    assert len(ds) == 2
    with tarfile.open(ds[-1], "r:zst") as t:
        ten = set(t.getnames())
    assert {"MANIFEST.json", "MEMORY.md", "memory/ho-so/a--b.md", "lam-viec/so-dong/x.json",
            f"lam-viec/{nc.TEN_NGUON_XAC_MINH}"} <= ten
    assert not list((lv / "lam-nho").glob("*.tar.zst"))  # bản cục bộ đã dọn


def test_chep_nho_bo_ban_ke_bot_khac(nho, sai):
    bot, _, lv = nho
    (lv / "so-dong" / "ho-so--bot-khac--a--b.json").write_text("{}", encoding="utf-8")
    (lv / "so-dong" / "ho-so--bot-thu--a--b.json").write_text("{}", encoding="utf-8")
    tep, _ = chep_nho.gom(bot, lv)
    assert ("lam-viec/so-dong/ho-so--bot-thu--a--b.json" in tep
            and "lam-viec/so-dong/ho-so--bot-khac--a--b.json" not in tep) != sai


def test_chep_nho_bam_tat_dinh(nho):
    bot, _, lv = nho
    a, _ = chep_nho.gom(bot, lv)
    os.utime(bot / "MEMORY.md", (0, 0))  # chỉ đổi mtime
    b, _ = chep_nho.gom(bot, lv)
    assert chep_nho.bam_noi_dung(a) == chep_nho.bam_noi_dung(b)


def test_chep_nho_goi_cu_mat_thi_chep_lai(nho, sai):
    bot, drive, lv = nho
    chep_nho.chep(bot, drive, lv, du_trong_drive=0, bay_gio=datetime(2026, 6, 15, 1, 0, 0))
    goc = _goi_nho(drive)[0]
    goc.rename(goc.with_name("da-doi-ten.bak"))  # gói lần trước không còn đúng chỗ trên Drive
    kq = chep_nho.chep(bot, drive, lv, du_trong_drive=0, bay_gio=datetime(2026, 6, 15, 1, 0, 1))
    assert (kq["goi"] is not None) != sai


def test_chep_nho_khong_de_goi_da_co(nho):
    bot, drive, lv = nho
    luc = datetime(2026, 6, 15, 1, 0, 0)
    kq = chep_nho.chep(bot, drive, lv, du_trong_drive=0, bay_gio=luc)
    p = _goi_nho(drive)[0]
    truoc = p.read_bytes()
    (lv / "chep-nho.json").unlink()  # mất trạng thái: cùng giờ, cùng băm -> cùng tên
    with pytest.raises(FileExistsError):
        chep_nho.chep(bot, drive, lv, du_trong_drive=0, bay_gio=luc)
    assert p.read_bytes() == truoc and kq["goi"] == p.name


def test_chep_nho_het_cho_drive(nho, sai):
    bot, drive, lv = nho
    try:
        chep_nho.chep(bot, drive, lv, du_trong_drive=10**18)
        dung = False
    except nc.LoiNho:
        dung = True
    assert (dung and _goi_nho(drive) == []) != sai


def test_chep_nho_drive_long_lam_viec(nho):
    bot, _, lv = nho
    with pytest.raises(nc.LoiNho):
        chep_nho.chep(bot, lv / "drive", lv, du_trong_drive=0)


def test_chep_nho_bo_lien_ket(nho, tmp_path):
    bot, drive, lv = nho
    ngoai = tmp_path / "ngoai"
    ngoai.mkdir()
    (ngoai / "bi-mat.md").write_text("không được vào gói\n", encoding="utf-8")
    try:
        os.symlink(ngoai, bot / "memory" / "lien-ket", target_is_directory=True)
    except OSError:
        pytest.skip("máy không cho tạo liên kết mềm")
    tep, canh = chep_nho.gom(bot, lv)
    assert not any("bi-mat" in t for t in tep) and canh


# ================================================================ chặn lỗi lặp: ca thường mang chữ «sai» bị bỏ khỏi lượt đột biến
def test_dot_bien_bat_ten_ca_bi_loai(sai):
    ma = "def test_hoi_sai_phuong_an(m):\n    pass\ndef test_sai_hoi(m):\n    pass\ndef test_ok(m, sai):\n    pass\n"
    assert (dot_bien.ten_bi_loai(ma) == ["test_hoi_sai_phuong_an"]) != sai


def test_tep_thu_dot_bien_khong_co_ten_bi_loai():
    for t in {x[4] if len(x) > 4 else "test_sua_kiem_mu.py" for x in dot_bien.DOT_BIEN}:
        assert dot_bien.ten_bi_loai((Path(__file__).parent / t).read_text("utf-8")) == [], t


def test_tep_mau_dung_dang(tmp_path):
    """docs/mau-ho-so.md (câu tự đặt) phải đúng định dạng công cụ đọc, để tài liệu không lệch mã."""
    ho = ho_so.HoSo(tmp_path / "bot-thu", "du-an-mau--viec-mau", tmp_path / "lv")
    ho.du_chinh = (Path(__file__).parent / "docs" / "mau-ho-so.md").read_bytes()
    ho.du_luu = None
    loi, _, theo_muc = ho_so.kiem_dang(ho, date(2026, 6, 15))
    assert loi == [] and ho_so.hieu_luc(theo_muc) == ({"C-1": "C-3"}, {"B-1": "B-2"})



# ================================================================ kiểm mù 716ad05 (Neon, Helium)
# ---- lỗi lặp «đường dựng lại bản kê nhận nội dung chưa kiểm» (Opus NẶNG → Neon NẶNG 1, 2, Helium VỪA 1):
#      gốc chung: bản kê ghi ra không qua đủ phép kiểm. Chặn: khoi-tao-lai chạy kiem_day_du trước khi ghi, _ghi giữ
#      mọi trường của bản kê; phép thử dưới đây bắt bất biến «dựng lại thành công thì kiem đạt và còn báo».
def test_khoi_tao_lai_con_bao_sau_lan_ghi_ke(m, sai):
    _co_du(m)
    goi = _sao_luu(m)
    nc.duong_so(m.lv, f"ho-so--bot-thu--{TEN}").unlink()
    assert m.chay("khoi-tao-lai", TEN, "--xac-nhan", "--tu-goi", goi) == 0, m.ra
    assert m.chay("them-cho", TEN, "--noi-dung", "việc sau dựng lại", "--ngay", "2026-06-15") == 0, m.ra
    assert (m.chay("kiem", TEN) == 0 and "dựng lại" in m.ra) != sai


def _them_sau_sao_luu(m, kieu):
    if kieu == "suy-ra-trong-chot":
        m.viet(m.dong()[:m.dong().index("## Đã bác và vì sao")] + [
            f"- C-9 [SUY RA] «{CAU_1}» — 2026-06-14 — phien:{K1}"] + m.dong()[m.dong().index("## Đã bác và vì sao"):])
    elif kieu == "mot-tu":
        m.viet(m.dong() + ["rác"])
    elif kieu == "d-thieu-xong":
        m.luu.parent.mkdir(parents=True, exist_ok=True)
        m.viet([ho_so.tieu_de_luu(TEN), "- D-8 việc chưa xong — 2026-06-14"], m.luu)
    elif kieu == "chot-nguon-gia":
        i = m.dong().index("## Đã bác và vì sao")
        m.viet(m.dong()[:i] + [f"- C-9 [NGƯỜI DÙNG] «câu không ai nói trong phiên này cả» — 2026-06-14 — phien:{K1}"]
               + m.dong()[i:])


@pytest.mark.parametrize("kieu", ["suy-ra-trong-chot", "mot-tu", "d-thieu-xong", "chot-nguon-gia"])
def test_khoi_tao_lai_kiem_du(m, kieu, sai):
    _co_du(m)
    goi = _sao_luu(m)
    _them_sau_sao_luu(m, kieu)
    nc.duong_so(m.lv, f"ho-so--bot-thu--{TEN}").unlink()
    assert (m.chay("khoi-tao-lai", TEN, "--xac-nhan", "--tu-goi", goi) == 1
            and not nc.duong_so(m.lv, f"ho-so--bot-thu--{TEN}").exists()) != sai


def _goi_gia(m, ban_ke):
    import io
    p = m.tmp / "gia.tar.zst"
    du = json.dumps(ban_ke).encode()
    with tarfile.open(p, "w:zst") as t:
        ti = tarfile.TarInfo(f"lam-viec/so-dong/ho-so--bot-thu--{TEN}.json")
        ti.size = len(du)
        t.addfile(ti, io.BytesIO(du))
    return str(p)


@pytest.mark.parametrize("hong", ["thieu-bam", "dang-ghi"])
def test_khoi_tao_lai_ban_sao_hong(m, hong, sai):
    _co_du(m)
    o = json.loads(nc.duong_so(m.lv, f"ho-so--bot-thu--{TEN}").read_text("utf-8"))
    if hong == "thieu-bam":
        del o["dong"][0]["bam"]
    else:
        o["dang_ghi"] = {"tep": [{"duong": "x", "nhan": "chinh", "truoc": None, "sau": "y", "noi_dung": ""}],
                         "dong_truoc": []}
    goi = _goi_gia(m, o)
    nc.duong_so(m.lv, f"ho-so--bot-thu--{TEN}").unlink()
    assert (m.chay("khoi-tao-lai", TEN, "--xac-nhan", "--tu-goi", goi) == 1 and "Traceback" not in m.ra) != sai


# ---- lỗi lặp «tách mã dòng bằng split rời rạc văng IndexError» (Neon NẶNG 2b, NHẸ 1): một hàm ma_dong, quét mã
def test_xem_dong_mot_tu(m, sai):
    _co_du(m)
    m.viet(m.dong() + ["rác"])
    assert (m.chay("xem", TEN) == 1) != sai


def tim_tach_ma_roi(ma):
    """Chỗ lấy mã dòng bằng `.split(" ")[1]` ngoài ho_so.ma_dong (đã văng IndexError hai lần)."""
    return [i for i, d in enumerate(ma.splitlines(), 1) if '.split(" ")[1]' in d]


def test_quet_tach_ma_roi(sai):
    ma = (Path(__file__).parent / "cong-cu" / "ho_so.py").read_text("utf-8")
    assert (tim_tach_ma_roi(ma) == [] and tim_tach_ma_roi('x = d.split(" ")[1]\n') == [1]) != sai


# ---- Neon VỪA 1, Helium NHẸ 5c: Đã bác nguồn PR/commit phải có thật
def test_bac_nguon_pr_co_that(m):
    _co_du(m)
    _gh_pr(m, "thân PR")
    assert m.chay("them-bac", TEN, "--phuong-an", "x", "--boi", "người dùng", "--ngay", "2026-06-14",
                  "--ly-do", "y", "--nguon", "chu/kho#7") == 0, m.ra
    m.gh = {}
    assert m.chay("kiem", TEN) == 0, m.ra


@pytest.mark.parametrize("nguon", ["chu/kho#8", "chu/kho@abcdef1"])
def test_bac_nguon_mang_khong_co(m, nguon, sai):
    _co_du(m)
    m.gh = {}
    assert (m.chay("them-bac", TEN, "--phuong-an", "x", "--boi", "người dùng", "--ngay", "2026-06-14",
                   "--ly-do", "y", "--nguon", nguon) == 1) != sai


# ---- lỗi lặp «một đường ghi quên kiểm tách Drive» (Opus NHẸ → Neon VỪA 2): chặn tại ghi_an_toan và giu_khoa
def test_ghi_an_toan_tu_choi_drive(tmp_path, monkeypatch, sai):
    monkeypatch.setenv("BO_NHO_DRIVE", str(tmp_path / "drive"))
    (tmp_path / "drive" / "x").mkdir(parents=True)
    try:
        nc.ghi_an_toan(tmp_path / "drive" / "x" / "a.json", b"{}", None)
        ghi = True
    except nc.LoiNho:
        ghi = False
    assert (not ghi and not (tmp_path / "drive" / "x" / "a.json").exists()) != sai


def test_kiem_mang_lam_viec_trong_drive(m, monkeypatch, sai):
    _co_du(m)
    monkeypatch.setenv("BO_NHO_DRIVE", str(m.lv))
    assert (m.chay("kiem", TEN, "--kiem-mang") == 1) != sai


# ---- Neon VỪA 3, Helium VỪA 4: tệp phiên .zst đọc bằng một bộ đọc chung, lỗi giải nén thành mã 1
K_ZST = f"codex/2026/06/14/rollout-x-{U}000000000003.jsonl.zst"


def test_phien_zst_hong_ma_1(m, sai):
    m.tao()
    (m.phien / K_ZST).parent.mkdir(parents=True, exist_ok=True)
    (m.phien / K_ZST).write_bytes(b"\x28\xb5\x2f\xfd" + b"\xff" * 40)  # khung zstd hỏng: ZstdError, không phải EOFError
    assert (_chot(m, CAU_MOI, "2026-06-14", f"phien:{K_ZST}") == 1 and "không đọc được tệp phiên" in m.ra) != sai


def test_hoi_phien_zst(m, sai):
    from compression import zstd
    m.tao()
    k = f"claude/du-an-gia/{U}000000000004.jsonl.zst"
    (m.phien / k).parent.mkdir(parents=True, exist_ok=True)
    _hoi(m)
    (m.phien / k).write_bytes(zstd.compress((m.phien / K2).read_bytes()))
    assert (_chot(m, "Phương án A", "2026-06-14", f"hoi:{k}:{U}0000000000aa", "--cau", "Chọn cách lưu nào?")
            == 0) != sai


# ---- Helium NHẸ 3: dấu tác tử neo theo dòng chữ ký, nhắc tên lệnh trong thân PR không bị loại
def test_nguon_pr_nhac_ten_lenh(m, sai):
    m.tao()
    _gh_pr(m, f"{CAU_1}. Đã thử bằng orca orchestration check.")
    assert (_chot(m, CAU_1, "2026-06-14", "chu/kho#7") == 0) != sai


# ---- Helium NHẸ 4: bộ đệm xác minh chỉ lưu sau khi ghi xong
def test_bo_dem_khong_mo_coi(m, monkeypatch, sai):
    m.tao()
    _hoi(m)
    monkeypatch.setattr(nc, "ghi_co_ban_ke", lambda *a, **k: (_ for _ in ()).throw(nc.LoiNho("ghi hỏng (giả)")))
    assert _chot(m, "Phương án A", "2026-06-14", f"hoi:{K2}:{U}0000000000aa", "--cau", "Chọn cách lưu nào?") == 1
    assert (nc.doc_nguon_xac_minh(m.lv)[0] == []) != sai


# ---- Neon VỪA 4, NHẸ 2, Helium VỪA 2, VỪA 3, NHẸ 1: chep_nho
def test_chep_nho_drive_vang(nho, sai):
    bot, drive, lv = nho
    drive.rmdir()
    try:
        chep_nho.chep(bot, drive, lv, du_trong_drive=0)
        dung = False
    except nc.LoiNho:
        dung = True
    assert (dung and not drive.exists()) != sai


def test_chep_nho_don_goi_cuc_bo_sot(nho, sai):
    bot, drive, lv = nho
    (lv / "lam-nho").mkdir()
    sot = lv / "lam-nho" / "nho-123-abc.tar.zst"
    sot.write_bytes(b"do dang")
    chep_nho.chep(bot, drive, lv, du_trong_drive=0)
    assert (not sot.exists()) != sai


def test_chep_nho_cho_khoa_ho_so(nho, sai):
    bot, drive, lv = nho
    with nc.giu_khoa(lv, "ho-so--bot-thu--a--b"):  # ho_so.py đang ghi hồ sơ a--b
        try:
            chep_nho.chep(bot, drive, lv, du_trong_drive=0)
            chep = True
        except nc.LoiNho:
            chep = False
    assert (not chep and _goi_nho(drive) == []) != sai


def test_chep_nho_tep_doi_luc_dong_goi(nho, monkeypatch, sai):
    bot, drive, lv = nho
    goc = chep_nho.gom

    def gom_roi_sua(b, l):
        tep, canh = goc(b, l)
        (bot / "MEMORY.md").write_text("mục lục tự đặt, sửa chen\n", encoding="utf-8")
        return tep, canh

    monkeypatch.setattr(chep_nho, "gom", gom_roi_sua)
    try:
        chep_nho.chep(bot, drive, lv, du_trong_drive=0)
        dung = False
    except nc.LoiNho:
        dung = True
    assert (dung and _goi_nho(drive) == []) != sai


def test_chep_nho_tep_tam_bien_mat(tmp_path):
    ra, canh = {}, []
    chep_nho._gom_tep(tmp_path / "khong-co.ghi-tam", "x", ra, canh)  # bị xóa giữa lúc liệt kê và lúc xem
    assert ra == {} and canh == []


def test_chep_nho_khong_giu_noi_dung(nho):
    bot, _, lv = nho
    tep, _ = chep_nho.gom(bot, lv)
    assert all(isinstance(v, tuple) and len(v) == 3 and isinstance(v[0], str) for v in tep.values())


# ================================================================ xác nhận hẹp 1c04748 (Neon, Helium NHẸ): chep_nho
def _tar_gia(p, muc):
    import io
    with tarfile.open(p, "w:zst") as t:
        for ten, du in muc:
            ti = tarfile.TarInfo(ten)
            ti.size = len(du)
            t.addfile(ti, io.BytesIO(du))


@pytest.mark.parametrize("hong", ["trung-ten", "manifest-khac", "manifest-hong"])
def test_kiem_goi_bat_goi_hong(tmp_path, hong, sai):
    du = b"noi dung"
    mf = {"phien_ban": 1, "bam_noi_dung": "x",
          "tep": [{"duong": "a.md", "sha256": __import__("hashlib").sha256(du).hexdigest(), "size": len(du)}]}
    du_mf = json.dumps(mf).encode()
    muc = {"trung-ten": [("MANIFEST.json", du_mf), ("a.md", du), ("a.md", du)],
           "manifest-khac": [("MANIFEST.json", json.dumps(dict(mf, bam_noi_dung="y")).encode()), ("a.md", du)],
           "manifest-hong": [("MANIFEST.json", b"{"), ("a.md", du)]}[hong]
    p = tmp_path / "g.tar.zst"
    _tar_gia(p, muc)
    try:
        chep_nho._kiem_goi(p, mf, du_mf)
        bat = False
    except nc.LoiNho:
        bat = True
    assert bat != sai


def test_kiem_goi_dung(tmp_path):
    du = b"noi dung"
    mf = {"phien_ban": 1, "bam_noi_dung": "x",
          "tep": [{"duong": "a.md", "sha256": __import__("hashlib").sha256(du).hexdigest(), "size": len(du)}]}
    du_mf = json.dumps(mf).encode()
    _tar_gia(tmp_path / "g.tar.zst", [("MANIFEST.json", du_mf), ("a.md", du)])
    chep_nho._kiem_goi(tmp_path / "g.tar.zst", mf, du_mf)


@pytest.mark.parametrize("ten", ["README.md", "nhap_tam.md", "Ghi-Chu.md"])
def test_chep_nho_tep_la_trong_ho_so(nho, ten, sai):
    bot, drive, lv = nho
    (bot / "memory" / "ho-so" / ten).write_text("ghi chú tự đặt\n", encoding="utf-8")
    kq = chep_nho.chep(bot, drive, lv, du_trong_drive=0)
    with tarfile.open(_goi_nho(drive)[0], "r:zst") as t:
        co = f"memory/ho-so/{ten}" in t.getnames()
    assert (kq["goi"] and co and any("tệp lạ" in c for c in kq["canh_bao"])) != sai


def test_chep_nho_ho_so_moi_trong_luc_chup(nho, monkeypatch, sai):
    bot, drive, lv = nho
    goc = chep_nho.gom

    def gom_roi_tao(b, l):
        (bot / "memory" / "ho-so" / "du-an--viec-moi.md").write_text("# mới\n", encoding="utf-8")  # ho_so.py tao
        return goc(b, l)

    monkeypatch.setattr(chep_nho, "gom", gom_roi_tao)
    try:
        chep_nho.chep(bot, drive, lv, du_trong_drive=0)
        dung = False
    except nc.LoiNho:
        dung = True
    assert (dung and _goi_nho(drive) == []) != sai


def test_chep_nho_nha_khoa_ho_so_khi_tai_len(nho, monkeypatch, sai):
    bot, drive, lv = nho
    goc = chep_nho.an_toan.tao_moi
    ghi_duoc = []

    def tai_len(*a, **k):
        try:
            with nc.giu_khoa(lv, "ho-so--bot-thu--a--b"):  # ho_so.py ghi trong lúc gói đang lên Drive
                ghi_duoc.append(True)
        except nc.LoiNho:
            ghi_duoc.append(False)
        return goc(*a, **k)

    monkeypatch.setattr(chep_nho.an_toan, "tao_moi", tai_len)
    chep_nho.chep(bot, drive, lv, du_trong_drive=0)
    assert (ghi_duoc == [True]) != sai


@pytest.mark.parametrize("tep", [False, True])
@pytest.mark.parametrize("dan", [False, True])
def test_chung_tu_nguoi_go(m, tep, dan, sai):
    m.tao()
    if tep:
        tin = json.loads(_tin_cl(f"<pasted_content>{CAU_1}</pasted_content>" if dan else CAU_1, "gia"))
        if not dan:
            tin.update(entrypoint="cli", origin=None)
        m.phien_tep(K_MOI, json.dumps(tin) + "\n")
    else:
        with chi_muc.mo_db(str(m.db)) as db:
            db.execute("UPDATE tin SET goc=?,nguon=? WHERE khoa=?",
                       ("[dán] " + CAU_1 if dan else CAU_1, chi_muc.NGUOI if dan else "", K1))
    assert (_chot(m, nguon="phien:" + (K_MOI if tep else K1)) == 1) != sai


@pytest.mark.parametrize("chep", [True, False])
def test_cam_ghi_cung_goc_drive(nho, monkeypatch, chep, sai):
    bot, drive, _ = nho
    lv = drive.parent / "khac"
    # Truyền Drive riêng cho chep để chốt ghi chung không che lỗi thiếu goc_drive.
    mac_dinh = bot / "gia" / "kho" if chep else drive
    monkeypatch.setenv("BO_NHO_DRIVE", str(mac_dinh))
    try:
        if chep:
            chep_nho.chep(bot, drive, lv, du_trong_drive=0)
        else:
            nc.ngoai_drive(lv)
        chan = False
    except nc.LoiNho as e:
        chan = "lồng nhau" in str(e)
    assert (chan and not lv.exists()) != sai
