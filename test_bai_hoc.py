"""Việc 5: sổ bài học có đếm lặp (cong-cu/bai_hoc.py). Câu tự đặt; mã phiên giả tiền tố 00000000-0000-4000-8000-.
Mỗi bất biến có đối chứng cố ý sai (fixture `sai`), phải trượt bằng AssertionError."""
import json
import subprocess
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).parent / "cong-cu"))
import bai_hoc  # noqa: E402
import chi_muc  # noqa: E402
import nho_chung as nc  # noqa: E402
from test_bat_bien import sai  # noqa: E402,F401

U = "00000000-0000-4000-8000-"
K = [f"claude/du-an-gia/{U}00000000010{i}.jsonl" for i in range(6)]
CAU = ["lỗi ghi đè tệp nhớ lại xảy ra lần nữa", "phép thử vẫn xanh khi gỡ mã bảo vệ",
       "quên kiểm băm trước khi ghi tệp", "lại quên chạy kiểm riêng tư trước khi đẩy",
       "ca thử bị loại khỏi lượt đột biến", "hook nhắc giờ không chạy mấy hôm nay"]
HOM_NAY = "2026-06-15"


class Moi:
    def __init__(self, tmp, capsys):
        self.tmp, self.capsys = tmp, capsys
        self.bot = tmp / "bot-thu"
        (self.bot / "memory").mkdir(parents=True)
        self.lv = tmp / "lv"
        self.db = self.lv / "chi-muc.db"
        db = chi_muc.mo_db(str(self.db))
        db.executemany("INSERT INTO tin(uuid,khoa,ts,goc,kd,nguon) VALUES(?,?,?,?,?,?)",
                       [(f"t{i}", K[i], "2026-06-01T03:00:00Z", CAU[i], "", chi_muc.NGUOI) for i in range(6)])
        db.commit()
        db.close()
        for i in range(6):
            p = tmp / "phien" / K[i]
            p.parent.mkdir(parents=True, exist_ok=True)
            p.write_text(json.dumps({"type": "user", "entrypoint": "claude-desktop", "origin": {"kind": "human"},
                                     "message": {"content": CAU[i]}}) + "\n", encoding="utf-8")
        self.gh = {}

    def chay_gh(self, doi_so):
        duong = doi_so[-1]
        return subprocess.CompletedProcess(doi_so, 0 if duong in self.gh else 1, json.dumps(self.gh.get(duong)), "")

    def chay(self, *args, hom_nay=HOM_NAY):
        lenh, rest = args[0], list(args[1:])
        argv = [lenh, *rest, "--bot", str(self.bot), "--lam-viec", str(self.lv), "--chi-muc", str(self.db),
                "--nguon-phien", str(self.tmp / "phien"), "--hom-nay", hom_nay]
        self.capsys.readouterr()
        ma = bai_hoc.main(argv, chay_gh=self.chay_gh)
        self.ra = "".join(self.capsys.readouterr())
        return ma

    def tao(self, nt="luôn kiểm băm trước khi ghi", nhom="thuong", *them):
        return self.chay("tao", "--nguyen-tac", nt, "--nhom", nhom, "--dau-hieu", "sắp ghi tệp",
                         "--ap-cho", "công cụ ghi tệp", *them)

    def gap(self, ma, i, ngay="2026-06-01", loai="gap", hom_nay=HOM_NAY):
        return self.chay(loai, ma, "--trich", CAU[i], "--ngay", ngay, "--nguon", f"phien:{K[i]}", hom_nay=hom_nay)

    def tep(self, ten="loi"):
        return self.bot / "memory" / "bai-hoc" / f"{ten}.md"

    def dong(self, ten="loi"):
        return self.tep(ten).read_text("utf-8").splitlines()

    def viet(self, dong, ten="loi"):
        self.tep(ten).write_text("\n".join(dong) + "\n", encoding="utf-8")  # sửa tay (giả)


@pytest.fixture
def m(tmp_path, capsys, monkeypatch):
    monkeypatch.setenv("BO_NHO_THU", "1")
    return Moi(tmp_path, capsys)


# ================================================================ tạo, mã
def test_tao_cap_ma_tang(m):
    assert m.tao() == 0, m.ra
    assert m.tao("không đẩy khi chưa kiểm riêng tư") == 0, m.ra
    assert [d for d in m.dong() if d.startswith("## ")] == [
        "## BH-1 [thuong] luôn kiểm băm trước khi ghi", "## BH-2 [thuong] không đẩy khi chưa kiểm riêng tư"]
    assert m.chay("kiem") == 0, m.ra


def test_hai_phien_tao_cung_luc(m, sai):
    assert m.tao() == 0
    with nc.giu_khoa(m.lv, "bai-hoc--bot-thu"):
        ma = m.tao("bài thứ hai")
    assert (ma == 1 and "phiên khác đang ghi" in m.ra) != sai


def test_ma_khong_tai_dung(m, sai):
    m.tao()
    m.tao("bài hai")
    m.chay("chuyen", "BH-2", "--sang", "quy-trinh")
    m.tao("bài ba")
    assert ("## BH-3 [thuong] bài ba" in m.dong()) != sai


# ================================================================ nguồn
def test_gap_dung_nguon(m):
    m.tao()
    assert m.gap("BH-1", 0) == 0, m.ra
    assert m.chay("kiem") == 0, m.ra


def test_gap_thieu_nguon(m, sai):
    m.tao()
    with pytest.raises(SystemExit) as e:
        m.chay("gap", "BH-1", "--trich", CAU[0], "--ngay", "2026-06-01")
    assert (e.value.code == 2) != sai


def test_gap_trich_khong_khop_phien(m, sai):
    m.tao()
    ma = m.chay("gap", "BH-1", "--trich", CAU[1], "--ngay", "2026-06-01", "--nguon", f"phien:{K[0]}")
    assert (ma == 1) != sai


def test_gap_thieu_owner_repo(m, sai):
    m.tao()
    ma = m.chay("gap", "BH-1", "--trich", CAU[0], "--ngay", "2026-06-01", "--nguon", "kho#7")
    assert (ma == 2) != sai


def test_gap_nguon_pr_tac_tu_viet(m):
    """Bản ghi lỗi thường do bên soát (tác tử) viết: sổ nhận đoạn có dấu tác tử, khác hồ sơ (chỉ lời người dùng)."""
    m.tao()
    m.gh = {"repos/chu/kho/issues/3": {"number": 3, "title": "t", "body": "x", "pull_request": {}},
            "repos/chu/kho/issues/3/comments": [[{"body": f"[DUET vòng 1]\n{CAU[2]}"}]],
            "repos/chu/kho/pulls/3/reviews": [[]], "repos/chu/kho/pulls/3/comments": [[]]}
    assert m.chay("gap", "BH-1", "--trich", CAU[2], "--ngay", "2026-06-01", "--nguon", "chu/kho#3") == 0, m.ra
    m.gh = {}
    assert m.chay("kiem") == 0, m.ra  # ngoại tuyến: so băm đã lưu


# ================================================================ ghi, chỉ thêm, đếm
def test_ghi_trung(m, sai):
    m.tao()
    m.gap("BH-1", 0)
    assert (m.gap("BH-1", 0) == 1 and "không ghi trùng" in m.ra) != sai


@pytest.mark.parametrize("cach", ["xoa", "sua"])
def test_xoa_sua_ban_ghi(m, cach, sai):
    m.tao()
    m.gap("BH-1", 0)
    m.viet([("" if cach == "xoa" else d.replace("lần nữa", "lần đầu")) if d.startswith("- gap ") else d
            for d in m.dong()])
    assert (m.chay("kiem") == 1) != sai


def test_doi_chung_vong_doi_khong_bao_sua(m):
    """chuyen, chan, gop đổi dòng vòng đời và tệp chứa: kiem vẫn đạt."""
    m.tao()
    m.tao("bài hai")
    m.tao("bài ba")
    m.gap("BH-1", 0)
    m.gap("BH-2", 1)
    assert m.chay("chuyen", "BH-1", "--sang", "ghi-tep") == 0, m.ra
    assert m.chay("chuyen", "BH-1", "--sang", "loi") == 0, m.ra
    script = m.tmp / "chan.py"
    script.write_text("x = 1\n", encoding="utf-8")
    assert m.chay("chan", "BH-1", "--gia-tri", f"may script: {script.as_posix()}", "--da-chan") == 0, m.ra
    assert m.chay("gop", "BH-2", "--vao", "BH-1", "--mang", "cu") == 0, m.ra
    assert m.chay("kiem") == 0, m.ra


def test_gop_dem_cong_don(m, sai):
    m.tao()
    m.tao("bài hai")
    m.gap("BH-1", 0)
    m.gap("BH-2", 1)
    assert m.chay("gop", "BH-1", "--vao", "BH-2", "--mang", "cu") == 0, m.ra
    assert (m.chay("kiem") == 1 and "BH-2: đã lặp 2 lần" in m.ra) != sai


def test_tu_gap_hai_phai_co_chan(m, sai):
    m.tao()
    m.gap("BH-1", 0)
    m.gap("BH-1", 1)
    assert (m.chay("kiem") == 1) != sai
    assert m.chay("chan", "BH-1", "--gia-tri", "chua chưa có cách chặn bằng máy (hạn xét: 2026-07-01)") == 0, m.ra
    assert m.chay("kiem") == 0, m.ra


def test_vong_gop(m, sai):
    m.tao()
    m.tao("bài hai")
    m.viet([d.replace("trang-thai: theo-doi", "trang-thai: da-gop-vao BH-2") if i < 6 else
            d.replace("trang-thai: theo-doi", "trang-thai: da-gop-vao BH-1") for i, d in enumerate(m.dong())])
    assert (m.chay("kiem") == 1 and "vòng gộp" in m.ra) != sai


def test_gop_vao_bai_da_gop(m, sai):
    """Neon NHẸ b (xác nhận 7d67c9d): chặn chuỗi A -> B -> C làm rơi gap của A."""
    m.tao()
    m.tao("bài hai")
    m.tao("bài ba")
    m.chay("gop", "BH-2", "--vao", "BH-3", "--mang", "cu")
    assert (m.chay("gop", "BH-1", "--vao", "BH-2", "--mang", "cu") == 1) != sai


# ================================================================ chan
@pytest.mark.parametrize("gt,mong", [
    ("", 2), ("chua chưa có cách", 2), ("may thu: x", 2)])
def test_chan_khong_dung_cau_truc(m, gt, mong, sai):
    m.tao()
    assert (m.chay("chan", "BH-1", "--gia-tri", gt) == mong) != sai


def test_da_chan_ma_la_mem(m, sai):
    m.tao()
    (m.bot / "MEMORY.md").write_text("## Quy tắc\n", encoding="utf-8")
    assert (m.chay("chan", "BH-1", "--gia-tri", "mem luat-nap: MEMORY.md:## Quy tắc", "--da-chan") == 2) != sai


def _anh_xa(m, kho="chu/kho"):
    goc = m.tmp / "kho"
    (goc / ".github" / "workflows").mkdir(parents=True)
    (goc / "test_a.py").write_text("def test_co_that():\n    assert 2 + 2 == 4\n", encoding="utf-8")
    (goc / ".github" / "workflows" / "kiem.yml").write_text("- name: Đột biến mã bảo vệ\n", encoding="utf-8")
    (m.lv / "anh-xa-kho.json").write_text(json.dumps({kho: str(goc)}), encoding="utf-8")


@pytest.mark.parametrize("gt", ["may phep-thu: chu/kho:test_a.py::test_co_that",
                                "may ci: chu/kho:kiem.yml:Đột biến mã bảo vệ"])
def test_chan_may_co_that(m, gt):
    m.tao()
    _anh_xa(m)
    assert m.chay("chan", "BH-1", "--gia-tri", gt, "--da-chan") == 0, m.ra
    assert m.chay("kiem") == 0, m.ra


@pytest.mark.parametrize("gt", ["may phep-thu: chu/kho:test_khong_co.py::test_co_that",
                                "may phep-thu: chu/kho:test_a.py::test_khong_co",
                                "may ci: chu/kho:kiem.yml:Bước không có",
                                "may script: D:/khong-co/chan.py"])
def test_chan_may_khong_co(m, gt, sai):
    m.tao()
    _anh_xa(m)
    assert (m.chay("chan", "BH-1", "--gia-tri", gt) == 1) != sai


def test_chan_mem_muc_khong_co(m, sai):
    m.tao()
    (m.bot / "MEMORY.md").write_text("## Quy tắc khác\n", encoding="utf-8")
    assert (m.chay("chan", "BH-1", "--gia-tri", "mem luat-nap: MEMORY.md:## Quy tắc ghi") == 1) != sai


def test_chan_hook_cum_khong_co(m, sai):
    m.tao()
    (m.lv / "phan-xa.json").write_text(json.dumps({"cum": {"nhac-gio": {}}}), encoding="utf-8")
    assert (m.chay("chan", "BH-1", "--gia-tri", "may hook: cum-khong-co") == 1) != sai
    assert m.chay("chan", "BH-1", "--gia-tri", "may hook: nhac-gio") == 0, m.ra


def test_chan_chua_qua_han(m, sai):
    m.tao()
    assert m.chay("chan", "BH-1", "--gia-tri", "chua chờ việc 4 (hạn xét: 2026-06-20)") == 0, m.ra
    assert (m.chay("kiem", hom_nay="2026-06-21") == 1 and "quá hạn" in m.ra) != sai


def test_chan_may_kho_chua_anh_xa_kiem_mang_luc_ghi(m):
    import base64
    m.tao()
    m.gh = {"repos/chu/kho-khac/contents/t.py": {"encoding": "base64",
                                                "content": base64.b64encode(b"def test_x():\n    assert 2 + 2 == 4\n").decode()}}
    assert m.chay("chan", "BH-1", "--gia-tri", "may phep-thu: chu/kho-khac:t.py::test_x") == 0, m.ra
    m.gh = {}
    assert m.chay("kiem") == 0 and "chưa có ánh xạ" in m.ra  # ngoại tuyến: chỉ cảnh báo


def test_chan_kho_chua_anh_xa_khong_co_that(m, sai):
    m.tao()
    m.gh = {}  # gh không thấy tệp: chan đối phó trỏ kho bịa bị từ chối ngay lúc ghi
    assert (m.chay("chan", "BH-1", "--gia-tri", "may phep-thu: bia/bia:t.py::test_x", "--da-chan") == 1) != sai


# ================================================================ lõi
def test_loi_bai_thu_16(m, sai):
    for i in range(15):
        assert m.tao(f"bài số {i}") == 0, m.ra
    assert (m.tao("bài số 16") == 1 and "lõi đầy" in m.ra) != sai
    assert m.tao("bài số 16", "thuong", "--mang", "khac") == 0, m.ra


def test_loi_qua_4000_byte(m, sai):
    dai = "x" * 900
    ma = [m.chay("tao", "--nguyen-tac", f"bài {i}", "--nhom", "thuong", "--dau-hieu", dai, "--ap-cho", "y")
          for i in range(5)]
    assert (ma[:4] == [0] * 4 and ma[4] == 1 and len(m.tep().read_bytes()) <= 4000) != sai


def test_khong_day_bai_an_toan(m, sai):
    m.tao("không ghi đè dữ liệu", "an-toan")
    assert (m.chay("chuyen", "BH-1", "--sang", "khac") == 1) != sai


def test_ngoai_le_qua_han(m, sai):
    m.tao("không ghi đè dữ liệu", "an-toan")
    assert m.chay("ngoai-le", "BH-1", "--den", "2026-06-20", "--duyet", "chủ máy") == 0, m.ra
    assert (m.chay("kiem", hom_nay="2026-06-21") == 1 and "ngoại lệ" in m.ra) != sai


# ================================================================ luật 30 ngày
def _hook(m, nhip=None, khop=None):
    (m.lv / "phan-xa.json").write_text(json.dumps({"cum": {"nhac-gio": {}}}), encoding="utf-8")
    tk = m.lv / "hook-thong-ke"
    tk.mkdir(parents=True, exist_ok=True)
    if nhip:
        (tk / "_chay.txt").write_text(nhip + "\n", encoding="utf-8")
    if khop:
        (tk / "nhac-gio.txt").write_text(khop + "\n", encoding="utf-8")


def _bai_hook(m, ngay_gap="2026-04-01", ngay_chan="2026-04-01"):
    m.tao()
    m.gap("BH-1", 5, ngay=ngay_gap, hom_nay=ngay_chan)
    assert m.chay("chan", "BH-1", "--gia-tri", "may hook: nhac-gio", "--da-chan", hom_nay=ngay_chan) == 0, m.ra


def test_hook_31_ngay_de_xuat(m, sai):
    _hook(m, nhip="2026-05-05")
    _bai_hook(m)
    assert (m.chay("kiem", hom_nay="2026-05-06") == 0 and "ĐỀ XUẤT TẮT" in m.ra) != sai
    assert "trang-thai: da-chan" in m.dong()[4] or any("trang-thai: da-chan" in d for d in m.dong())  # không tự tắt


@pytest.mark.parametrize("kieu", ["29-ngay", "cum-vua-khop", "nhip-tim-cu", "chan-vua-gan"])
def test_hook_doi_chung(m, kieu, sai):
    nhip = "2026-04-25" if kieu == "nhip-tim-cu" else "2026-05-05"
    _hook(m, nhip=nhip, khop="2026-05-03" if kieu == "cum-vua-khop" else None)
    if kieu == "chan-vua-gan":  # Neon NHẸ a: gap cũ 40 ngày nhưng chan mới gán hôm qua
        _bai_hook(m, ngay_gap="2026-03-27", ngay_chan="2026-05-05")
    else:
        _bai_hook(m, ngay_chan="2026-04-07" if kieu == "29-ngay" else "2026-04-01")
    m.chay("kiem", hom_nay="2026-05-06")
    assert ("ĐỀ XUẤT TẮT" not in m.ra and (kieu != "nhip-tim-cu" or "có thể hỏng" in m.ra)) != sai


def test_mem_31_ngay(m, sai):
    (m.bot / "MEMORY.md").write_text("## Quy tắc ghi\n", encoding="utf-8")
    m.tao()
    assert m.chay("chan", "BH-1", "--gia-tri", "mem luat-nap: MEMORY.md:## Quy tắc ghi", hom_nay="2026-04-01") == 0
    m.chay("kiem", hom_nay="2026-05-06")
    assert ("ĐỀ XUẤT TẮT" in m.ra) != sai
    (m.bot / "MEMORY.md").write_text("## Mục khác\n", encoding="utf-8")
    m.chay("kiem", hom_nay="2026-05-06")
    assert "ĐỀ XUẤT TẮT" not in m.ra and "chan trỏ mục không có" in m.ra


def test_phep_thu_khong_ap_30_ngay(m):
    _anh_xa(m)
    m.tao()
    assert m.chay("chan", "BH-1", "--gia-tri", "may phep-thu: chu/kho:test_a.py::test_co_that", "--da-chan",
                  hom_nay="2026-04-01") == 0
    m.chay("kiem", hom_nay="2026-06-15")
    assert "ĐỀ XUẤT" not in m.ra


# ================================================================ bản kê
def test_ban_ke_thieu(m, sai):
    m.tao()
    nc.duong_so(m.lv, "bai-hoc--bot-thu").unlink()
    assert (m.chay("kiem") == 1) != sai


def test_dong_ghi_lech_bai(m, sai):
    m.tao()
    m.tao("bài hai")
    m.gap("BH-1", 0)
    d = m.dong()
    g = [x for x in d if x.startswith("- gap ")][0]
    d.remove(g)
    d.append(g)  # chuyển tay bản ghi của BH-1 xuống dưới BH-2 (cùng tệp)
    m.viet(d)
    assert (m.chay("kiem") == 1 and "mã khác bài" in m.ra) != sai


def test_da_chan_mem_sua_tay(m, sai):
    (m.bot / "MEMORY.md").write_text("## Quy tắc\n", encoding="utf-8")
    m.tao()
    assert m.chay("chan", "BH-1", "--gia-tri", "mem luat-nap: MEMORY.md:## Quy tắc") == 0, m.ra
    m.viet([d.replace("trang-thai: theo-doi", "trang-thai: da-chan") for d in m.dong()])  # dòng vòng đời, không băm
    assert (m.chay("kiem") == 1 and "da-chan chỉ hợp lệ" in m.ra) != sai


def test_chuyen_tay_bai_giua_tep(m):
    """Bài và bản ghi được chuyển nguyên văn giữa các tệp của sổ (bản kê toàn sổ)."""
    m.tao()
    m.tao("bài hai")
    m.gap("BH-2", 1)
    d = m.dong()
    i = d.index("## BH-2 [thuong] bài hai")
    m.viet(["# Sổ bài học · quy-trinh", ""] + d[i:], "quy-trinh")
    m.viet(d[:i])
    assert m.chay("kiem") == 0, m.ra



# ================================================================ phản biện 7afeb56
@pytest.mark.parametrize("kieu", ["khac-nhom", "an-toan-ra-mang"])
def test_gop_khong_day_an_toan(m, kieu, sai):
    m.tao("không ghi đè dữ liệu", "an-toan")
    if kieu == "khac-nhom":  # cả hai ở lõi: chỉ phép «cùng nhóm» chặn
        m.tao("bài thường", "thuong")
    else:
        m.tao("không xóa tệp người dùng", "an-toan", "--mang", "khac")
    assert (m.chay("gop", "BH-1", "--vao", "BH-2", "--mang", "khac") == 1) != sai


def test_chuyen_tay_an_toan_khoi_loi(m, sai):
    m.tao("không ghi đè dữ liệu", "an-toan")
    d = m.dong()
    m.viet(["# Sổ bài học · khac", ""] + d[2:], "khac")
    m.viet(d[:2])
    assert (m.chay("kiem") == 1 and "an-toan" in m.ra) != sai


@pytest.mark.parametrize("doi", ["trang-thai: theo-doi|trang-thai: da-chan", "ap-cho: công cụ ghi tệp|ap-cho: x"])
def test_sua_tay_vong_doi(m, doi, sai):
    m.tao()
    m.gap("BH-1", 0)
    a, b = doi.split("|")
    m.viet([d.replace(a, b) for d in m.dong()])
    bat = m.chay("kiem") == 1 and "khác bản kê" in m.ra
    assert (bat if "trang-thai" in a else not bat) != sai  # dòng vòng đời bị bắt; dòng mô tả thì không


@pytest.mark.parametrize("gt,mong", [
    ("mem luat-nap: memory/bai-hoc/loi.md:luôn kiểm băm trước khi ghi", 1),
    ("mem luat-nap: MEMORY.md:-", 1),
    ("may script: chan.py", 1),
    ("chua chờ (hạn xét: 2026-12-31)", 2)])
def test_chan_doi_pho(m, gt, mong, sai):
    (m.bot / "MEMORY.md").write_text("- a\n## Quy tắc ghi tệp\n", encoding="utf-8")
    (m.tmp / "doc.txt").write_text("x", encoding="utf-8")
    m.tao()
    assert (m.chay("chan", "BH-1", "--gia-tri", gt) == mong) != sai


def test_chan_script_khong_phai_script(m, sai):
    m.tao()
    (m.tmp / "doc.txt").write_text("x", encoding="utf-8")
    assert (m.chay("chan", "BH-1", "--gia-tri", f"may script: {(m.tmp / 'doc.txt').as_posix()}") == 1) != sai


def test_ngoai_le_chi_an_toan_co_han(m, sai):
    m.tao()
    assert (m.chay("ngoai-le", "BH-1", "--den", "2026-06-20", "--duyet", "chủ máy") == 1) != sai
    m.tao("không ghi đè dữ liệu", "an-toan")
    assert (m.chay("ngoai-le", "BH-2", "--den", "2026-12-31", "--duyet", "chủ máy") == 2) != sai


def test_trung_nguon_chuan_hoa(m, sai):
    m.tao()
    m.gh = {f"repos/{k}/issues/3": {"number": 3, "title": "t", "body": CAU[2], "pull_request": {}}
            for k in ("chu/kho", "Chu/Kho")}
    for k in ("chu/kho", "Chu/Kho"):
        m.gh.update({f"repos/{k}/issues/3/comments": [[]], f"repos/{k}/pulls/3/reviews": [[]],
                     f"repos/{k}/pulls/3/comments": [[]]})
    assert m.chay("gap", "BH-1", "--trich", CAU[2], "--ngay", "2026-06-01", "--nguon", "chu/kho#3") == 0, m.ra
    assert (m.chay("gap", "BH-1", "--trich", CAU[2], "--ngay", "2026-06-01", "--nguon", "Chu/Kho#3") == 1) != sai


def test_bo_dem_so_khong_lam_bang_chung_ho_so(m, sai):
    """Mục do sổ bài học lưu (nhận đoạn tác tử viết) không được hồ sơ dùng làm bằng chứng lời người dùng."""
    test_gap_nguon_pr_tac_tu_viet(m)
    assert (not nc.da_xac_minh(m.lv, "chu/kho#3", CAU[2])
            and nc.da_xac_minh(m.lv, "chu/kho#3", CAU[2], chi_nguoi_dung=False)) != sai


def test_nguon_mang_ngoai_tuyen_gia(m, sai):
    test_gap_nguon_pr_tac_tu_viet(m)
    p = nc.duong_nguon_xac_minh(m.lv)
    o = json.loads(p.read_text("utf-8"))
    o["muc"] = []
    p.write_text(json.dumps(o), encoding="utf-8")
    assert (m.chay("kiem") == 1) != sai


@pytest.mark.parametrize("hong", ["ngay", "anh-xa"])
def test_kiem_khong_sap(m, hong, sai):
    _hook(m, nhip="2026-06-14")
    m.tao()
    m.gap("BH-1", 5)
    assert m.chay("chan", "BH-1", "--gia-tri", "may hook: nhac-gio", "--da-chan") == 0, m.ra
    if hong == "ngay":
        m.viet([d.replace("2026-06-01", "2026-02-30") for d in m.dong()])
    else:
        (m.lv / "anh-xa-kho.json").write_text('{"chu/kho": 3}', encoding="utf-8")
    assert (m.chay("kiem") == 1 and "Traceback" not in m.ra) != sai


def test_chep_nho_bo_so_bot_khac(m, sai):
    import chep_nho
    m.tao()
    (m.lv / "so-dong" / "bai-hoc--bot-khac.json").write_text("{}", encoding="utf-8")
    tep, _ = chep_nho.gom(m.bot, m.lv)
    assert ("lam-viec/so-dong/bai-hoc--bot-thu.json" in tep
            and "lam-viec/so-dong/bai-hoc--bot-khac.json" not in tep) != sai



# ================================================================ kiểm mù 15dc51d (Neon, Helium)
# ---- lỗi lặp «luật sống khóa chết lệnh ghi» (phản biện 7afeb56 lõi đầy -> Neon NẶNG): chặn gốc bằng phép thử bất
#      biến «vi phạm luật sống thì kiem mã 1 nhưng lệnh ghi vẫn chạy», cho mọi loại luật sống
def _vi_pham(m, kieu):
    if kieu == "gap2-khong-chan":
        m.tao()
        m.gap("BH-1", 0)
        m.gap("BH-1", 1)
    elif kieu == "ngoai-le-qua-han":
        m.tao("không ghi đè dữ liệu", "an-toan")
        assert m.chay("ngoai-le", "BH-1", "--den", "2026-06-20", "--duyet", "chủ máy") == 0, m.ra
    elif kieu == "chua-qua-han":
        m.tao()
        assert m.chay("chan", "BH-1", "--gia-tri", "chua chờ (hạn xét: 2026-06-20)") == 0, m.ra
    elif kieu == "chan-tro-mat":
        (m.bot / "MEMORY.md").write_text("## Quy tắc ghi tệp\n", encoding="utf-8")
        m.tao()
        assert m.chay("chan", "BH-1", "--gia-tri", "mem luat-nap: MEMORY.md:## Quy tắc ghi tệp") == 0, m.ra
        (m.bot / "MEMORY.md").write_text("## Mục khác hẳn\n", encoding="utf-8")


@pytest.mark.parametrize("kieu", ["gap2-khong-chan", "ngoai-le-qua-han", "chua-qua-han", "chan-tro-mat"])
def test_luat_song_khong_khoa_lenh_ghi(m, kieu, sai):
    _vi_pham(m, kieu)
    bao = m.chay("kiem", hom_nay="2026-06-21") == 1
    ghi = m.tao("bài mới ở mảng", "thuong", "--mang", "khac") == 0
    sua = (m.chay("ngoai-le", "BH-1", "--den", "2026-07-01", "--duyet", "chủ máy", hom_nay="2026-06-21") == 0
           if kieu == "ngoai-le-qua-han" else True)
    assert (bao and ghi and sua) != sai


# ---- Neon VỪA 1, Helium VỪA 4: đếm lặp theo nguồn trên cả nhóm gộp; không ghi vào bài đã gộp
def test_gop_cung_nguon_dem_mot(m, sai):
    m.tao()
    m.tao("bài hai")
    m.gap("BH-1", 0)
    m.gap("BH-2", 0)  # cùng một sự cố lỡ ghi ở hai bài
    m.chay("gop", "BH-1", "--vao", "BH-2", "--mang", "cu")
    assert (m.chay("kiem") == 0) != sai


def test_ghi_vao_bai_da_gop(m, sai):
    m.tao()
    m.tao("bài hai")
    m.chay("gop", "BH-1", "--vao", "BH-2", "--mang", "cu")
    assert (m.gap("BH-1", 3) == 1) != sai


# ---- Neon VỪA 2: khoi-tao-lai cho sổ
def _goi_so(m):
    import chep_nho
    (m.tmp / "dong-bo" / "drive").mkdir(parents=True, exist_ok=True)
    chep_nho.chep(m.bot, m.tmp / "dong-bo" / "drive", m.lv, du_trong_drive=0)
    return str(sorted((m.tmp / "dong-bo" / "drive" / "nho" / "bot-thu").glob("nho-*.tar.zst"))[0])


def test_khoi_tao_lai_so(m):
    m.tao()
    m.gap("BH-1", 0)
    goi = _goi_so(m)
    m.tao("bài sau bản sao")
    nc.duong_so(m.lv, "bai-hoc--bot-thu").write_text("{", encoding="utf-8")
    assert m.chay("khoi-tao-lai", "--xac-nhan", "--tu-goi", goi) == 0, m.ra
    assert m.chay("kiem") == 0 and "dựng lại" in m.ra, m.ra


@pytest.mark.parametrize("kieu", ["ban-ke-con-tot", "mat-gap"])
def test_khoi_tao_lai_so_tu_choi(m, kieu, sai):
    m.tao()
    m.gap("BH-1", 0)
    goi = _goi_so(m)
    if kieu == "mat-gap":
        m.viet([d for d in m.dong() if not d.startswith("- gap ")])
        nc.duong_so(m.lv, "bai-hoc--bot-thu").unlink()
    else:
        m.tao("bài hai")  # thêm hợp lệ, bản kê vẫn tốt: chỉ phép «bản kê còn tốt» chặn dựng lại
    assert (m.chay("khoi-tao-lai", "--xac-nhan", "--tu-goi", goi) == 1) != sai


# ---- Neon VỪA 3, Helium VỪA 2, 3: chan phep-thu/ci không ra ngoài kho, khớp def thật
@pytest.mark.parametrize("gt", ["may phep-thu: chu/kho:../ngoai.py::test_co_that",
                                "may phep-thu: chu/kho:test_chu_thich.py::test_x"])
def test_chan_phep_thu_doi_pho(m, gt, sai):
    m.tao()
    _anh_xa(m)
    (m.tmp / "ngoai.py").write_text("def test_co_that():\n    assert 2 + 2 == 4\n", encoding="utf-8")
    (m.tmp / "kho" / "test_chu_thich.py").write_text("# def test_x():\nx = 'def test_x'\n", encoding="utf-8")
    assert (m.chay("chan", "BH-1", "--gia-tri", gt) == 1) != sai


def test_chan_phep_thu_async(m):
    m.tao()
    _anh_xa(m)
    (m.tmp / "kho" / "test_b.py").write_text("async def test_y():\n    assert 2 + 2 == 4\n", encoding="utf-8")
    assert m.chay("chan", "BH-1", "--gia-tri", "may phep-thu: chu/kho:test_b.py::test_y", "--da-chan") == 0, m.ra


# ---- Helium VỪA 1: hook khi chưa có bảng phản xạ
def test_chan_hook_chua_co_bang(m, sai):
    m.tao()
    assert (m.chay("chan", "BH-1", "--gia-tri", "may hook: ten-bia", "--da-chan") == 1) != sai


# ---- NHẸ
def test_nhip_tim_hong(m, sai):
    _hook(m)
    (m.lv / "hook-thong-ke" / "_chay.txt").write_text("hỏng\n", encoding="utf-8")  # ghi hỏng hôm nay
    _bai_hook(m)
    m.chay("kiem", hom_nay="2026-05-06")
    assert ("có thể hỏng" in m.ra and "ĐỀ XUẤT" not in m.ra) != sai


def test_chua_ngay_khong_co_that(m, sai):
    m.tao()
    assert (m.chay("chan", "BH-1", "--gia-tri", "chua chờ (hạn xét: 2026-02-30)") == 2) != sai


def test_hook_lech_khong_de_xuat(m, sai):
    _hook(m, nhip="2026-05-05")
    _bai_hook(m)
    (m.lv / "phan-xa.json").write_text(json.dumps({"cum": {}}), encoding="utf-8")
    m.chay("kiem", hom_nay="2026-05-06")
    assert ("ĐỀ XUẤT TẮT" not in m.ra) != sai


def test_ngoai_le_can_duyet(m, sai):
    m.tao("không ghi đè dữ liệu", "an-toan")
    with pytest.raises(SystemExit) as e:
        m.chay("ngoai-le", "BH-1", "--den", "2026-06-20")
    assert (e.value.code == 2) != sai



# ---- xác nhận hẹp 92284b8 (Helium VỪA, Neon/Helium NHẸ)
def test_khoi_tao_lai_khong_rua_an_toan_roi_loi(m, sai):
    m.tao("không ghi đè dữ liệu", "an-toan")
    goi = _goi_so(m)
    d = m.dong()
    m.viet(["# Sổ bài học · khac", ""] + d[2:], "khac")
    m.viet(d[:2])
    nc.duong_so(m.lv, "bai-hoc--bot-thu").unlink()
    assert (m.chay("khoi-tao-lai", "--xac-nhan", "--tu-goi", goi) == 1) != sai


def test_thieu_nguoi_duyet_khi_dung_lai(m, sai):
    m.tao("không ghi đè dữ liệu", "an-toan")
    m.chay("ngoai-le", "BH-1", "--den", "2026-06-20", "--duyet", "chủ máy")
    goi = _goi_so(m)
    m.viet([x for x in m.dong() if not x.startswith("- duyet-ngoai-le:")])
    nc.duong_so(m.lv, "bai-hoc--bot-thu").unlink()
    assert (m.chay("khoi-tao-lai", "--xac-nhan", "--tu-goi", goi) == 1) != sai


# ---- sửa 3 điểm nhẹ f2cca6c (ràng buộc da-gop-vao trong kiem_day_du/khoi-tao-lai)
@pytest.mark.parametrize("kieu", ["khac-nhom", "an-toan-ra-mang"])
def test_khoi_tao_lai_khong_rua_gop_an_toan(m, kieu, sai):
    m.tao("không ghi đè dữ liệu", "an-toan")
    if kieu == "khac-nhom":  # đích thuong ở lõi: chỉ kiểm cùng nhóm chặn
        m.tao("bài thường", "thuong")
    else:
        m.tao("không xóa tệp người dùng", "an-toan", "--mang", "khac")
    goi = _goi_so(m)
    d = m.dong()
    if kieu == "khac-nhom":
        i = d.index("## BH-2 [thuong] bài thường")
        bh1 = [x.replace("trang-thai: theo-doi", "trang-thai: da-gop-vao BH-2") for x in d[2:i]]
        m.viet(["# Sổ bài học · cu", ""] + bh1, "cu")
        m.viet(d[:2] + d[i:])
    else:
        bh1 = [x.replace("trang-thai: theo-doi", "trang-thai: da-gop-vao BH-2") for x in d[2:]]
        m.viet(["# Sổ bài học · cu", ""] + bh1, "cu")
        m.viet(d[:2])
    nc.duong_so(m.lv, "bai-hoc--bot-thu").unlink()
    assert (m.chay("khoi-tao-lai", "--xac-nhan", "--tu-goi", goi) == 1) != sai


def test_kiem_gop_an_toan_o_loi_ra_mang(m, sai):
    m.tao("không ghi đè dữ liệu", "an-toan")
    m.tao("không xóa tệp người dùng", "an-toan", "--mang", "khac")
    m.viet([x.replace("trang-thai: theo-doi", "trang-thai: da-gop-vao BH-2") for x in m.dong()])
    assert (m.chay("kiem") == 1 and "gộp ra ngoài lõi" in m.ra) != sai


def test_khoi_tao_lai_cho_phep_gop_an_toan_hop_le(m):
    """Bài an-toan ở lõi gộp hợp lệ vào bài an-toan ở lõi: khoi-tao-lai vẫn đạt."""
    m.tao("không ghi đè dữ liệu", "an-toan")
    m.tao("không xóa tệp người dùng", "an-toan")
    goi = _goi_so(m)
    assert m.chay("gop", "BH-1", "--vao", "BH-2", "--mang", "cu") == 0, m.ra
    nc.duong_so(m.lv, "bai-hoc--bot-thu").unlink()
    assert m.chay("khoi-tao-lai", "--xac-nhan", "--tu-goi", goi) == 0, m.ra


@pytest.mark.parametrize("doi_chan", [False, True])
def test_chan_chua_gia_han(m, doi_chan, sai):
    assert m.tao() == 0
    assert m.chay("chan", "BH-1", "--gia-tri", "chua chờ (hạn xét: 2026-06-30)") == 0
    if doi_chan:
        _anh_xa(m)
        assert m.chay("chan", "BH-1", "--gia-tri", "may phep-thu: chu/kho:test_a.py::test_co_that") == 0
    assert m.chay("chan", "BH-1", "--gia-tri", "chua chờ (hạn xét: 2026-08-14)", hom_nay="2026-07-01") == 0
    ma = m.chay("chan", "BH-1", "--gia-tri", "chua chờ nữa (hạn xét: 2026-08-15)", hom_nay="2026-07-02")
    assert (ma == 2 and "- ngay-chua-dau: 2026-06-15" in m.dong()) != sai


def test_chan_chua_kiem_moc(m, sai):
    assert m.tao() == 0
    assert m.chay("chan", "BH-1", "--gia-tri", "chua chờ (hạn xét: 2026-06-30)") == 0
    m.viet([d.replace("2026-06-30", "2026-08-15") for d in m.dong()])
    assert (m.chay("kiem") == 1 and "vượt 60 ngày" in m.ra) != sai


@pytest.mark.parametrize("ma", [
    "@pytest.mark.skip\ndef test_x(): assert 1",
    "@pytest.mark.skipif(True, reason='chờ')\ndef test_x(): assert 1",
    "@pytest.mark.xfail(strict=True)\ndef test_x(): assert 1",
    "def test_x(): pytest.skip()",
    "def test_x(): pytest.xfail()",
    "async def test_x(): pass",
    "def test_x():\n    'mô tả'\n    ...",
    "def test_x():\n    # chưa viết",
])
def test_chan_phep_thu_bo_qua(m, ma, sai):
    assert m.tao() == 0
    _anh_xa(m)
    (m.tmp / "kho" / "test_a.py").write_text(ma, encoding="utf-8")
    assert (m.chay("chan", "BH-1", "--gia-tri", "may phep-thu: chu/kho:test_a.py::test_x") == 1) != sai


@pytest.mark.parametrize("duoi", ["", "\n        assert 1"])
def test_chan_phep_thu_skiptest(m, duoi, sai):
    assert m.tao() == 0
    _anh_xa(m)
    ma = "import unittest\nclass TestGhi(unittest.TestCase):\n    def test_x(self):\n        self.skipTest('chờ')" + duoi
    (m.tmp / "kho" / "test_a.py").write_text(ma, encoding="utf-8")
    assert (m.chay("chan", "BH-1", "--gia-tri", "may phep-thu: chu/kho:test_a.py::test_x") == 1) != sai


# ---- C giai đoạn 1. Không có quyết định độc lập, mọi đề nghị đều chỉ đọc.
def _anh_so(m):
    return {p: p.read_bytes() for p in [*m.tep().parent.glob("*.md"), nc.duong_so(m.lv, "bai-hoc--bot-thu")]}


def _tat_tay(m, tep="loi", cu=False):
    d = m.dong(tep)
    i = next(i for i, x in enumerate(d) if x.startswith("- trang-thai:"))
    d[i] = "- trang-thai: tat"
    if cu:
        d[i+1:i+1] = ["- ngay-tat: 2026-06-01", f"- duyet-tat: phien:{K[5]}"]
    m.viet(d, tep)


@pytest.mark.parametrize("kieu", ["thuong", "tu-khai", "phien", "pr", "chua", "may", "mem", "gop", "mang"])
def test_tat_chi_de_nghi(m, kieu, sai):
    nt = "tránh ghi đè khi lưu"
    assert m.tao(nt, "thuong" if kieu in ("thuong", "phien") else "an-toan") == 0
    if kieu == "gop":
        assert m.tao("ghi đúng nơi", "an-toan") == m.gap("BH-2", 1) == 0
        assert m.chay("gop", "BH-2", "--vao", "BH-1", "--mang", "cu") == 0
    elif kieu == "mang":
        assert m.tao("bài ở mảng", "thuong", "--mang", "khac") == 0
        truoc = _anh_so(m)
        ma = m.chay("tat", "BH-2")
        assert (ma == 1 and "bài đang ở mảng" in m.ra and "chưa tắt" in m.ra and _anh_so(m) == truoc) != sai
        return
    elif kieu != "thuong":
        assert m.gap("BH-1", 1) == 0
    if kieu != "thuong":
        assert m.gap("BH-1", 0) == 0
    chan = {"chua": "chua chờ (hạn xét: 2026-06-20)", "mem": "mem luat-nap: MEMORY.md:## Quy tắc ghi tệp",
            "may": "may phep-thu: chu/kho:test_a.py::test_co_that"}.get(kieu)
    if kieu == "mem":
        (m.bot / "MEMORY.md").write_text("## Quy tắc ghi tệp\n", encoding="utf-8")
    if kieu == "may":
        _anh_xa(m)
    if chan:
        assert m.chay("chan", "BH-1", "--gia-tri", chan) == 0
    m.gh = {"repos/chu/kho/issues/7": {"number": 7}}
    duyet = {"pr": "chu/kho#7", "phien": f"phien:{K[5]}"}.get(kieu, "chủ máy")
    args = [] if kieu == "thuong" else ["--duyet", duyet, "--mang", "cu", "--ly-do", "đã đổi quy trình"]
    truoc = _anh_so(m)
    ma = m.chay("tat", "BH-1", *args)
    can = ["bot-thu", "BH-1", nt, "bài vẫn ở lõi", chan or "chưa có",
           "chưa tắt: cần anh xác nhận, kênh xác nhận độc lập chưa có"]
    can += ["Số lần gặp: 0"] if not args else ["Số lần gặp: 2", "--duyet bị bỏ qua", "đã đổi quy trình"]
    assert (ma == 1 and all(x in m.ra for x in can) and _anh_so(m) == truoc) != sai


@pytest.mark.parametrize("cu", [False, True])
def test_tat_tay_khong_khoa_ghi(m, cu, sai):
    assert m.tao() == 0
    _tat_tay(m, cu=cu)
    if cu:  # cả bản kê cũ tự nhận đã kiểm
        p = nc.duong_so(m.lv, "bai-hoc--bot-thu")
        so = json.loads(p.read_bytes())
        so["dong"][0]["chan_da_kiem"] = True
        so["dong"][0]["vong_doi"]["trang-thai"] = "tat"
        p.write_bytes(nc._json_bytes(so))
    bao = "BH-1 (loi.md): bị tắt tay, chờ anh xác nhận"
    lan_dau = m.chay("kiem") == 1 and bao in m.ra and "khác bản kê" not in m.ra
    ghi = m.tao("bài mới") == 0 and m.gap("BH-2", 1) == 0
    xem = m.chay("xem", "BH-1") == 0 and bao in m.ra and "loi.md, theo-doi" in m.ra
    assert (lan_dau and ghi and xem and m.chay("kiem") == 1 and bao in m.ra) != sai


def _vong_doi_bh1(m):
    so = json.loads(nc.duong_so(m.lv, "bai-hoc--bot-thu").read_bytes())
    return next(e["vong_doi"] for e in so["dong"] if e["muc"] == "bai" and e["ma"] == "BH-1")


@pytest.mark.parametrize("da_chan", [False, True])
def test_go_dau_tat_sau_khi_ghi(m, da_chan, sai):
    assert m.tao() == 0
    if da_chan:
        _anh_xa(m)
        assert m.chay("chan", "BH-1", "--gia-tri", "may phep-thu: chu/kho:test_a.py::test_co_that", "--da-chan") == 0
    truoc = _vong_doi_bh1(m)
    _tat_tay(m, cu=da_chan)
    assert m.tao("bài mới") == 0
    giu = _vong_doi_bh1(m) == truoc
    bao = m.chay("kiem") == 1 and "bị tắt tay" in m.ra
    m.viet([d.replace("trang-thai: tat", "trang-thai: " + truoc["trang-thai"])
            for d in m.dong() if not d.startswith(("- ngay-tat:", "- duyet-tat:"))])
    ghi = m.gap("BH-2", 1) == 0
    het = m.chay("kiem") == 0 and "bị tắt tay" not in m.ra
    assert (giu and bao and ghi and het) != sai


def test_go_dau_tat_khac_trang_thai_cu(m, sai):
    assert m.tao() == 0
    _tat_tay(m)
    assert m.tao("bài mới") == 0
    m.viet([d.replace("trang-thai: tat", "trang-thai: da-chan") for d in m.dong()])
    assert (m.gap("BH-2", 1) == 1 and "khác bản kê" in m.ra) != sai


def test_go_dau_tat_giu_chan_moi(m, sai):
    assert m.tao() == 0
    _tat_tay(m)
    chan = "chua chờ (hạn xét: 2026-06-20)"
    assert m.chay("chan", "BH-1", "--gia-tri", chan) == 0
    m.viet([d.replace("trang-thai: tat", "trang-thai: theo-doi") for d in m.dong()])
    vd = _vong_doi_bh1(m)
    assert (vd["chan"] == chan and vd["ngay-chua-dau"] == HOM_NAY and m.chay("kiem") == 0) != sai


def test_tat_tay_khong_rua_chan(m, sai):
    assert m.tao() == 0
    _tat_tay(m)
    m.viet(m.dong() + ["- chan: chua chờ (hạn xét: 2026-06-20)"])
    assert (m.tao("bài mới") == 1 and "khác bản kê" in m.ra) != sai


def test_tat_tay_khong_cat_gop(m, sai):
    assert m.tao() == m.tao("bài hai") == 0
    assert m.chay("gop", "BH-1", "--vao", "BH-2", "--mang", "khac") == 0
    _tat_tay(m, "khac")
    assert (m.tao("bài khác") == 1 and "khác bản kê" in m.ra) != sai


def test_tat_tay_an_toan_o_loi(m, sai):
    assert m.tao(nhom="an-toan") == 0
    _tat_tay(m)
    truoc = _anh_so(m)
    ma = m.chay("chuyen", "BH-1", "--sang", "khac")
    assert (ma == 1 and "không đẩy khỏi lõi" in m.ra and _anh_so(m) == truoc) != sai


def test_tat_tay_van_tinh_han_muc(m, monkeypatch, sai):
    assert m.tao(nhom="an-toan") == 0
    _tat_tay(m)
    monkeypatch.setattr(bai_hoc, "TOI_DA_BAI_LOI", 1)
    assert (m.tao("bài mới") == 1 and "lõi có 2 bài" in m.ra) != sai


def test_tat_tay_khong_dung_ban_ke(m, sai):
    assert m.tao(nhom="an-toan") == 0
    goi = _goi_so(m)
    _tat_tay(m, cu=True)
    p = nc.duong_so(m.lv, "bai-hoc--bot-thu")
    p.unlink()
    ma = m.chay("khoi-tao-lai", "--xac-nhan", "--tu-goi", goi)
    assert (ma == 1 and "bị tắt tay" in m.ra and not p.exists()) != sai


def test_tat_tay_chua_qua_han(m, sai):
    assert m.tao() == 0
    assert m.chay("chan", "BH-1", "--gia-tri", "chua chờ (hạn xét: 2026-06-20)") == 0
    _tat_tay(m)
    ma = m.chay("kiem", hom_nay="2026-06-21")
    assert (ma == 1 and "bị tắt tay" in m.ra and "quá hạn xét" in m.ra) != sai


@pytest.mark.parametrize("cu", [False, True])
def test_tat_tay_gap_mo_lai(m, cu, sai):
    assert m.tao() == m.tao("bài hai") == m.gap("BH-2", 1) == 0
    assert m.chay("gop", "BH-2", "--vao", "BH-1", "--mang", "khac") == 0
    _tat_tay(m, cu=cu)
    ghi = m.gap("BH-1", 0) == 0 and "số lần lặp: 2" in m.ra
    mo = "- trang-thai: theo-doi" in m.dong() and not any("-tat:" in x for x in m.dong())
    assert (ghi and mo and m.chay("kiem") == 1 and "đã lặp 2 lần" in m.ra and "bị tắt tay" not in m.ra) != sai


@pytest.mark.parametrize("lenh", ["bat", "gap-trung", "chan", "gop"])
def test_tat_tay_chi_gap_moi_mo_lai(m, lenh, sai):
    assert m.tao() == m.gap("BH-1", 0) == 0
    _tat_tay(m)
    if lenh == "bat":
        dung = m.gap("BH-1", 1, loai="bat") == 0
    elif lenh == "gap-trung":
        dung = m.gap("BH-1", 0) == 1
    elif lenh == "chan":
        dung = m.chay("chan", "BH-1", "--gia-tri", "chua chờ (hạn xét: 2026-06-20)") == 0
    else:
        assert m.tao("bài khác") == 0
        dung = m.chay("gop", "BH-1", "--vao", "BH-2", "--mang", "khac") == 1
    assert (dung and m.chay("kiem") == 1 and "bị tắt tay" in m.ra) != sai


def test_tat_tay_xem_thieu_ban_ke(m, sai):
    assert m.tao("bài ở mảng", "thuong", "--mang", "khac") == 0
    _tat_tay(m, "khac")
    nc.duong_so(m.lv, "bai-hoc--bot-thu").unlink()
    ma = m.chay("xem", "BH-1")
    assert (ma == 1 and "thiếu bản kê" in m.ra and "BH-1 (khac.md): bị tắt tay" in m.ra) != sai


def test_tat_khong_mo_de_ghi(m, monkeypatch, sai):
    assert m.tao(nhom="an-toan") == 0
    mo = []
    goc = nc.hoan_tat_ghi_do

    def ghi_do(*args):
        mo.append(True)
        return goc(*args)

    monkeypatch.setattr(nc, "hoan_tat_ghi_do", ghi_do)
    assert (m.chay("tat", "BH-1", "--duyet", "x") == 1 and not mo) != sai
