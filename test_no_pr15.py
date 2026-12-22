"""Chỉ dùng bot mô phỏng và dữ liệu tạm."""
import errno
import os
import stat
from pathlib import Path

import pytest

from test_bat_bien import sai
from test_goi_nho import A, B, ban, g
from test_kho_drive import CHO_PHEP, T0, chi_muc, dat, k, tim_thao_tac_pha


@pytest.fixture
def do(ban, monkeypatch):
    assert ban.tach() == 0
    tao = g._tao_moi

    def ngat(nguon, dich, du):
        if dich == ban.bot / B:
            raise OSError("ngắt sau chủ đề đầu")
        tao(nguon, dich, du)

    with monkeypatch.context() as m:
        m.setattr(g, "_tao_moi", ngat)
        assert ban.chay("lap", "--mo-phong") == 1
    p = ban.bot / A
    cho = g._luot(ban.lv, ban.bot).with_suffix(".cho")
    sao = ban.lv / "sao-luu" / (cho.read_bytes().split()[0].decode() + "-" + p.name)
    return p, cho, sao, p.read_bytes()


def khac_o(monkeypatch, p, win=False):
    doi = g.an_toan._doi_ten_khong_de

    def loi(a, b):
        if a == p:
            if win:
                raise OSError(errno.EINVAL, "khác ổ", str(p), 17)
            raise OSError(errno.EXDEV, "khác ổ")
        doi(a, b)

    monkeypatch.setattr(g.an_toan, "_doi_ten_khong_de", loi)


@pytest.mark.parametrize("kieu", ["exdev", "hai-ten", "da-chep"] + (["win17"] if os.name == "nt" else []))
def test_doi_o(ban, do, monkeypatch, kieu, sai):
    p, cho, sao, du = do
    if kieu == "hai-ten":
        doi = g.an_toan._doi_ten_khong_de

        def ngat(a, b):
            if a == p:
                os.link(a, b)
                raise KeyboardInterrupt
            doi(a, b)

        with monkeypatch.context() as m:
            m.setattr(g.an_toan, "_doi_ten_khong_de", ngat)
            with pytest.raises(KeyboardInterrupt):
                ban.chay("bo-do")
        assert cho.exists() and sao.samefile(p)
    else:
        khac_o(monkeypatch, p, kieu == "win17")
        if kieu == "da-chep":
            sao.write_bytes(du)
    rc = ban.chay("bo-do")
    da_bo = not cho.exists()
    moi = ban.lv / "nhap-moi"
    assert ban.chay("tach", "--nhap", moi) == 0
    lap = ban.chay("lap", "--nhap", moi, "--mo-phong")
    assert (rc == 0 and da_bo and not p.exists() and sao.exists()
            and sao.read_bytes() == du and lap == 0 and ban.chay("kiem") == 0) != sai


@pytest.mark.parametrize("dich", ["nguon", "sao", "moc", "memory"])
def test_chen_khi_chep(ban, do, monkeypatch, dich, sai):
    p, cho, sao, du = do
    khac_o(monkeypatch, p)
    tao = g.an_toan.tao_moi
    sua = dict(nguon=p, sao=sao, moc=cho, memory=ban.p)[dich]

    def chen(*args):
        tao(*args)
        sua.write_bytes(b"chen")

    monkeypatch.setattr(g.an_toan, "tao_moi", chen)
    rc = ban.chay("bo-do")
    assert (rc == 1 and cho.exists() and p.exists() and sao.exists() and sua.read_bytes() == b"chen"
            and p.read_bytes() == (b"chen" if sua == p else du)) != sai


@pytest.mark.parametrize("kieu", ["drive", "lien-ket", "moc", "cam", "trung", "thu-muc"])
def test_chan_doi(ban, do, monkeypatch, tmp_path, kieu, sai):
    p, cho, sao, du = do
    if kieu == "drive":
        ngoai = g.nc.ngoai_drive

        def chan(thu):
            if thu == p.parent:
                raise g.nc.LoiNho("vùng cấm")
            ngoai(thu)

        monkeypatch.setattr(g.nc, "ngoai_drive", chan)
    elif kieu == "lien-ket":
        os.link(p, tmp_path / "ngoai.md")
    elif kieu == "moc":
        doc = g._doc_luot

        def chen(*args):
            kq = doc(*args)
            cho.write_bytes(b"moc moi")
            return kq

        monkeypatch.setattr(g, "_doc_luot", chen)
    elif kieu == "cam":
        doi = g.an_toan._doi_ten_khong_de

        def cam(a, b):
            if a == p:
                raise PermissionError("không được dời")
            doi(a, b)

        monkeypatch.setattr(g.an_toan, "_doi_ten_khong_de", cam)
    elif kieu == "trung":
        sao.write_bytes(b"khac")
    else:
        lien_ket(p.parent, tmp_path, monkeypatch)
    rc = ban.chay("bo-do")
    assert (rc == 1 and cho.exists() and p.exists() and p.read_bytes() == du
            and (sao.read_bytes() == b"khac" if kieu == "trung" else not sao.exists())) != sai


def lien_ket(thu, tmp_path, monkeypatch):
    ngoai = tmp_path / "ngoai"
    thu.rename(ngoai)
    try:
        thu.symlink_to(ngoai, target_is_directory=True)
    except OSError:
        ngoai.rename(thu)
        resolve = Path.resolve
        monkeypatch.setattr(Path, "resolve", lambda p, *a, **kw: ngoai if p == thu else resolve(p, *a, **kw))


def test_lap_chan_thu(ban, tmp_path, monkeypatch, sai):
    assert ban.tach() == 0
    lien_ket(ban.bot / "memory", tmp_path, monkeypatch)
    cu = ban.p.read_bytes()
    rc = ban.chay("lap", "--mo-phong")
    assert (rc == 1 and not (ban.bot / A).exists() and ban.p.read_bytes() == cu
            and not g._luot(ban.lv, ban.bot).with_suffix(".cho").exists()) != sai


def test_chen_khi_doi(ban, do, monkeypatch, sai):
    p, cho, sao, du = do
    doi = g.an_toan._doi_ten_khong_de

    def chen(a, b):
        doi(a, b)
        if a == p:
            ban.p.write_bytes(b"chen")

    monkeypatch.setattr(g.an_toan, "_doi_ten_khong_de", chen)
    rc = ban.chay("bo-do")
    assert (rc == 1 and cho.exists() and p.exists() and p.read_bytes() == du
            and not sao.exists() and ban.p.read_bytes() == b"chen") != sai


def test_lam_theo_huong_dan(ban, do, capsys, tmp_path, monkeypatch, sai):
    p, cho, _, _ = do
    p.write_bytes(b"noi dung moi")
    doi = g.an_toan._doi_ten_khong_de
    da_doi = []

    def ghi_nhan(a, b):
        da_doi.append(a)
        doi(a, b)

    monkeypatch.setattr(g.an_toan, "_doi_ten_khong_de", ghi_nhan)
    rc = ban.chay("bo-do")
    bao = capsys.readouterr().out
    giu = tmp_path / "giu.md"
    p.rename(giu)
    lai = ban.chay("bo-do")
    assert (rc == 1 and p not in da_doi and A in bao and "dời thủ công" in bao and "chạy lại bo-do" in bao
            and lai == 0 and not cho.exists() and giu.read_bytes() == b"noi dung moi") != sai


def test_dem_nguon(k, monkeypatch, sai):
    dat(k.p, b"{}\n", T0)
    liet_ke = chi_muc.liet_ke
    monkeypatch.setattr(chi_muc, "liet_ke", lambda *a, **kw:
                        [("claude/\udcff.jsonl", str(k.p), k.p.stat())] + liet_ke(*a, **kw))
    kq = k.chay(du_trong=0, du_trong_drive=0)
    assert (kq["tep_nguon"] == 2 and kq["tep_vao_goi"] == 1 and len(kq["loi"]) == 1) != sai


def test_ngoai_le_unlink(sai):
    ten = "cong-cu/goi_nho.py"
    ma = ("def bo_do(chu_de, khac_chu_de):\n    chu_de.unlink()\n    khac_chu_de.unlink()\n"
          "def khac(chu_de):\n    chu_de.unlink()\n")
    loi = tim_thao_tac_pha(ten, ma, CHO_PHEP[ten])
    assert (loi == [(3, "bo_do", "Path.unlink"), (5, "khac", "Path.unlink")]) != sai


def test_chan_sao_lien_ket_mem(ban, do, monkeypatch, sai):
    """Tên ở sao-luu là liên kết mềm trỏ về nguồn: bo-do không được gỡ bản duy nhất (goi_nho.py dòng kiem_lien_ket(sao))."""
    p, cho, sao, du = do
    try:
        sao.symlink_to(p)
    except OSError:
        # Windows không đủ quyền tạo liên kết mềm: giả lstat báo đây là liên kết mềm, nguồn và bản sao khác tệp.
        sao.write_bytes(du)
        lstat = os.lstat

        def gia(x, *a, **kw):
            st = lstat(x, *a, **kw)
            if Path(x) == sao:
                st = os.stat_result((stat.S_IFLNK | 0o777, *tuple(st)[1:10]))
            return st

        monkeypatch.setattr(os, "lstat", gia)
    rc = ban.chay("bo-do")
    assert (rc == 1 and cho.exists() and p.exists() and p.read_bytes() == du and os.path.lexists(sao)) != sai


def test_giu_chu_de_da_xac_nhan(ban, do, monkeypatch, sai):
    """Chủ đề đầu đã dời và đã xác nhận; ở vòng sau mốc bị đổi thì không được dời ngược chủ đề đầu (goi_nho.py dòng vua_doi = None)."""
    p, cho, sao, du = do
    q = ban.bot / B
    assert not q.exists()  # chủ đề thứ hai vắng sẵn: vòng hai chỉ xác nhận chủ đề đầu rồi bỏ qua
    lexists = os.path.lexists
    da = []

    def chen(x):
        if Path(x) == q and not da:
            da.append(1)
            ban.p.write_bytes(b"chen")
        return lexists(x)

    monkeypatch.setattr(os.path, "lexists", chen)
    rc = ban.chay("bo-do")
    assert (rc == 1 and da and cho.exists() and not p.exists() and sao.read_bytes() == du
            and ban.p.read_bytes() == b"chen") != sai