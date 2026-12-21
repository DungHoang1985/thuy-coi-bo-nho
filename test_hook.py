"""Dữ liệu tự đặt, chỉ chạy với thư mục tạm."""
import json
import os
import subprocess
import sys
import time
import unicodedata
from datetime import datetime, timedelta
from pathlib import Path

import pytest

THU = Path(__file__).resolve().parent / "cong-cu"
sys.path.insert(0, str(THU))
import cai_hook as cai
import hook_dau_phien as dau
import nhac

SID = "00000000-0000-4000-8000-000000000001"
GIO = datetime(2026, 1, 5, 12, 4, tzinfo=nhac.VN)
TIN = dict(prompt="Hãy mở bản vẽ", session_id=SID, cwd="D:/thu", hook_event_name="UserPromptSubmit")
BANG = {"a": ("bản vẽ đẹp", "D:/a.md"), "b": ("giấy trắng", "D:/b.md"),
        "c": ("đường thẳng màu xanh", "d:/A.md"), "d": ("màu xanh", "D:/d.md"),
        "e": ("hình tròn", "D:/e.md")}


@pytest.fixture(autouse=True)
def tam(tmp_path, monkeypatch):
    monkeypatch.setenv("BO_NHO_LAM_VIEC", str(tmp_path))
    monkeypatch.setenv("BO_NHO_DRIVE", str(tmp_path.parent / "drive-gia" / "kho"))


def bang(p, ds=BANG):
    p = p / "phan-xa.json"
    p.write_text(json.dumps({"cum": {k: dict(chu=s, tep=t) for k, (s, t) in ds.items()}}), "utf-8")
    return p


def chay(raw, *args, ten="hook_nhac.py"):
    return subprocess.run([sys.executable, "-I", "-B", "-X", "utf8", str(THU / ten), *args],
                          input=raw, capture_output=True, timeout=5)


def json_tin(**kw):
    return json.dumps(TIN | kw, ensure_ascii=False).encode()


@pytest.fixture(params=[False, pytest.param(True, id="sai-co-y", marks=pytest.mark.xfail(
    strict=True, raises=AssertionError, reason="ca cố ý sai"))])
def doi(request):
    def so(dieu):
        assert bool(dieu) != request.param
    return so


@pytest.mark.parametrize("raw", [b"", b"{", b"\xff", b"x" * (3 << 20), json_tin(prompt="á" * 30720),
                                 json_tin().ljust(65537), json_tin(prompt=" "), json_tin(prompt=123),
                                 json_tin(hook_event_name="Stop"), json_tin(session_id=None),
                                 json_tin(prompt="[phien-cache] tự động"), json_tin(prompt="=== TASK ===\nabc"),
                                 json_tin(prompt="[Agent mail]\nSubject: thử\nabc"),
                                 json_tin()[:-1] + b', "prompt":"abc"}'], ids=[str(i) for i in range(14)])
def test_im(raw, tmp_path, doi):
    r = chay(raw)
    doi(r.returncode == 0 and r.stdout == r.stderr == b"" and not list(tmp_path.iterdir()))


def test_gio(tmp_path, doi):
    def gio(sid, phut):
        return nhac.xu_ly(TIN | dict(session_id=sid), False, GIO + timedelta(minutes=phut))
    a = gio(SID, 0)
    b = gio(SID[:-1] + "2", 2)
    c = gio(SID, 5)
    d = gio(SID, -1)
    e = gio("../la", 0)
    doi("Thứ Hai, 05/01/2026 12:04" in a and "trưa" in a and "5 phút" in c and
        all("cách" not in x for x in (a, b, d, e)) and not (tmp_path / "la.txt").exists()
        and not (tmp_path / "hook-thong-ke").exists())


def test_don(tmp_path, doi):
    thu = tmp_path / "hook-luot"
    thu.mkdir()
    p = thu / (SID[:-1] + "2.txt")
    p.touch()
    os.utime(p, (1, 1))
    nhac.xu_ly(TIN, False, GIO)
    mat = not p.exists()
    p.touch()
    os.utime(p, (1, 1))
    nhac.xu_ly(TIN, False, GIO)
    doi(mat and p.exists())


@pytest.mark.parametrize("s,ds", [
    ("giay trang", []), ("giấy trắngx", []), ("xgiấy trắng", []),
    (unicodedata.normalize("NFD", "GIẤY TRẮNG"), ["b"]),
    ("ban ve dep", ["a"]), ("~~~\ngiấy trắng\n~~~", []), ("x" * 2000 + " giấy trắng", []),
    ("a\n" * 4096 + "giấy trắng", []),
    ("bản vẽ đẹp giấy trắng đường thẳng màu xanh hình tròn", ["c", "a", "b", "e", "d"])])
def test_khop(tmp_path, s, ds, doi):
    ma, tep = nhac.do(s, nhac.nap(bang(tmp_path)))
    doi(ma == ds and (len(ds) < 4 or tep == ["d:/A.md", "D:/b.md", "D:/e.md"]))


def test_ban_tin_autocad(tmp_path, doi):
    # Câu tự đặt. Cùng tên sản phẩm, chỉ lần hỏi dự án mới cần hồ sơ.
    tep = "D:/mau/thiet-ke.md"
    ds = nhac.nap(bang(tmp_path, {"cad": ("dự án autocad mcp", tep)}))
    tin = "Bản tin tuần này điểm qua AutoCAD MCP và ba tiện ích vẽ."
    hoi = "Dự án AutoCAD MCP còn vướng gì?"
    doi(nhac.do(nhac.loi_nguoi(tin), ds) == ([], [])
        and nhac.do(nhac.loi_nguoi(hoi), ds) == (["cad"], [tep]))


def test_cat_giua_tu(tmp_path, doi):
    s = "a\n" * 4091 + "ban ve depx"
    doi(nhac.do(s, nhac.nap(bang(tmp_path))) == ([], []))


@pytest.mark.parametrize("muc", [("từ bé", "D:/b"), ("giấy trắng", "G:/b"),
                                 ("giấy trắng", "//may/thu/b"), ("giấy trắng", "b"),
                                 ("ban ve dep", "D:/b"), ("giấy trắng", "D:/b\nc")])
def test_loai_bang(tmp_path, muc, doi):
    try:
        nhac.nap(bang(tmp_path, {"a": BANG["a"], "b": muc}))
    except ValueError:
        doi(True)
    else:
        doi(False)


def test_dich_thieu(tmp_path, monkeypatch, doi):
    p = bang(tmp_path)
    monkeypatch.setattr(Path, "is_file", lambda self: False)
    assert nhac.nap(p)
    try:
        nhac.nap(p, True)
    except ValueError:
        doi(True)
    else:
        doi(False)


def test_nhip(tmp_path, doi):
    bang(tmp_path)
    tk = tmp_path / "hook-thong-ke"
    p = tk / "_chay.txt"
    nhac.xu_ly(TIN, True, GIO)
    assert p.read_bytes() == b"2026-01-05"
    os.utime(p, (1, 1))
    nhac.xu_ly(TIN | dict(prompt="giấy trắng"), True, GIO)
    doi(p.stat().st_mtime == 1 and (tk / "b.txt").read_bytes() == b"2026-01-05")


def test_hong(tmp_path, doi):
    bang(tmp_path).write_bytes(b"{")
    r = chay(json_tin(), "--phan-xa")
    doi(r.returncode == 0 and not r.stdout and not (tmp_path / "hook-thong-ke").exists())


def test_ra(tmp_path, doi):
    bang(tmp_path)
    r = chay(json_tin(prompt="giấy trắng"), "--phan-xa")
    o = json.loads(r.stdout)["hookSpecificOutput"]
    doi(r.returncode == 0 and o["hookEventName"] == "UserPromptSubmit"
        and o["additionalContext"].endswith("\nD:/b.md"))


def test_50k(tmp_path):
    ds = nhac.nap(bang(tmp_path))
    # Đo riêng lọc và dò 50 KiB, không tính fsync của ổ runner. Toàn lượt có cả khởi động bên dưới.
    raw = json_tin(prompt="giấy trắng\n".encode().ljust(50 * 1024, b"x").decode())
    t = time.perf_counter()
    chu = nhac.loi_nguoi(nhac.doc_json(raw)["prompt"])
    ma, tep = nhac.do(chu, ds)
    assert time.perf_counter() - t < 0.300
    assert ma == ["b"] and tep == ["D:/b.md"]
    t = time.perf_counter()
    r = chay(raw, "--phan-xa")
    assert time.perf_counter() - t < 2
    assert json.loads(r.stdout)["hookSpecificOutput"]["additionalContext"].endswith("\nD:/b.md")


@pytest.mark.parametrize("goc", [{}, {"hooks": {}}, {"hooks": {"UserPromptSubmit": []}},
                                 {"x": 1, "hooks": {"UserPromptSubmit": [{"hooks": [{"command": "orca"}]}]}}])
def test_cai(tmp_path, goc, doi):
    p = tmp_path / "settings.local.json"
    du = json.dumps(goc).encode()
    p.write_bytes(du)
    bak = cai.sua(tmp_path, p, True)
    assert cai.sua(tmp_path, p, True) is None
    ds = json.loads(p.read_bytes())["hooks"]["UserPromptSubmit"]
    assert ds == goc.get("hooks", {}).get("UserPromptSubmit", []) + [cai.nhom(False)]
    bak2 = cai.sua(tmp_path, p, False)
    doi(json.loads(p.read_bytes()) == goc and bak != bak2 and bak.read_bytes() == du)


def test_chung(tmp_path, doi):
    p = tmp_path / "settings.json"
    try:
        cai.sua(tmp_path, p, True)
    except ValueError:
        pass
    doi(not p.exists())


def test_bak(tmp_path, monkeypatch, doi):
    monkeypatch.setattr(cai.uuid, "uuid4", lambda: type("U", (), {"hex": "abc"}))
    monkeypatch.setattr(cai, "datetime", type("T", (), {"now": lambda tz: GIO}))
    p = tmp_path / "settings.local.json"
    bak = cai.sao_luu(tmp_path, p, b"a")
    try:
        cai.sao_luu(tmp_path, p, b"b")
    except FileExistsError:
        pass
    doi(bak.read_bytes() == b"a")


@pytest.mark.parametrize("ds", [[cai.nhom(False)] * 2, [{"hooks": [{"command": "hook_nhac.py"}]}]])
def test_nhom_bat_thuong(tmp_path, ds, doi):
    p = tmp_path / "settings.local.json"
    du = json.dumps({"hooks": {cai.SU_KIEN: ds}}).encode()
    p.write_bytes(du)
    try:
        cai.sua(tmp_path, p, True)
    except ValueError as e:
        doi("Hook đã thay đổi" in str(e) and p.read_bytes() == du and not (tmp_path / "sao-luu").exists())
    else:
        doi(False)


@pytest.mark.parametrize("doi_gi", ["python", "kho", "chen", "la", "trung"])
def test_go_duong_cu(tmp_path, capsys, doi, doi_gi):
    p = tmp_path / "settings.local.json"
    x = cai.nhom(True)
    lenh = x["hooks"][0]
    lenh["command"] = str(tmp_path / "python")
    if doi_gi == "kho":
        lenh["command"] = sys.executable
        lenh["args"][3] = str(tmp_path / "hook_nhac.py")
    if doi_gi == "la":
        lenh["args"].append("--khac")
    ds = [x, x] if doi_gi == "trung" else [x]
    du = json.dumps({"hooks": {cai.SU_KIEN: ds}, "giu": 1}).encode()
    p.write_bytes(du)
    ma = cai.nc.bam(str(p.resolve()).encode() + b"\0" + du)
    with pytest.raises(ValueError) as loi:
        cai.sua(tmp_path, p, False)
    assert p.read_bytes() == du and not (tmp_path / "sao-luu").exists()
    if doi_gi == "chen":
        du += b" "
        p.write_bytes(du)
    if doi_gi in ("la", "trung", "chen"):
        with pytest.raises(ValueError):
            cai.sua(tmp_path, p, False, bam_go=ma)
        doi(p.read_bytes() == du and not (tmp_path / "sao-luu").exists())
    else:
        bak = cai.sua(tmp_path, p, False, bam_go=ma)
        doi(ma in str(loi.value) and "hook_nhac.py" in capsys.readouterr().out
            and bak.read_bytes() == du and json.loads(p.read_bytes()) == {"hooks": {cai.SU_KIEN: []}, "giu": 1})


@pytest.mark.parametrize("kieu", ["lenh-la", "python-tuong-doi", "script-tuong-doi", "ten-gan"])
def test_go_tu_choi(tmp_path, kieu, doi):
    p = tmp_path / "settings.local.json"
    x = cai.nhom(False)
    lenh = x["hooks"][0]
    lenh["command"] = str(tmp_path / "python3.14")
    if kieu == "lenh-la":
        lenh["command"] = str(tmp_path / "python-khac.exe")
    elif kieu == "python-tuong-doi":
        lenh["command"] = "python"
    elif kieu == "script-tuong-doi":
        lenh["args"][3] = "hook_nhac.py"
    else:
        lenh["args"][3] = str(tmp_path / "khac_hook_nhac.py")
    du = json.dumps({"hooks": {cai.SU_KIEN: [x]}}).encode()
    p.write_bytes(du)
    ma = cai.nc.bam(str(p.resolve()).encode() + b"\0" + du)
    with pytest.raises(ValueError, match="kiểm tra tay"):
        cai.sua(tmp_path, p, False, bam_go=ma)
    doi(p.read_bytes() == du and not (tmp_path / "sao-luu").exists())


def test_go_doi_dich(tmp_path, doi):
    x = cai.nhom(False)
    x["hooks"][0]["command"] = str(tmp_path / "Python.EXE")
    du = json.dumps({"hooks": {cai.SU_KIEN: [x]}}).encode()
    p = tmp_path / "settings.local.json"
    q = tmp_path / "khac" / p.name
    q.parent.mkdir()
    p.write_bytes(du)
    q.write_bytes(du)
    with pytest.raises(ValueError, match="--bam-go") as loi:
        cai.sua(tmp_path, p, False)
    ma = str(loi.value).split()[-1]
    with pytest.raises(ValueError, match="--bam-go"):
        cai.sua(tmp_path, q, False, bam_go=ma)
    doi(q.read_bytes() == du and not (tmp_path / "sao-luu").exists())


@pytest.mark.parametrize("la", [False, True])
def test_go_hai_nhom(tmp_path, monkeypatch, capsys, doi, la):
    monkeypatch.setattr(Path, "home", lambda: tmp_path)
    p = tmp_path / ".orca" / "bots" / cai.BOT / ".claude" / "settings.local.json"
    p.parent.mkdir(parents=True)
    ds = {ten: [cai.nhom(False, ten)] for ten in (cai.SU_KIEN, cai.DAU)}
    for ten in ds:
        ten_lenh = "khac" if la and ten == cai.DAU else "python3.14"
        ds[ten][0]["hooks"][0]["command"] = str(tmp_path / ten_lenh)
    du = json.dumps({"hooks": ds}).encode()
    p.write_bytes(du)
    ma = cai.nc.bam(str(p.resolve()).encode() + b"\0" + du)
    if la:
        with pytest.raises(ValueError, match="kiểm tra tay"):
            cai.sua(tmp_path, p, False, bam_go=ma)
        doi(p.read_bytes() == du and not (tmp_path / "sao-luu").exists())
    else:
        with pytest.raises(ValueError, match=ma):
            cai.sua(tmp_path, p, False)
        out = capsys.readouterr().out
        assert p.read_bytes() == du
        bak = cai.sua(tmp_path, p, False, bam_go=ma)
        doi("hook_nhac.py" in out and "hook_dau_phien.py" in out and bak.read_bytes() == du
            and json.loads(p.read_bytes()) == {"hooks": {cai.SU_KIEN: [], cai.DAU: []}})


def test_bam_bak(tmp_path, monkeypatch, doi):
    p = tmp_path / "settings.local.json"
    p.write_bytes(b"{}")
    doc = cai.nc.doc_tep

    def lam_hong(tep):
        if Path(tep).suffix == ".bak":
            Path(tep).write_bytes(b"hong")
        return doc(tep)

    monkeypatch.setattr(cai.nc, "doc_tep", lam_hong)
    try:
        cai.sua(tmp_path, p, True)
    except ValueError as e:
        doi("Bản sao không khớp" in str(e) and p.read_bytes() == b"{}")
    else:
        doi(False)


def test_chen_cau_hinh(tmp_path, monkeypatch, doi):
    p = tmp_path / "settings.local.json"
    p.write_bytes(b"{}")
    sao = cai.sao_luu
    chen = b'{"khac":true}'

    def sau_sao(*args):
        bak = sao(*args)
        p.write_bytes(chen)
        return bak

    monkeypatch.setattr(cai, "sao_luu", sau_sao)
    try:
        cai.sua(tmp_path, p, True)
    except cai.nc.LoiNho as e:
        doi("ghi chen" in str(e) and p.read_bytes() == chen)
    else:
        doi(False)


def test_nul(tmp_path, doi):
    r = chay(json_tin(prompt="xin\0chào"))
    doi(r.returncode == 0 and not r.stdout and not r.stderr and not list(tmp_path.iterdir()))


def test_sid_trong(tmp_path, doi):
    thu = tmp_path / "memory"
    thu.mkdir()
    (thu / "viec-dang-do.md").write_text("A", "utf8")
    (thu / "ban-giao-01.md").write_text("## Đọc trước tiên\nB", "utf8")
    o = dict(hook_event_name="SessionStart", cwd=str(tmp_path), session_id="  ")
    doi(dau.noi_dung(o, tmp_path) is None)


@pytest.mark.parametrize("du", [b"\xff", b"2026-12-21T11:00:00"])
def test_moc_hong(tmp_path, doi, du):
    p = tmp_path / "hook-luot" / (SID + ".txt")
    p.parent.mkdir()
    p.write_bytes(du)
    chu = nhac.xu_ly(TIN, False, GIO)
    doi("12:04" in chu and "cách" not in chu and p.read_bytes() == GIO.isoformat().encode())


def test_chen_moc(tmp_path, monkeypatch, doi):
    p = tmp_path / "hook-luot" / (SID + ".txt")
    p.parent.mkdir()
    p.write_bytes((GIO - timedelta(minutes=1)).isoformat().encode())
    chen = (GIO + timedelta(minutes=1)).isoformat().encode()
    doc = nhac.nc.doc_tep

    def doc_roi_chen(tep):
        cu = doc(tep)
        if tep == p and cu[0] != chen:
            p.write_bytes(chen)
        return cu

    monkeypatch.setattr(nhac.nc, "doc_tep", doc_roi_chen)
    chu = nhac.xu_ly(TIN, False, GIO)
    doi("12:04" in chu and "cách" not in chu and p.read_bytes() == chen)


@pytest.mark.parametrize("kieu", ["moi", "ban7", "rong", "khac"])
def test_cai_hai(tmp_path, monkeypatch, doi, kieu):
    monkeypatch.setattr(Path, "home", lambda: tmp_path)
    bot = "khac" if kieu == "khac" else "thuy-coi-2"
    p = tmp_path / ".orca" / "bots" / bot / ".claude" / "settings.local.json"
    p.parent.mkdir(parents=True)
    orca = {"hooks": [{"command": "orca"}]}
    nen = {"hooks": {"SessionStart": [], "UserPromptSubmit": [orca]}} if kieu == "rong" else {}
    if kieu == "ban7":
        cu = cai.nhom(False)
        if os.name == "nt":
            cu["hooks"][0]["command"] = sys.executable.swapcase()
        p.write_text(json.dumps({"hooks": {"UserPromptSubmit": [cu]}}), "utf8")
        moc = tmp_path / "sao-luu" / (cai.nc.bam(str(p.resolve()).encode()) + ".json")
        moc.parent.mkdir()
        moc.write_bytes(b"[false,false]")
    elif nen:
        p.write_text(json.dumps(nen), "utf8")

    def lenh(*args):
        monkeypatch.setattr(sys, "argv", ["cai_hook.py", "--bot", bot, *args])
        cai.main()
        return json.loads(p.read_bytes())

    mot = lenh("--cai")
    hai = lenh("--cai")
    so_bak = len(list((tmp_path / "sao-luu").glob("*.bak")))
    monkeypatch.setattr(nhac, "nap", lambda p, kiem: [])  # Đích 4b được kiểm riêng, không đọc tệp thật.
    ba = lenh("--cai", "--phan-xa")
    bon = lenh("--go")
    ds = mot["hooks"]["UserPromptSubmit"]
    dau = mot["hooks"].get("SessionStart")
    doi(mot == hai and so_bak == 1 and bon == nen
        and len(ds) == (2 if kieu == "rong" else 1)
        and ds[-1]["hooks"][0]["args"][-1].endswith("hook_nhac.py")
        and ba["hooks"]["UserPromptSubmit"][-1] == cai.nhom(True)
        and ba["hooks"].get("SessionStart") == dau
        and (dau is None if kieu == "khac" else len(dau or []) == 1
             and dau[0]["hooks"][0]["args"][-1].endswith("hook_dau_phien.py")))


def test_cai_nha_bi_danh(tmp_path, monkeypatch, capsys, doi):
    # Đường dẫn nhà và đường đã resolve khác nhau, kể cả khi không có quyền tạo liên kết.
    (tmp_path / "qua").mkdir()
    nha = tmp_path / "qua" / ".."
    monkeypatch.setattr(Path, "home", lambda: nha)
    bot = tmp_path / ".orca" / "bots" / "thuy-coi-2"
    bot.mkdir(parents=True)
    monkeypatch.setattr(sys, "argv", ["cai_hook.py", "--cai", "--bot", "thuy-coi-2"])
    cai.main()
    nhom = json.loads((bot / ".claude" / "settings.local.json").read_bytes())["hooks"]
    ra = capsys.readouterr().out
    doi(set(nhom) == {"UserPromptSubmit", "SessionStart"} and all(ten in ra for ten in nhom))


def test_cai_thieu_moc(tmp_path, monkeypatch, capsys, doi):
    monkeypatch.setattr(Path, "home", lambda: tmp_path)
    p = tmp_path / ".orca" / "bots" / "thuy-coi-2" / ".claude" / "settings.local.json"
    p.parent.mkdir(parents=True)
    du = json.dumps({"hooks": {k: [cai.nhom(False, k)] for k in (cai.SU_KIEN, cai.DAU)}}).encode()
    p.write_bytes(du)
    cai.sua(tmp_path, p, True)
    giu = p.read_bytes() == du
    canh_cai = capsys.readouterr().err
    cai.sua(tmp_path, p, False)
    canh_go = capsys.readouterr().err
    doi(giu and all("thiếu mốc cấu hình" in s for s in (canh_cai, canh_go))
        and json.loads(p.read_bytes()) == {"hooks": {"SessionStart": [], "UserPromptSubmit": []}})


def test_mau_windows(monkeypatch, doi):
    with monkeypatch.context() as m:
        m.setattr(os, "name", "nt")
        m.setattr(sys, "executable", "C:/Mau/Python.exe")
        mau = cai.nhom(False)
        x = cai.nhom(False)
        x["hooks"][0]["command"] = "c:/mau/python.EXE"
        hop_le = cai.dung_mau(x, mau)
        thua = cai.dung_mau(x | {"matcher": "startup"}, mau)
        x["hooks"][0]["timeout"] = 5
        sua = cai.dung_mau(x, mau)
    doi(hop_le and not thua and not sua)


def test_cai_moc_loi(tmp_path, doi):
    p = tmp_path / "settings.local.json"
    cai.sua(tmp_path, p, True)
    du = p.read_bytes()
    moc, = (tmp_path / "sao-luu").glob("*.json")
    moc.write_bytes(b'[false, "false"]')
    try:
        cai.sua(tmp_path, p, False)
    except ValueError:
        doi(p.read_bytes() == du)
    else:
        doi(False)


def test_cai_dau_la(tmp_path, monkeypatch, doi):
    monkeypatch.setattr(Path, "home", lambda: tmp_path)
    p = tmp_path / ".orca" / "bots" / "thuy-coi-2" / ".claude" / "settings.local.json"
    p.parent.mkdir(parents=True)
    du = b'{"hooks":{"SessionStart":[{"command":"hook_dau_phien.py"}]}}'
    p.write_bytes(du)
    try:
        cai.sua(tmp_path, p, True)
    except ValueError:
        doi(p.read_bytes() == du and not (tmp_path / "sao-luu").exists())
    else:
        doi(False)


@pytest.mark.parametrize("loi", [nhac.nc.LoiNho, PermissionError])
def test_loi_trang_thai(monkeypatch, loi, doi):
    def ban(*args):
        raise loi("bận")

    monkeypatch.setattr(nhac, "cap_nhat", ban)
    chu = nhac.xu_ly(TIN, False, GIO)
    doi("12:04" in chu and "cách" not in chu)


def test_dau(tmp_path, doi):
    thu = tmp_path / "memory"
    thu.mkdir()
    (thu / "viec-dang-do.md").write_text("Việc " * 2000, "utf8")
    (thu / "ban-giao-01.md").write_text("# Đọc trước tiên\ncũ", "utf8")
    (thu / "ban-giao-02.md").write_text("bỏ\n## A (ĐỌC TRƯỚC TIÊN)\nmới\n### B\n" + "ế" * 4000, "utf8")
    o = TIN | dict(hook_event_name="SessionStart", cwd=str(tmp_path))
    chu = dau.noi_dung(o, tmp_path)
    doi(len(chu.encode()) <= 6000 and chu.count("đã cắt") == 2 and "mới" in chu and "cũ" not in chu
        and "bỏ" not in chu and not dau.noi_dung(TIN | dict(cwd=str(tmp_path)), tmp_path)
        and not dau.noi_dung(o | dict(cwd="khac"), tmp_path)
        and dau.doc_truoc("## Đọc trước tiên\nA\n## B\nC").strip() == "A")


def test_session(tmp_path, doi):
    bot = tmp_path / ".orca" / "bots" / "thuy-coi-2"
    thu = bot / "memory"
    thu.mkdir(parents=True)
    raw = json_tin(cwd=str(bot), hook_event_name="SessionStart")

    def goi():
        return subprocess.run([sys.executable, "-I", "-B", "-X", "utf8", str(THU / "hook_dau_phien.py")],
                              input=raw, capture_output=True, timeout=5,
                              env=dict(os.environ, HOME=str(tmp_path), USERPROFILE=str(tmp_path)))

    thieu = goi()
    (thu / "viec-dang-do.md").write_bytes(b"A")
    p = thu / "ban-giao-01.md"
    p.write_bytes(b"\xff")
    hong = goi()
    p.write_text("## Đọc trước tiên\nB", "utf8")
    r = goi()
    doi(all(x.returncode == 0 and not x.stderr and not x.stdout for x in (thieu, hong))
        and r.returncode == 0 and json.loads(r.stdout)["hookSpecificOutput"] ==
        dict(hookEventName="SessionStart", additionalContext="Việc đang dở\nA\nĐọc trước tiên\nB"))
