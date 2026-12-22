"""Mọi đường dẫn là bản sao tạm. Chặn subprocess cả khi chạy mã đột biến."""
import hashlib
import json
import os
import stat
import sys
from pathlib import Path
from unittest.mock import Mock

import pytest

from test_bat_bien import sai  # noqa: F401

sys.path.insert(0, str(Path(__file__).parent / "cong-cu"))
import goi_nho as g  # noqa: E402

A, B = "memory/mua.md", "memory/nang.md"
MUA = '  - Không phơi "áo" khi mưa.  '
NANG = "| Nắng | 3 giờ |"
CU = ("# Sân\r\n\r\n---\r\n" + MUA + "\r\n" + NANG + "\r\n---\r\n"
      "- [Kho](memory/ho-so/kho--ao.md) — Khi lấy áo, xem phiếu.").encode()
KE = [dict(dich=A, ten="Mưa", moc="Khi mưa, xem cách giữ áo.", ma=["D0004"]),
      dict(dich=B, ten="Nắng", moc="Khi nắng, tra giờ phơi.", ma=["D0005"])]


class Ban:
    def __init__(self, thu, bot):
        self.bot = bot
        self.p = bot / g.CHINH
        self.lv = thu / "lam"
        self.n = self.lv / "goi-nho"
        self.plan = thu / "ke-hoach.json"
        self.loi = bot / g.LOI
        self.kho = bot / "memory/ho-so/kho--ao.md"
        for p in (self.loi, self.kho):
            p.parent.mkdir(parents=True)
            p.write_bytes(b"# Kho\n")
        self.p.write_bytes(CU)
        (bot / "bot.json").write_text(json.dumps(dict(id="gia", name="mau")), "utf8")
        self.orca = Mock(side_effect=RuntimeError("cấm gọi Orca"))

    def chay(self, ten, *args):
        return g.main([ten, "--that", str(self.bot), "--lam-viec", str(self.lv), *map(str, args)])

    def ke(self, nhom):
        sha = hashlib.sha256(self.p.read_bytes()).hexdigest()
        self.plan.write_bytes(json.dumps(dict(sha256=sha, nhom=nhom)).encode())

    def tach(self, nhom=KE):
        self.ke(nhom)
        return self.chay("tach", "--ke-hoach", self.plan)

    def kiem(self):
        return self.chay("kiem", "--nhap", self.n)

    def ap(self, *them):
        if "--ten-orca" in them:
            ten = them[them.index("--ten-orca") + 1]
            (self.bot / "bot.json").write_text(json.dumps(dict(id="gia", name=ten)), "utf8")
        return self.chay("lap", "--bot", "mau", "--xac-nhan", *them)


def _ket_qua_list(ten_bots, ok=True, bom=False):
    raw = json.dumps({"ok": ok, "result": {"bots": [{"name": n, "id": "gia"} for n in ten_bots]}}, ensure_ascii=False).encode()
    if bom:
        raw = b"\xef\xbb\xbf" + raw
    return g.subprocess.CompletedProcess(["orca", "bot", "list", "--json"], 0, stdout=raw, stderr=b"")


@pytest.fixture
def ban(tmp_path, monkeypatch):
    bots = tmp_path / "bots"
    b = Ban(tmp_path, tmp_path / "ban")
    monkeypatch.setattr(g, "BOTS", bots)
    monkeypatch.setattr(g.subprocess, "run", b.orca)
    return b


@pytest.fixture
def bot(ban, tmp_path, monkeypatch):
    b = Ban(tmp_path, g.BOTS / "mau")
    monkeypatch.setattr(g.subprocess, "run", b.orca)
    assert b.tach() == 0
    return b


def test_tach_nguyen_van(ban, sai):
    assert ban.tach() == ban.kiem() == 0
    assert (ban.n / g.GOC).read_bytes() == CU
    bang = json.loads((ban.n / g.BANG).read_bytes())
    assert [x["ma"] for x in bang["dong"]] == [f"D000{i}" for i in (1, 3, 4, 5, 6, 7)]
    muc = (ban.n / g.NHAP).read_text("utf-8")
    assert muc.count("---") == 2 and all(d in muc for d in g.LUAT)
    assert "- [Mưa](memory/mua.md) — Khi mưa, xem cách giữ áo." in muc
    assert ((ban.n / A).read_bytes() == f"# Mưa\n\n{MUA}\n".encode()) != sai


@pytest.mark.parametrize("ten,cu,moi", [
    (g.NHAP, "# Sân", ""), (g.NHAP, "---", ""), (g.NHAP, "---", "---\n---"),
    (g.NHAP, "---", "Một luật lạ"), (g.NHAP, "---", "---\nThêm việc."),
    (A, "Không", "Có"), (A, MUA, MUA.strip()), (A, MUA, ""), (B, NANG, ""),
    (A, "# Mưa", ""), (g.NHAP, g.LUAT[0], ""), (g.NHAP, g.LUAT[1], ""),
    (g.NHAP, A, "memory/khac.md"), (g.NHAP, " — Khi mưa", " Khi mưa"),
])
def test_bat_doi_dong(ban, ten, cu, moi, sai):
    assert ban.tach() == 0
    p = ban.n / ten
    assert cu.encode() in p.read_bytes()
    p.write_bytes(p.read_bytes().replace(cu.encode(), moi.encode(), 1))
    assert (ban.kiem() == 1) != sai


def test_doi_cho_giu_du_so(ban, sai):
    assert ban.tach() == 0
    for ten, cu, moi in [(A, MUA, NANG), (B, NANG, MUA)]:
        p = ban.n / ten
        p.write_bytes(p.read_bytes().replace(cu.encode(), moi.encode()))
    assert (ban.kiem() == 1) != sai


def test_boi_so_tieu_de(ban, sai):
    ban.p.write_bytes(CU + "\n#   Mưa\n".encode())
    assert ban.tach() == 0
    assert (ban.kiem() == 1) != sai


@pytest.mark.parametrize("loi", ["bam", "thieu", "lap", "gop", "giu", "neo", "thu-tu"])
def test_bang(ban, loi, sai):
    assert ban.tach() == 0
    p = ban.n / g.BANG
    bang = json.loads(p.read_bytes())
    ds = bang["dong"]
    if loi == "bam":
        (ban.n / g.GOC).write_bytes(CU + b"\n")
    elif loi == "thieu":
        ds.pop()
    elif loi == "lap":
        ds[-1]["ma"] = ds[0]["ma"]
    elif loi == "gop":
        ds[2]["che_do"] = "gop"
    elif loi == "giu":
        ds[0]["dich"] = A
    elif loi == "neo":
        ds[2]["neo"] = ds[3]["neo"]
    else:
        bang["thu_tu"].pop()
    p.write_bytes(json.dumps(bang).encode())
    assert (ban.kiem() == 1) != sai


@pytest.mark.parametrize("doi", [
    dict(dich="memory/../ao.md"), dict(dich="memory/con.md"), dict(dich="ao.md"),
    dict(moc=""), dict(moc="ế" * 100), dict(ten="A\nB"), dict(ma=["D0002"]),
    dict(ma=[]), dict(ma=["D0004", "D0004"]), dict(ma=["D0005"]), dict(dich=B),
])
def test_ke_hoach(ban, doi, sai):
    rc = ban.tach([dict(KE[0], **doi), KE[1]])
    assert (rc == 1 and not ban.n.exists()) != sai


def test_ke_cu(ban, sai):
    ban.ke(KE)
    ban.p.write_bytes(CU.replace(b"3", b"5"))
    rc = ban.chay("tach", "--ke-hoach", ban.plan)
    assert (rc == 1 and not ban.n.exists()) != sai


def test_bang_neo_nham_dich(ban, sai):
    assert ban.tach() == 0
    p = ban.n / g.BANG
    bang = json.loads(p.read_bytes())
    e = bang["dong"][2]
    e["neo"] = e["neo"].replace(A, B)
    p.write_bytes(json.dumps(bang).encode())
    muc = ban.n / g.NHAP
    muc.write_bytes(muc.read_bytes().replace(A.encode(), B.encode()))
    assert (ban.kiem() == 1) != sai


@pytest.mark.parametrize("ten", ["lien-ket", "trung", "mat-chu-de", "loi"])
def test_kiem_tep(ban, ten, sai):
    assert ban.tach() == 0
    if ten == "lien-ket":
        ban.kho.unlink()
    elif ten == "trung":
        (ban.bot / A).write_bytes(b"abc")
    elif ten == "loi":
        ban.loi.unlink()
    else:
        (ban.n / B).unlink()
    assert (ban.kiem() == 1) != sai


@pytest.mark.parametrize("ten,du", [
    (g.CHINH, b"x" * 24998 + "ế".encode()), (g.CHINH, b"x\r\n" * 201),
    (A, b"# " + b"a" * 14999), (A, b"khong tieu de"),
])
def test_gioi_han(ten, du, sai):
    try:
        g.kiem_co(du, ten)
    except g.nc.LoiNho:
        dat = False
    else:
        dat = True
    assert dat == sai


@pytest.mark.parametrize("n,ma,bao", [(21999, 0, False), (22000, 0, True), (24999, 0, True),
                                      (25000, 1, True), (25001, 1, True)])
def test_co(ban, capsys, n, ma, bao, sai):
    ban.p.write_bytes(b"x" * (n - 3) + "ế".encode())
    rc = g.main(["co", "--that", str(ban.bot)])
    assert (rc == ma and ("CẢNH BÁO" in capsys.readouterr().out) == bao) != sai


def test_dung_moc():
    g.kiem_co(b"a" * 25000, g.CHINH)
    g.kiem_co(b"x\r\n" * 200, g.CHINH)
    g.kiem_co(b"# " + b"a" * 14998, A)


def _chuan_bi_lan_hai(ban):
    assert ban.tach([]) == ban.chay("lap", "--mo-phong") == 0
    moc = g._luot(ban.lv, ban.bot)
    ban.ke(KE)
    moi = ban.lv / "lan-hai"
    assert ban.chay("tach", "--nhap", moi, "--ke-hoach", ban.plan) == 0
    return moc, moc.read_bytes(), moi


@pytest.mark.parametrize("luc", ["forget", "hau-kiem"])
def test_giu_moc(ban, monkeypatch, luc, sai):
    moc, cu, moi = _chuan_bi_lan_hai(ban)
    gia = g._gia
    thay = []

    def chen(p, fact):
        thay.append(moc.read_bytes())
        if luc == "forget":
            raise OSError("dừng giữa lượt")
        gia(p, fact)
        if fact == MUA:
            # Bảng của lượt chờ bị đổi sau khi lưu. Hậu kiểm phải đọc lại chính bảng này.
            bang, = (ban.lv / "chung-tu" / g.nc.bam((moi / g.GOC).read_bytes())).glob("*.json")
            bang.write_bytes(b"{}")

    monkeypatch.setattr(g, "_gia", chen)
    rc = ban.chay("lap", "--mo-phong", "--nhap", moi)
    assert (rc == 1 and thay == [cu] * (1 if luc == "forget" else 2) and moc.read_bytes() == cu
            and ban.chay("kiem") == 1) != sai


def test_hai_luot(ban, sai):
    moc, cu, moi = _chuan_bi_lan_hai(ban)
    assert ban.chay("lap", "--mo-phong", "--nhap", moi) == 0
    assert (moc.read_bytes() != cu and ban.chay("kiem") == 0) != sai


def test_hai_dich(ban, tmp_path, sai):
    assert ban.tach() == ban.chay("lap", "--mo-phong") == 0
    khac = Ban(tmp_path, tmp_path / "khac")
    moi = ban.lv / "khac"
    assert khac.chay("tach", "--nhap", moi) == khac.chay("lap", "--mo-phong", "--nhap", moi) == 0
    assert (ban.chay("kiem") == khac.chay("kiem") == 0) != sai


@pytest.mark.parametrize("loi", ["moc", "sao", "bang", "utf8", "dinh-dang"])
def test_thieu_chung_tu(ban, capsys, loi, sai):
    assert ban.tach() == ban.chay("lap", "--mo-phong") == 0
    moc = g._luot(ban.lv, ban.bot)
    sao, = (ban.lv / "sao-luu").glob("*.md")
    bang, = (ban.lv / "chung-tu" / g.nc.bam(CU)).glob("*.json")
    if loi in ("utf8", "dinh-dang"):
        moc.write_bytes(b"\xff" if loi == "utf8" else b"hong")
        bao = "mốc chứng từ lượt áp không hợp lệ"
    else:
        p = {"moc": moc, "sao": sao, "bang": bang}[loi]
        p.unlink()
        bao = "thiếu chứng từ" if loi == "moc" else "thiếu tệp " + p.name
    assert (ban.chay("kiem") == 1 and bao in capsys.readouterr().err) != sai


def test_kiem_them_dong_cuoi(ban, capsys, sai):
    assert ban.tach() == ban.chay("lap", "--mo-phong") == 0
    assert ban.chay("kiem") == 0
    ban.p.write_bytes(ban.p.read_bytes() + b"\nDong moi\n")
    assert (ban.chay("kiem") == 1 and "MEMORY.md: thiếu, thừa" in capsys.readouterr().err) != sai


@pytest.mark.parametrize("luot", [1, 2])
def test_forget_them_dong_cuoi(bot, capsys, luot, sai):
    goi = []

    def gia(cmd, **kw):
        if cmd[:3] == ["orca", "bot", "list"]:
            return _ket_qua_list(["mau"])
        goi.append(cmd[-1])
        g._gia(bot.p, cmd[-1])
        if len(goi) == luot:
            bot.p.write_bytes(bot.p.read_bytes() + b"\nDong moi\n")

    bot.orca.side_effect = gia
    rc = bot.ap()
    assert (rc == 1 and "sau forget có dòng khác" in capsys.readouterr().err
            and goi == [MUA, NANG][:luot] and bot.p.read_bytes().endswith(b"\nDong moi\n")
            and not g._luot(bot.lv, bot.bot).exists()) != sai


def test_nhap_hau_to(ban, capsys, sai):
    assert ban.tach() == ban.kiem() == 0
    p = ban.n / g.NHAP
    p.write_bytes(p.read_bytes().replace("# Sân".encode(), "# Sân · from: Mẫu".encode()))
    assert (ban.kiem() == 1 and "MEMORY.md: thiếu, thừa" in capsys.readouterr().err) != sai


def test_kiem_hau_to(ban, sai):
    assert ban.tach() == ban.chay("lap", "--mo-phong") == 0
    du = ban.p.read_bytes().replace("# Sân".encode(), "# Sân · from: Mẫu".encode())
    ban.p.write_bytes(du)
    assert ban.chay("kiem") == 0
    ban.p.write_bytes(du.replace("# Sân".encode(), "# Sàn".encode()))
    assert (ban.chay("kiem") == 1) != sai


@pytest.mark.parametrize("moi", ["", " · from: Khác"])
def test_nguon_goc(ban, moi, sai):
    nguon = " · from: Gốc".encode()
    ban.p.write_bytes(CU + nguon)
    assert ban.tach() == ban.chay("lap", "--mo-phong") == 0
    ban.p.write_bytes(ban.p.read_bytes().replace(nguon, moi.encode()))
    assert (ban.chay("kiem") == 1) != sai


def test_chung_tu_luot(ban, sai):
    assert ban.tach() == 0
    ban.p.write_bytes(CU + b"\nMoi")
    ban.ke(KE)
    moi = ban.lv / "moi"
    assert ban.chay("tach", "--nhap", moi, "--ke-hoach", ban.plan) == 0
    assert ban.chay("lap", "--mo-phong", "--nhap", moi) == 0
    assert (ban.chay("kiem") == 0) != sai


@pytest.mark.parametrize("doi", ["sao", "bang"])
def test_bam_luot(ban, capsys, doi, sai):
    assert ban.tach() == ban.chay("lap", "--mo-phong") == 0
    if doi == "sao":
        p, = (ban.lv / "sao-luu").glob("*.md")
        p.write_bytes(CU + b"\n")
    else:
        p, = (ban.lv / "chung-tu" / g.nc.bam(CU)).glob("*.json")
        p.write_bytes(p.read_bytes() + b" ")
    assert (ban.chay("kiem") == 1 and "khác chứng từ lượt áp" in capsys.readouterr().err) != sai


@pytest.mark.parametrize("duoi", [" · from: Mẫu", " · khác: Mẫu", " · from: ", " · from: A · from: B"])
def test_hau_to(bot, duoi, sai):
    def gia(cmd, **kw):
        if cmd[:3] == ["orca", "bot", "list"]:
            return _ket_qua_list(["mau"])
        g._gia(bot.p, cmd[-1])
        if cmd[-1] == MUA:
            bot.p.write_bytes(bot.p.read_bytes().replace("# Sân".encode(), ("# Sân" + duoi).encode()))

    bot.orca.side_effect = gia
    rc = bot.ap()
    if duoi == " · from: Mẫu":
        assert (rc == 0 and bot.p.read_bytes() == (bot.n / g.NHAP).read_bytes()) != sai
    else:
        assert (rc == 1) != sai


def test_doi_chu_giu_lai(bot, sai):
    def gia(cmd, **kw):
        if cmd[:3] == ["orca", "bot", "list"]:
            return _ket_qua_list(["mau"])
        g._gia(bot.p, cmd[-1])
        bot.p.write_bytes(bot.p.read_bytes().replace("# Sân".encode(), "# Sàn · from: Mẫu".encode()))

    bot.orca.side_effect = gia
    assert (bot.ap() == 1 and bot.orca.call_count == 2) != sai


def test_tran_hau_to(ban, sai):
    assert ban.tach() == ban.chay("lap", "--mo-phong") == 0
    du = ban.p.read_bytes()
    tro = next(d for d in du.splitlines() if A.encode() in d)
    day = (tro + " · from: Mẫu".encode()).ljust(300, b"x")
    ban.p.write_bytes(du.replace(tro, day))
    assert ban.chay("kiem") == 0
    ban.p.write_bytes(du.replace(tro, day + b"x"))
    assert (ban.chay("kiem") == 1) != sai


def test_mo_phong(ban, sai):
    assert ban.tach() == 0
    assert ban.chay("lap", "--mo-phong") == 0
    assert not ban.orca.called
    assert ban.p.read_bytes() == (ban.n / g.NHAP).read_bytes()
    (ban.n / A).unlink()
    (ban.n / g.NHAP).unlink()
    assert ban.chay("kiem") == 0
    (ban.bot / B).unlink()
    assert (ban.chay("kiem") == 1) != sai


@pytest.mark.parametrize("args", [
    ["--mo-phong"], ["--bot", "mau"], ["--xac-nhan"], ["--bot", "khac", "--xac-nhan"],
])
def test_chan_ap(bot, args, sai):
    rc = bot.chay("lap", *args)
    assert (rc != 0 and not bot.orca.called and not (bot.lv / "sao-luu").exists()) != sai


def test_cam_bot_mo_phong(ban, sai):
    assert ban.tach() == 0
    rc = ban.chay("lap", "--mo-phong", "--bot", "mau")
    assert (rc == 1 and not ban.orca.called and ban.p.read_bytes() == CU) != sai


def test_cam_ten_orca_mo_phong(ban, sai):
    assert ban.tach() == 0
    rc = ban.chay("lap", "--mo-phong", "--ten-orca", "Trợ Lý Mẫu")
    assert (rc == 1 and not ban.orca.called and ban.p.read_bytes() == CU) != sai


def test_thieu_loi(bot, capsys, sai):
    bot.loi.unlink()
    rc = bot.ap()
    assert (rc == 1 and "chưa áp sổ bài học lên bot thật" in capsys.readouterr().err
            and not (bot.lv / "sao-luu").exists() and not bot.orca.called) != sai


def test_ghi_chen(bot, capsys, sai):
    moi = CU + b"\n- chen\n"
    bot.p.write_bytes(moi)
    rc = bot.ap()
    assert (rc == 1 and "Dòng mới: - chen" in capsys.readouterr().out and bot.p.read_bytes() == moi
            and not bot.orca.called and not (bot.lv / "sao-luu").exists() and not (bot.bot / A).exists()) != sai


def test_tach_khong_de(ban, sai):
    assert ban.chay("tach") == 0
    cu = (ban.n / g.BANG).read_bytes()
    assert (ban.tach() == 1 and (ban.n / g.BANG).read_bytes() == cu) != sai


def test_khong_bo_mot_nua(ban, sai):
    assert ban.tach([dict(KE[0], ma=["D0003"])]) == 0
    rc = ban.chay("lap", "--mo-phong")
    assert (rc == 1 and not (ban.lv / "sao-luu").exists() and ban.p.read_bytes() == CU) != sai


@pytest.mark.parametrize("ten", ["Mẫu Thử", "Mẫu  Thử"])
def test_goi_y_ten(bot, capsys, ten, sai):
    bot.orca.side_effect = [_ket_qua_list([ten])]
    rc = bot.ap("--ten-orca", "Mẫu Thử")
    assert (rc == 1 and "Chép đúng tên" in capsys.readouterr().err and bot.orca.call_count == 1
            and not (bot.lv / "sao-luu").exists() and bot.p.read_bytes() == CU) != sai


def test_nhat_ky_trung(ban, monkeypatch, sai):
    bot = Ban(ban.lv.parent, g.BOTS / "mau")
    bot.p.write_bytes(CU.replace(NANG.encode(), (MUA + "\r\n" + NANG).encode()))
    assert bot.tach([dict(KE[0], ma=["D0004", "D0005"]), dict(KE[1], ma=["D0006"])]) == 0
    goi = []

    def gia(cmd, **kw):
        if cmd[:3] == ["orca", "bot", "list"]:
            return _ket_qua_list(["mau"])
        goi.append(cmd[-1])
        g._gia(bot.p, cmd[-1])

    monkeypatch.setattr(g.subprocess, "run", gia)
    assert bot.ap() == 0
    so = [json.loads(p.read_bytes()) for p in sorted((bot.lv / "sao-luu").glob("*.forget-*.json"))]
    assert (goi == [MUA, NANG] and so == [dict(dong=["D0004", "D0005"], tong=2, xong=True),
                                         dict(dong=["D0006"], tong=2, xong=True)]) != sai


@pytest.mark.parametrize("loi", ["ma", "gio", "mat-loi", "dat"])
def test_nhat_ky_forget(ban, monkeypatch, capsys, loi, sai):
    bot = Ban(ban.lv.parent, g.BOTS / "mau")
    fact = "--mưa=1  "
    bot.p.write_bytes(CU.replace(MUA.encode(), fact.encode()))
    assert bot.tach() == 0

    def gia(cmd, **kw):
        if cmd[:3] == ["orca", "bot", "list"]:
            return _ket_qua_list(["mau"])
        if cmd[-1] == "--fact=" + fact:
            g._gia(bot.p, fact)
            return
        assert cmd[-1] == NANG
        if loi == "ma":
            raise g.subprocess.CalledProcessError(17, cmd, stderr=b"permission denied: rieng")
        if loi == "gio":
            raise g.subprocess.TimeoutExpired(cmd, 90, stderr=b"rieng")
        g._gia(bot.p, NANG)
        if loi == "mat-loi":
            bot.loi.unlink()

    monkeypatch.setattr(g.subprocess, "run", gia)
    rc = bot.ap()
    err = capsys.readouterr().err
    mot, hai = [json.loads(p.read_bytes()) for p in sorted((bot.lv / "sao-luu").glob("*.forget-*.json"))]
    bao = {"ma": "mã thoát 17, thiếu quyền", "gio": "quá giờ", "mat-loi": "đã mất tệp lõi", "dat": "thành công"}
    assert (rc == int(loi != "dat") and bao[loi] in err and "2/2" in err and "rieng" not in err
            and fact not in err and mot == dict(dong=["D0004"], tong=2, xong=True)
            and hai == dict(dong=["D0005"], tong=2, xong=loi in ("mat-loi", "dat"))
            and (bot.p.read_bytes() == (bot.n / g.NHAP).read_bytes()) == (loi == "dat")) != sai


@pytest.mark.parametrize("kieu", ["nhap", "memory", "lv", "bot-lv", "bot-nhap"])
def test_long_nhau(ban, kieu, capsys, sai):
    lv, nhap = {
        "nhap": (ban.lv, ban.bot / "nhap"),
        "memory": (ban.lv, ban.lv / "nhap"),
        "lv": (ban.bot / "lv", ban.n),
        "bot-lv": (g.BOTS / "lv", ban.n),
        "bot-nhap": (ban.lv, g.BOTS / "nhap"),
    }[kieu]
    if kieu == "memory":
        ban.bot = nhap / "memory" / "ban"
    rc = ban.chay("tach", "--lam-viec", lv, "--nhap", nhap)
    err = capsys.readouterr().err
    assert (rc == 1 and ("tách rời" if kieu in ("nhap", "memory") else "ngoài bot") in err
            and not (nhap / g.GOC).exists()) != sai


@pytest.mark.parametrize("kieu", ["drive", "cung", "mem"])
def test_dich_lap(bot, tmp_path, monkeypatch, capsys, kieu, sai):
    if kieu == "drive":
        monkeypatch.setenv("BO_NHO_DRIVE", str(bot.bot))
    else:
        bot.p.unlink()
        _dat_lien_ket(kieu, bot.p, CU, tmp_path, monkeypatch)
    rc = bot.ap()
    assert (rc == 1 and "từ chối ghi" in capsys.readouterr().err and not bot.orca.called
            and not (bot.lv / "sao-luu").exists()) != sai


def test_forget_nguyen_dong(bot, sai):
    goi = []

    def gia(cmd, **kw):
        assert not kw.get("shell") and kw["check"] and kw["timeout"] > 0
        if cmd[:3] == ["orca", "bot", "list"]:
            assert not (bot.lv / "sao-luu").exists() and not (bot.bot / A).exists()
            return _ket_qua_list(["mau"])
        sao, = (bot.lv / "sao-luu").glob("MEMORY-*.md")
        assert sao.read_bytes() == CU
        for ten in (A, B):
            assert (bot.bot / ten).read_bytes() == (bot.n / ten).read_bytes()
        goi.append(cmd)
        du = bot.p.read_bytes().splitlines()
        bot.p.write_bytes(b"\n".join(d for d in du if d != cmd[-1].encode()))

    bot.orca.side_effect = gia
    assert bot.ap() == 0
    assert bot.p.read_bytes() == (bot.n / g.NHAP).read_bytes()
    assert (goi == [["orca", "bot", "memory", "forget", "--bot", "mau", "--fact", d]
                    for d in (MUA, NANG)]) != sai


def test_ten_orca_unicode(bot, sai):
    goi = []
    ten_hien = "Trợ Lý Mẫu"

    def gia(cmd, **kw):
        assert not kw.get("shell") and kw["check"] and kw["timeout"] > 0
        if cmd[:3] == ["orca", "bot", "list"]:
            assert not (bot.lv / "sao-luu").exists() and not (bot.bot / A).exists()
            return _ket_qua_list([ten_hien], bom=True)
        goi.append(cmd)
        du = bot.p.read_bytes().splitlines()
        bot.p.write_bytes(b"\n".join(d for d in du if d != cmd[-1].encode()))

    bot.orca.side_effect = gia
    assert bot.ap("--ten-orca", ten_hien) == 0
    assert bot.p.read_bytes() == (bot.n / g.NHAP).read_bytes()
    assert (goi == [["orca", "bot", "memory", "forget", "--bot", ten_hien, "--fact", d]
                    for d in (MUA, NANG)]) != sai


@pytest.mark.parametrize("truong_hop", [
    "khac-ten", "mac-dinh-lech", "ok-false", "json-hong", "loi-lenh", "qua-gio",
    "result-la-mang", "bots-la-chuoi", "phan-tu-la-chuoi",
])
def test_ten_orca_khong_ton_tai(bot, capsys, truong_hop, sai):
    def gia(cmd, **kw):
        if cmd[:3] == ["orca", "bot", "list"]:
            if truong_hop == "loi-lenh":
                raise g.subprocess.CalledProcessError(1, cmd)
            if truong_hop == "qua-gio":
                raise g.subprocess.TimeoutExpired(cmd, 30)
            if truong_hop == "json-hong":
                return g.subprocess.CompletedProcess(cmd, 0, stdout=b"{khong phai json", stderr=b"")
            if truong_hop == "result-la-mang":
                return g.subprocess.CompletedProcess(cmd, 0, stdout=b'{"ok": true, "result": []}', stderr=b"")
            if truong_hop == "bots-la-chuoi":
                raw = json.dumps({"ok": True, "result": {"bots": "Trợ Lý Mẫu"}}).encode()
                return g.subprocess.CompletedProcess(cmd, 0, stdout=raw, stderr=b"")
            if truong_hop == "phan-tu-la-chuoi":
                raw = json.dumps({"ok": True, "result": {"bots": ["Trợ Lý Mẫu"]}}).encode()
                return g.subprocess.CompletedProcess(cmd, 0, stdout=raw, stderr=b"")
            if truong_hop == "ok-false":
                return _ket_qua_list(["Trợ Lý Mẫu"], ok=False)
            return _ket_qua_list(["Trợ Lý Mẫu"])
        raise AssertionError("không được gọi forget khi tên Orca không khớp")

    bot.orca.side_effect = gia
    args = ("--ten-orca", "Trợ Lý Khác") if truong_hop == "khac-ten" else ()
    if truong_hop not in ("khac-ten", "mac-dinh-lech"):
        args = ("--ten-orca", "Trợ Lý Mẫu")
    rc = bot.ap(*args)
    err = capsys.readouterr().err
    bao_dung = True
    if truong_hop in ("loi-lenh", "qua-gio"):
        bao_dung = "chưa ghi gì" in err and "forget" not in err
    assert (rc == 1 and bao_dung and bot.orca.call_count == 1
            and not (bot.lv / "sao-luu").exists()
            and not (bot.bot / A).exists() and not (bot.bot / B).exists()
            and bot.p.read_bytes() == CU) != sai


@pytest.mark.parametrize("ten", [
    "", "   ", " Trợ Lý", "Trợ Lý ", "--flag", "A\nB", "A\x00B",
    "A\u0085B", "A\u2028B", "A\u202eB", "A\u200bB",
])
def test_ten_orca_khong_hop_le(bot, ten, sai):
    rc = bot.ap(f"--ten-orca={ten}")
    assert (rc == 2 and not bot.orca.called
            and not (bot.lv / "sao-luu").exists()
            and not (bot.bot / A).exists() and bot.p.read_bytes() == CU) != sai


def _dat_lien_ket(loai, dich, nguon_du, tmp_path, monkeypatch):
    ngoai = tmp_path / "ngoai-bot.md"
    ngoai.write_bytes(nguon_du)
    if loai == "cung":
        os.link(ngoai, dich)
        return
    muc = ngoai if loai == "mem" else tmp_path / "khong-ton-tai.md"
    try:
        os.symlink(muc, dich)
    except OSError:
        if loai == "mem":
            dich.write_bytes(nguon_du)
        lstat_goc = os.lstat
        lexists_goc = os.path.lexists
        st_gia = os.stat_result((stat.S_IFLNK | 0o777, 0, 0, 1, 0, 0, 0, 0, 0, 0))
        muc_chuan = os.path.normcase(os.path.abspath(str(dich)))

        def lstat_gia(p, *a, **kw):
            if os.path.normcase(os.path.abspath(str(p))) == muc_chuan:
                return st_gia
            return lstat_goc(p, *a, **kw)

        def lexists_gia(p):
            if os.path.normcase(os.path.abspath(str(p))) == muc_chuan:
                return True
            return lexists_goc(p)

        monkeypatch.setattr(os, "lstat", lstat_gia)
        monkeypatch.setattr(os.path, "lexists", lexists_gia)


@pytest.mark.parametrize("loai", ["cung", "mem", "treo"])
def test_chu_de_lien_ket(bot, tmp_path, monkeypatch, loai, sai):
    _dat_lien_ket(loai, bot.bot / A, (bot.n / A).read_bytes(), tmp_path, monkeypatch)
    rc_kiem = bot.kiem()
    rc_lap = bot.ap("--ten-orca", "Trợ Lý Mẫu")
    assert (rc_kiem == 1 and rc_lap == 1 and not bot.orca.called
            and not (bot.lv / "sao-luu").exists()
            and not (bot.bot / B).exists()
            and bot.p.read_bytes() == CU) != sai


@pytest.mark.parametrize("loai", ["cung", "treo"])
def test_lap_chan_lien_ket_giua_luot(bot, capsys, tmp_path, monkeypatch, loai, sai):
    def gia(cmd, **kw):
        if cmd[:3] == ["orca", "bot", "list"]:
            _dat_lien_ket(loai, bot.bot / A, (bot.n / A).read_bytes(), tmp_path, monkeypatch)
            return _ket_qua_list(["Trợ Lý Mẫu"])
        raise AssertionError("không được gọi forget khi chủ đề là liên kết")

    bot.orca.side_effect = gia
    rc = bot.ap("--ten-orca", "Trợ Lý Mẫu")
    err = capsys.readouterr().err
    assert (rc == 1 and "là liên kết" in err and bot.orca.call_count == 1
            and not (bot.bot / B).exists()
            and bot.p.read_bytes() == CU) != sai


def test_lap_lai_chu_de_khop_bam(bot, sai):
    for ten in (A, B):
        (bot.bot / ten).write_bytes((bot.n / ten).read_bytes())
    goi = []

    def gia(cmd, **kw):
        if cmd[:3] == ["orca", "bot", "list"]:
            return _ket_qua_list(["Trợ Lý Mẫu"])
        goi.append(cmd)
        du = bot.p.read_bytes().splitlines()
        bot.p.write_bytes(b"\n".join(d for d in du if d != cmd[-1].encode()))

    bot.orca.side_effect = gia
    assert bot.kiem() == 0
    assert bot.ap("--ten-orca", "Trợ Lý Mẫu") == 0
    assert (bot.p.read_bytes() == (bot.n / g.NHAP).read_bytes()
            and (bot.bot / A).read_bytes() == (bot.n / A).read_bytes()
            and (bot.bot / B).read_bytes() == (bot.n / B).read_bytes()
            and len(goi) == 2) != sai


def test_lap_lai_chu_de_lech_bam(bot, sai):
    (bot.bot / A).write_bytes((bot.n / A).read_bytes() + b"\nkhac\n")
    (bot.bot / B).write_bytes((bot.n / B).read_bytes())
    rc = bot.ap("--ten-orca", "Trợ Lý Mẫu")
    assert (rc == 1 and not bot.orca.called
            and not (bot.lv / "sao-luu").exists()
            and bot.p.read_bytes() == CU) != sai


@pytest.mark.parametrize("loi", ["mat", "them", "khong-bo", "loi-orca"])
def test_dung_sau_forget(bot, loi, sai):
    forget_calls = 0

    def hong(cmd, **kw):
        nonlocal forget_calls
        if cmd[:3] == ["orca", "bot", "list"]:
            return _ket_qua_list(["mau"])
        forget_calls += 1
        if loi == "loi-orca":
            raise g.subprocess.CalledProcessError(1, cmd)
        if loi == "mat":
            bot.p.write_bytes(b"# Con sot")
        if loi == "them":
            bot.p.write_bytes(CU.replace(MUA.encode(), b"chen"))

    bot.orca.side_effect = hong
    rc = bot.ap()
    assert (rc == 1 and forget_calls == 1 and bot.p.read_bytes() != (bot.n / g.NHAP).read_bytes()) != sai


@pytest.mark.parametrize("loi", ["chiem-ten", "chen-truoc", "doi-chu-de", "chen-cuoi"])
def test_chen_giua_luot(bot, monkeypatch, loi, sai):
    tao = g._tao_moi
    ghi = g.nc.ghi_an_toan
    forget_calls = 0

    def chen(nguon, dich, du):
        if dich == bot.bot / A and loi == "chiem-ten":
            dich.write_bytes(b"co truoc")
        tao(nguon, dich, du)
        if dich == bot.bot / B and loi == "chen-truoc":
            bot.p.write_bytes(CU + b"\nchen")

    def cuoi(p, du, bam):
        if p == bot.p and loi == "chen-cuoi":
            p.write_bytes(b"chen")
        ghi(p, du, bam)

    def gia(cmd, **kw):
        nonlocal forget_calls
        if cmd[:3] == ["orca", "bot", "list"]:
            return _ket_qua_list(["mau"])
        forget_calls += 1
        bot.p.write_bytes(bot.p.read_bytes().replace(cmd[-1].encode(), b""))
        if loi == "doi-chu-de":
            (bot.bot / A).write_bytes(b"khac")

    bot.orca.side_effect = gia
    monkeypatch.setattr(g, "_tao_moi", chen)
    monkeypatch.setattr(g.nc, "ghi_an_toan", cuoi)
    rc = bot.ap()
    if loi == "chiem-ten":
        assert (bot.bot / A).read_bytes() == b"co truoc"
    if loi == "chen-cuoi":
        assert bot.p.read_bytes() == b"chen"
    assert (rc == 1 and forget_calls == (0 if loi in ("chiem-ten", "chen-truoc") else 2)
            and bot.p.read_bytes() != (bot.n / g.NHAP).read_bytes()) != sai


@pytest.mark.parametrize("loi", ["id", "ten", "trung", "thieu"])
def test_dinh_danh_bot(bot, loi, sai):
    p = bot.bot / "bot.json"
    if loi == "thieu":
        p.unlink()
    elif loi != "trung":
        p.write_text(json.dumps(dict(id="khac" if loi == "id" else "gia",
                                     name="khac" if loi == "ten" else "mau")), "utf8")
    bot.orca.side_effect = lambda *a, **kw: _ket_qua_list(["mau", "MAU"] if loi == "trung" else ["mau"])
    assert (bot.ap() == 1 and bot.orca.call_count == 1 and not (bot.lv / "sao-luu").exists()
            and not (bot.bot / A).exists() and bot.p.read_bytes() == CU) != sai


@pytest.mark.parametrize("luc", ["truoc", "sau", "chen", "nhap", "bot"])
def test_tiep_forget(bot, luc, sai):
    goi = []

    def gia(cmd, **kw):
        if cmd[:3] == ["orca", "bot", "list"]:
            return _ket_qua_list(["mau"])
        goi.append(cmd[-1])
        if len(goi) == 2 and luc == "truoc":
            raise OSError()
        g._gia(bot.p, cmd[-1])
        if len(goi) == 2:
            raise OSError()

    bot.orca.side_effect = gia
    assert bot.ap() == 1
    assert bot.ap() == 1 and len(goi) == 2
    if luc == "chen":
        bot.p.write_bytes(bot.p.read_bytes() + b"\nchen")
    if luc == "nhap":
        p = bot.n / g.BANG
        p.write_bytes(p.read_bytes() + b" ")
    if luc == "bot":
        (bot.bot / "bot.json").write_bytes(b'{"name":"mau","id":"moi"}')
        bot.orca.side_effect = lambda *a, **kw: g.subprocess.CompletedProcess(
            [], 0, stdout=b'{"ok":true,"result":{"bots":[{"name":"mau","id":"moi"}]}}')
    cu = bot.p.read_bytes()
    rc = bot.ap("--tiep")
    if luc in ("chen", "nhap", "bot"):
        assert (rc == 1 and bot.p.read_bytes() == cu and len(goi) == 2) != sai
    else:
        assert (rc == bot.chay("kiem") == 0 and bot.p.read_bytes() == (bot.n / g.NHAP).read_bytes()
                and goi == [MUA, NANG] + ([NANG] if luc == "truoc" else [])
                and len(list((bot.lv / "sao-luu").glob("*.md"))) == 1) != sai


def test_mo_coi(ban, sai):
    assert ban.tach([]) == ban.chay("lap", "--mo-phong") == 0
    (ban.bot / A).write_bytes(b"# mua")
    assert (ban.chay("kiem") == ban.kiem() == 1) != sai


def test_thu_lai_ghi_cuoi(ban, monkeypatch, sai):
    assert ban.tach() == 0
    ghi = g.nc.ghi_an_toan
    lan = []

    def ban_ghi(p, du, bam):
        if p == ban.p and du == (ban.n / g.NHAP).read_bytes():
            lan.append(bam)
            if len(lan) == 1:
                raise g.nc.LoiNho("bận") from PermissionError()
        ghi(p, du, bam)

    monkeypatch.setattr(g.nc, "ghi_an_toan", ban_ghi)
    assert (ban.chay("lap", "--mo-phong") == 0 and len(lan) == 2 and lan[0] == lan[1]) != sai


def test_tiep_sau_ghi_cuoi(ban, monkeypatch, sai):
    assert ban.tach() == 0
    moc = g._luot(ban.lv, ban.bot)
    ghi = g.nc.ghi_an_toan

    def ngat(p, du, bam):
        if p == moc:
            raise OSError("ngắt trước khi chốt mốc")
        ghi(p, du, bam)

    monkeypatch.setattr(g.nc, "ghi_an_toan", ngat)
    assert ban.chay("lap", "--mo-phong") == 1
    assert ban.p.read_bytes() == (ban.n / g.NHAP).read_bytes()
    monkeypatch.setattr(g.nc, "ghi_an_toan", ghi)
    gia = Mock(side_effect=AssertionError("đã ghi bản cuối"))
    monkeypatch.setattr(g, "_gia", gia)
    assert (ban.chay("lap", "--mo-phong", "--tiep") == ban.chay("kiem") == 0 and not gia.called) != sai


def test_bo_do_truoc_doi_memory(ban, monkeypatch, capsys, sai):
    assert ban.tach() == 0
    tao_goc = g._tao_moi

    def ngat_tao(nguon, dich, du):
        if dich == ban.bot / A:
            raise OSError("ngắt trước khi tạo chủ đề")
        tao_goc(nguon, dich, du)

    monkeypatch.setattr(g, "_tao_moi", ngat_tao)
    assert ban.chay("lap", "--mo-phong") == 1
    moc_cho = g._luot(ban.lv, ban.bot).with_suffix(".cho")
    assert moc_cho.exists() and ban.p.read_bytes() == CU
    # Còn lượt dở: không chạy lap mới được
    assert ban.chay("lap", "--mo-phong") == 1
    # Bỏ lượt dở hợp lệ khi MEMORY.md còn đúng bản sao lưu
    rc_bo = ban.chay("bo-do")
    da_xoa = not moc_cho.exists()
    # Không còn lượt dở nữa -> gọi lại bo-do phải từ chối
    rc_lai = ban.chay("bo-do")
    monkeypatch.setattr(g, "_tao_moi", tao_goc)
    nhap2 = ban.lv / "nhap-moi"
    rc_tach2 = g.main(["tach", "--that", str(ban.bot), "--lam-viec", str(ban.lv), "--nhap", str(nhap2)])
    rc_lap2 = g.main(["lap", "--that", str(ban.bot), "--lam-viec", str(ban.lv), "--nhap", str(nhap2), "--mo-phong"])
    assert (rc_bo == 0 and da_xoa and rc_lai == 1
            and rc_tach2 == 0 and rc_lap2 == 0 and ban.chay("kiem") == 0) != sai


def test_bo_do_tu_choi_khi_memory_da_doi(ban, monkeypatch, sai):
    assert ban.tach() == 0
    gia_goc = g._gia
    lan = 0

    def ngat_sau_mot(p, fact):
        nonlocal lan
        lan += 1
        gia_goc(p, fact)
        if lan == 1:
            raise OSError("ngắt sau khi đã sửa MEMORY.md")

    monkeypatch.setattr(g, "_gia", ngat_sau_mot)
    assert ban.chay("lap", "--mo-phong") == 1
    moc_cho = g._luot(ban.lv, ban.bot).with_suffix(".cho")
    assert ban.p.read_bytes() != CU
    rc = ban.chay("bo-do")
    assert (rc == 1 and moc_cho.exists()) != sai
