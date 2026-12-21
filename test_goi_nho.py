"""Mọi đường dẫn là bản sao tạm. Chặn subprocess cả khi chạy mã đột biến."""
import hashlib
import json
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

    def ap(self):
        return self.chay("lap", "--bot", "mau", "--xac-nhan")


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


def test_forget_nguyen_dong(bot, sai):
    goi = []

    def gia(cmd, **kw):
        sao, = (bot.lv / "sao-luu").glob("MEMORY-*.md")
        assert sao.read_bytes() == CU and kw["check"] and kw["timeout"] > 0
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


@pytest.mark.parametrize("loi", ["mat", "them", "khong-bo", "loi-orca"])
def test_dung_sau_forget(bot, loi, sai):
    def hong(cmd, **kw):
        if loi == "loi-orca":
            raise g.subprocess.CalledProcessError(1, cmd)
        if loi == "mat":
            bot.p.write_bytes(b"# Con sot")
        if loi == "them":
            bot.p.write_bytes(CU.replace(MUA.encode(), b"chen"))

    bot.orca.side_effect = hong
    rc = bot.ap()
    assert (rc == 1 and bot.orca.call_count == 1 and bot.p.read_bytes() != (bot.n / g.NHAP).read_bytes()) != sai


@pytest.mark.parametrize("loi", ["chiem-ten", "chen-truoc", "doi-chu-de", "chen-cuoi"])
def test_chen_giua_luot(bot, monkeypatch, loi, sai):
    tao = g._tao_moi
    ghi = g.nc.ghi_an_toan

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
    assert (rc == 1 and bot.orca.call_count == (0 if loi in ("chiem-ten", "chen-truoc") else 2)
            and bot.p.read_bytes() != (bot.n / g.NHAP).read_bytes()) != sai
