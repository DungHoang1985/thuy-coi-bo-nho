"""Trích đoạn làm chứng: nguyên văn, liền mạch trong chữ THÔ của một tin vai người dùng (docs/THIET-KE-CHUNG-2-5.md).

Bản ghi giả đúng dạng thật; mọi chữ là câu tự đặt.
"""
import json
from datetime import date

import pytest

import chi_muc
import chung
import nho_chung as nc
import test_bai_hoc
from test_bat_bien import sai  # noqa: F401
from test_ho_so import CAU_1, K_MOI, TEN, U, _chot, _tin_cl, ho_so, m  # noqa: F401
from test_kho_drive import _dong_bo, _tin, dat

A, B = CAU_1[:CAU_1.index("dùng")].strip(), CAU_1[CAU_1.index("dùng"):]
VACH = "─" * 60
K_CODEX = f"codex/2026/06/14/rollout-x-{U}000000000005.jsonl"


def tin(chu, **kw):
    o = {"type": "user", "entrypoint": "orca", "promptSource": "sdk", "turnOrigin": "sdk", "rowSource": "local",
         "uuid": "g1", "timestamp": "2026-06-14T03:00:00Z", "message": {"role": "user", "content": chu}}
    return dict(o, **kw)


def desktop(chu):
    return tin(chu, entrypoint="claude-desktop", origin={"kind": "human"}, turnOrigin="human")


def kenh(chu):
    return tin(chu, origin={"kind": "channel"}, isMeta=True)


def hang_doi(chu, che_do="prompt", **kw):
    return dict({"type": "attachment", "entrypoint": "orca", "uuid": "g2", "timestamp": "2026-06-14T03:00:00Z",
                 "attachment": {"type": "queued_command", "commandMode": che_do, "prompt": chu}}, **kw)


def codex(chu, dang="cu", nguon="user"):
    p = ({"type": "user_message", "message": chu} if dang == "cu" else
         {"type": "item_completed", "item": {"type": "UserMessage", "id": "i1", "content": [{"type": "text", "text": chu}]}})
    return [{"type": "session_meta", "payload": {"thread_source": nguon}}, {"type": "event_msg", "payload": p}]


def khoi(*chu):
    return [{"type": "text", "text": x} for x in chu]


def binh_luan(*chu):
    return ("──── From: ORCA:ITEMS (orca:items) (status) ────\nSubject: mẫu\nYour owner changed item 1:\n"
            + "\n".join(f"- item 1: commented (event e1):\n<<<\n{x}\n>>>" for x in chu) + f"\n{VACH}")


def xet(m, *tins, khoa=K_MOI, trich=CAU_1):
    m.phien_tep(khoa, "".join(json.dumps(o, ensure_ascii=False) + "\n" for o in tins))
    return nc.kiem_trich_phien(khoa, trich, date(2026, 6, 14), m.phien, date(2026, 6, 15))


# Hai nửa câu có thật nhưng không liền nhau: không bao giờ được nhận, ở mọi loại nguồn.
NOI = {
    "dan": f"{A} <pasted_content>xyz</pasted_content> {B}",
    "nhac": f"{A} <system-reminder>xyz</system-reminder> {B}",
    "hai_kenh": f"<channel source=\"x\">{A}</channel>\n<channel source=\"x\">{B}</channel>",
    "khoi_orca": f"{A}\n[Orca: nhắc việc mẫu]\n{B}",
    "hai_binh_luan": binh_luan(A, B),
    "binh_luan_va_sau_thu": f"{binh_luan(A)}\n{B}",
    "hai_khoi_chu": khoi(A, B),
}


@pytest.mark.parametrize("nguon", [tin, desktop, kenh, hang_doi])
@pytest.mark.parametrize("ca", NOI)
def test_khong_nhan_cau_ghep(m, ca, nguon, sai):
    loi, _ = xet(m, nguon(NOI[ca]))
    assert (loi is not None and "liền mạch" in loi) != sai


@pytest.mark.parametrize("nguon", [tin, desktop])
def test_khong_ghep_qua_hai_tin(m, nguon, sai):
    assert (xet(m, nguon(A), nguon(B))[0] is not None) != sai


# Có nguyên văn trong phiên nhưng không chứng minh được ai gõ. Vài ca chắc là lời máy: chấp nhận, miễn nhãn đúng.
CHUA_RO = {
    "orca": tin(CAU_1), "orca_xuong_dong": tin(f"{A}\n{B}"), "orca_khoi": tin(khoi("ảnh mẫu", CAU_1)),
    "hang_doi": hang_doi(CAU_1), "telegram": kenh(f"<channel source=\"x\">{CAU_1}</channel>"),
    "cli": tin(CAU_1, entrypoint="cli", origin={"kind": "human"}), "desktop_khong_nguon": tin(CAU_1, entrypoint="claude-desktop"),
    "thu": tin(f"──── From: bot-mau (bot:mau) ────\n{CAU_1}\n{VACH}"), "dan": tin(f"<pasted_content>{CAU_1}</pasted_content>"),
    "hook": tin(f"UserPromptSubmit hook output:\n{CAU_1}"), "binh_luan": tin(binh_luan(CAU_1)),
    "desktop": desktop(CAU_1), "desktop_dan": desktop(f"<pasted_content>{CAU_1}</pasted_content>"),
    "dieu_phoi": tin(f"lời mẫu\nĐiều phối nhắc: {CAU_1}"),
}


@pytest.mark.parametrize("ca", CHUA_RO)
def test_chua_ro_nguoi_go(m, ca, sai):
    assert (xet(m, CHUA_RO[ca]) == (None, nc.CHUA_RO)) != sai


@pytest.mark.parametrize("dang", ["cu", "moi"])
def test_codex_chua_ro(m, dang, sai):
    assert (xet(m, *codex(CAU_1, dang), khoa=K_CODEX) == (None, nc.CHUA_RO)) != sai


# Trường cấu trúc nói rõ là máy: bỏ cả bản ghi.
MAY = {
    "he_thong": tin(CAU_1, promptSource="system"), "hang_doi_he_thong": hang_doi(CAU_1, promptSource="system"),
    "thong_bao": hang_doi(CAU_1, "task-notification"), "nguon_khac": tin(CAU_1, origin={"kind": "peer"}),
    "nhanh_phu": tin(CAU_1, isSidechain=True), "meta": tin(CAU_1, isMeta=True), "tom_tat": tin(CAU_1, isCompactSummary=True),
    "chi_xem": tin(CAU_1, isVisibleInTranscriptOnly=True), "luot_hen": tin(CAU_1, turnOrigin="scheduled"),
    "ket_qua": tin(CAU_1, toolUseResult={"x": 1}), "tra_loi": tin(CAU_1, type="assistant"),
}


@pytest.mark.parametrize("ca", MAY)
def test_truong_cau_truc_la_may(m, ca, sai):
    assert (xet(m, MAY[ca])[0] is not None) != sai


def test_codex_phien_con(m, sai):
    assert (xet(m, *codex(CAU_1, nguon="subagent"), khoa=K_CODEX)[0] is not None) != sai


def test_lech_dau(m, sai):
    loi, _ = xet(m, tin(chung.bo_dau(CAU_1)))
    assert (loi is not None and "lệch dấu" in loi) != sai


@pytest.mark.parametrize("ngay,ma", [("2026-06-15", 0), ("2026-06-20", 1)])
def test_chi_muc_khong_thay_tep_goc(m, ngay, ma, sai):
    """Chỉ mục có đủ câu mà tệp gốc đã mất: không kiểm lại được, theo ân hạn, không bao giờ coi là khớp."""
    m.tao()
    assert _chot(m, nguon=f"phien:{K_MOI}") == 1  # lúc ghi phải đọc được tệp gốc
    m.phien_tep(K_MOI, json.dumps(desktop(CAU_1), ensure_ascii=False) + "\n")
    assert _chot(m, nguon=f"phien:{K_MOI}") == 0
    (m.phien / K_MOI).unlink()
    with chi_muc.mo_db(str(m.db)) as db:
        db.execute("INSERT INTO tin(uuid,khoa,ts,goc,kd,nguon) VALUES('z',?,'',?,'','nguoi')", (K_MOI, CAU_1))
    db.close()
    assert (m.chay("kiem", TEN, hom_nay=ngay) == ma and "không kiểm lại được" in m.ra) != sai


def test_nhan_luc_ghi_va_canh_bao_gop(m, sai):
    m.tao()
    m.phien_tep(K_MOI, json.dumps(tin(CAU_1 + ". và thêm một ý nữa cho đủ"), ensure_ascii=False) + "\n")
    assert _chot(m) == 0  # K1: tin Claude Desktop
    assert _chot(m, nguon=f"phien:{K_MOI}") == 0 and "CHƯA rõ" in m.ra
    assert _chot(m, "và thêm một ý nữa cho đủ", nguon=f"phien:{K_MOI}") == 0
    nhan = [d.split("«")[0] for d in m.dong() if d.startswith("- C-")]
    assert (nhan == [f"- C-{i} [CHƯA RÕ NGƯỜI GÕ] " for i in (1, 2, 3)]) != sai
    assert m.chay("kiem", TEN) == 0
    canh = [d for d in m.ra.splitlines() if "cảnh báo" in d]
    assert len(canh) == 1 and "3 dòng" in canh[0] and canh[0].endswith("C-1, C-2, C-3") and "CHƯA rõ" in canh[0]


@pytest.mark.parametrize("ca,nhan", [("orca", "CHƯA RÕ NGƯỜI GÕ"), ("desktop_dan", "CHƯA RÕ NGƯỜI GÕ"),
                                     ("mat", "CHƯA KIỂM LẠI ĐƯỢC NGUỒN"), ("khac", "CHƯA KIỂM LẠI ĐƯỢC NGUỒN"),
                                     ("lech_kieu", "CHƯA KIỂM LẠI ĐƯỢC NGUỒN")])
def test_nhan_ba_luc_ghi_xem_kiem(m, monkeypatch, ca, nhan, sai):
    """Dòng cũ mang nhãn [NGƯỜI DÙNG] (bản trước ghi): ghi mới, xem và kiểm đều không khẳng định người gõ; tệp giữ
    nguyên."""
    m.tao()
    p = f"phien:{K_MOI}"
    m.phien_tep(K_MOI, json.dumps(CHUA_RO.get(ca, tin(CAU_1)), ensure_ascii=False) + "\n")
    assert _chot(m, nguon=p) == 0 and "CHƯA rõ" in m.ra
    ghi = next(d for d in m.dong() if d.startswith("- C-1 "))
    with monkeypatch.context() as mp:
        mp.setattr(ho_so, "NHAN_CHUA_RO", "NGƯỜI DÙNG")
        assert _chot(m, nguon=p) == 0
    if ca == "khac":
        m.phien_tep(K_MOI, _tin_cl("một câu hoàn toàn khác hẳn", "g5"))
    elif ca == "mat":
        (m.phien / K_MOI).unlink()
    elif ca == "lech_kieu":
        m.phien_tep(K_MOI, json.dumps(tin(45)) + "\n")
    truoc = m.chinh.read_bytes()
    assert "- C-2 [NGƯỜI DÙNG]" in truoc.decode()
    assert m.chay("xem", TEN) == 0
    xem = [d for d in m.ra.splitlines() if d.startswith("- C-")]
    assert ("[CHƯA RÕ NGƯỜI GÕ]" in ghi and len(xem) == 2 and all(f" [{nhan}] «" in d for d in xem)
            and "[NGƯỜI DÙNG]" not in m.ra) != sai
    assert m.chinh.read_bytes() == truoc
    assert m.chay("kiem", TEN) == int(ca in ("khac", "lech_kieu"))
    assert ("2 dòng" in m.ra and "C-1, C-2" in m.ra) == (nhan == "CHƯA RÕ NGƯỜI GÕ")


BI_MAT = "chữ trong tin không được in"
SAI_KIEU = {
    "message": tin("", message=BI_MAT), "content": tin(45), "khoi": tin([BI_MAT]), "text": tin([{"type": "text", "text": [BI_MAT]}]),
    "origin": tin(CAU_1, origin=BI_MAT), "attachment": hang_doi("", attachment=[BI_MAT, "queued_command"]), "prompt": hang_doi(7),
    "payload": {"type": "event_msg", "payload": [BI_MAT, "user_message"]},
    "cx_message": {"type": "event_msg", "payload": {"type": "user_message", "message": [BI_MAT]}},
    "cx_item": {"type": "event_msg", "payload": {"type": "item_completed", "item": [BI_MAT, "UserMessage"]}},
    "cx_content": codex("", "moi")[1] | {"payload": {"type": "x", "item": {"type": "UserMessage", "content": 7}}},
}


@pytest.mark.parametrize("ca", SAI_KIEU)
def test_lech_kieu_khong_dung_cac_ho_so_sau(m, ca, sai):
    """Tệp phiên sai kiểu: lỗi có khóa và số dòng, không in nội dung, và hồ sơ đứng sau vẫn được kiểm."""
    khoa = K_CODEX if ca.startswith(("cx_", "payload")) else K_MOI
    dung = codex(CAU_1) if khoa == K_CODEX else [tin("dòng đầu mẫu"), tin(CAU_1)]
    ghi = lambda ds: m.phien_tep(khoa, "".join(json.dumps(o, ensure_ascii=False) + "\n" for o in ds))  # noqa: E731
    m.tao()
    m.tao("zz--sau")
    ghi(dung)
    assert _chot(m, nguon=f"phien:{khoa}") == 0
    ghi([*dung, SAI_KIEU[ca]])
    try:
        ma = m.chay("kiem")
    except (AttributeError, TypeError):
        ma = None
    assert (ma == 1 and f"{khoa}: dòng 3: trường" in m.ra and BI_MAT not in m.ra and "zz--sau: đạt" in m.ra) != sai


def test_hop_hoi_lech_kieu(m, sai):
    o = tin("", uuid=U + "0000000000aa", toolUseResult={"questions": [{"question": "Q", "header": 5}], "answers": {}})
    m.phien_tep(K_MOI, json.dumps(o) + "\n")
    try:
        loi = nc.kiem_hoi(K_MOI, U + "0000000000aa", "câu", "án", m.phien)
    except nc.LoiNho as e:
        loi = str(e)
    except TypeError:
        loi = ""
    assert ("dòng 1: trường header sai kiểu" in loi) != sai


def test_bai_hoc_cung_luat(tmp_path, capsys, monkeypatch, sai):
    monkeypatch.setenv("BO_NHO_THU", "1")
    b = test_bai_hoc.Moi(tmp_path, capsys)
    dat(tmp_path / "phien" / K_MOI, (json.dumps(tin(CAU_1)) + "\n").encode())
    assert b.tao() == 0
    assert b.chay("gap", "BH-1", "--trich", CAU_1, "--ngay", "2026-06-01", "--nguon", f"phien:{K_MOI}") == 0
    assert "CHƯA rõ" in b.ra
    assert (b.chay("kiem") == 0 and "1 dòng" in b.ra and "CHƯA rõ" in b.ra) != sai


# ---------------------------------------------------------------- nợ nhẹ của --kiem
@pytest.mark.parametrize("codex_", [True, False])
def test_kiem_nhac_codex_chua_luu(tmp_path, monkeypatch, capsys, codex_, sai):
    d = _dong_bo(tmp_path, monkeypatch)
    dat(tmp_path / (".codex/sessions/a/s.jsonl" if codex_ else ".claude/projects/D--x/s.jsonl"), _tin(), 10**18)
    assert d.main(["--kiem"]) == 1
    assert (("NHẮC: có phiên Codex" in capsys.readouterr().out) == codex_) != sai


def test_kiem_ten_tep_khong_utf8(tmp_path, monkeypatch, capsys, sai):
    d = _dong_bo(tmp_path, monkeypatch)
    p = tmp_path / ".claude" / "projects" / "D--x" / "s.jsonl"
    dat(p, _tin(), 10**18)
    monkeypatch.setattr(chi_muc, "liet_ke", lambda *a, **k: [("claude/D--x/la-\udcff.jsonl", str(p), p.stat())])
    try:
        ma = d.main(["--kiem"])
    except UnicodeEncodeError:
        ma = None
    assert (ma == 1 and "la-\\udcff.jsonl" in capsys.readouterr().out) != sai
