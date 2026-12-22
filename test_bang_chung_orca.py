"""Bằng chứng trích đoạn từ phiên Orca: ba kết quả (chứng minh được, chưa rõ người gõ, không nhận).

Bản ghi giả đúng dạng Orca ghi (entrypoint=orca, promptSource=sdk, không có origin). Mọi chữ là câu tự đặt.
"""
import json
from datetime import date

import pytest

import chi_muc
import chung
import nho_chung as nc
import test_bai_hoc
from test_bat_bien import sai  # noqa: F401
from test_ho_so import CAU_1, HOM_NAY, K1, K_MOI, TEN, _chot, _tin_cl, m  # noqa: F401
from test_kho_drive import _dong_bo, _tin, dat

NGUOI_GO = "anh muốn giữ bản nháp này tới cuối tuần sau"
VACH = "─" * 60
SOUL = "[Your SOUL.md, as of now]\n- quy tắc mẫu\n"


def tin(chu, **kw):
    o = {"type": "user", "entrypoint": "orca", "promptSource": "sdk", "turnOrigin": "sdk", "rowSource": "local",
         "uuid": "g1", "timestamp": "2026-06-14T03:00:00Z", "message": {"role": "user", "content": chu}}
    return {k: v for k, v in dict(o, **kw).items() if v is not None}


def hang_doi(chu, che_do="prompt"):
    return {"type": "attachment", "entrypoint": "orca", "uuid": "g2", "timestamp": "2026-06-14T03:00:00Z",
            "attachment": {"type": "queued_command", "commandMode": che_do, "prompt": chu}}


def thu(than, tu="bot-mau (bot:mau)"):
    return f"──── From: {tu} (status) ────\nSubject: báo cáo mẫu\n{than}\n{VACH}"


def binh_luan(ai):
    return thu(f'{ai} changed item 1 "mẫu":\n- item 1 "mẫu": commented (event e1):\n<<<\n{CAU_1}\n>>>',
               "ORCA:ITEMS (orca:items)")


def xet(m, *tins, trich=CAU_1, khoa=K_MOI):
    m.phien_tep(khoa, "".join(json.dumps(o, ensure_ascii=False) + "\n" for o in tins))
    return nc.kiem_trich_phien(khoa, trich, date(2026, 6, 14), str(m.db), m.phien, date(2026, 6, 15))


NHAN = {
    "tron": tin(CAU_1),
    "hang_doi": hang_doi(CAU_1),
    "sau_khoi": tin(f"[Orca: tình hình mẫu]\n<<<\nphần máy mẫu\n>>>\n{CAU_1}"),
    "truoc_khoi": tin(f"{CAU_1}\n[Orca: nhắc việc mẫu]"),
    "sau_thu": tin(f"{thu('thân thư mẫu')}\n{CAU_1}"),
    "canh_doan_dan": tin(f"<pasted_content>chữ dán mẫu</pasted_content>\n{CAU_1}"),
    "chu_binh_luan": tin(binh_luan("Your owner")),
    "sau_soul": tin(f"{SOUL}- hết: or what your owner asks now.\n{CAU_1}"),
}


@pytest.mark.parametrize("ca", NHAN)
def test_orca_nhan_la_chua_ro(m, ca, sai):
    assert (xet(m, NHAN[ca]) == (None, nc.CHUA_RO)) != sai


# Trích đoạn nằm trong phần máy; nhiều ca có lời người gõ thật trong CÙNG tin.
MAY = {
    "thu": tin(f"{thu(CAU_1)}\n{NGUOI_GO}"),
    "thu_hop": tin(f"[Agent mail for you]\nSubject: mẫu\n{CAU_1}\n{VACH}\n{NGUOI_GO}"),
    "thu_khong_ro_than": tin(f"[Agent mail for you]\n{CAU_1}\n{NGUOI_GO}"),
    "khoi": tin(f"[Orca: tình hình mẫu]\n<<<\n{CAU_1}\n>>>\n{NGUOI_GO}"),
    "khoi_khong_dong": tin(f"[Orca: tình hình mẫu\n{CAU_1}\n{NGUOI_GO}"),
    "nhac_he_thong": tin(f"<system-reminder>{CAU_1}</system-reminder>\n{NGUOI_GO}"),
    "doan_dan": tin(f"<pasted_content>{CAU_1}</pasted_content>\n{NGUOI_GO}"),
    "chi_dan": tin(f"<pasted_content>{CAU_1}</pasted_content>"),
    "dan_khong_dong": tin(f"{NGUOI_GO}\n<pasted_content>\n{CAU_1}"),
    "may_binh_luan": tin(binh_luan("Bot mẫu")),
    "soul_khong_moc": tin(f"{SOUL}\n{CAU_1}"),
    "hook": tin(f"{NGUOI_GO}\nStop hook feedback:\n{CAU_1}"),
    "hook_the": tin(f"{NGUOI_GO}\n<user-prompt-submit-hook>{CAU_1}</user-prompt-submit-hook>"),
    "khoi_le": tin(f"{NGUOI_GO}\n<<<\n{CAU_1}\n>>>"),
    "lich_the": tin(f"<scheduled-task>{CAU_1}</scheduled-task>"),
    "hen_gio": tin(f"[Orca: it is 2026-06-14T03:00+07:00, the time you were asked to act at]\n{CAU_1}"),
    "chay_lich": tin(f"[Orca sent this automation run]\n{CAU_1}"),
    "phien_cache": tin(f"[phien-cache] {CAU_1}"),
    "thong_bao": tin(f"<task-notification>{CAU_1}</task-notification>"),
    "hang_doi_thong_bao": hang_doi(CAU_1, "task-notification"),
    "nguon_he_thong": tin(CAU_1, promptSource="system"),
    "luot_hen": tin(CAU_1, turnOrigin="scheduled"),
    "tac_tu_khac": tin(CAU_1, origin={"kind": "peer"}),
    "tin_meta": tin(CAU_1, isMeta=True),
    "nhanh_phu": tin(CAU_1, isSidechain=True),
    "cli": tin(CAU_1, entrypoint="cli"),
}


@pytest.mark.parametrize("ca", MAY)
def test_orca_phan_may_khong_lam_chung(m, ca, sai):
    loi, canh = xet(m, MAY[ca])
    assert (loi is not None and canh is None) != sai


NOI = {
    "dan": "{}<pasted_content>chữ dán mẫu</pasted_content>{}",
    "nhac": "{} <system-reminder>nhắc mẫu</system-reminder> {}",
    "khoi": "{}\n[Orca: nhắc việc mẫu]\n{}",
    "thu": "{}\n" + thu("thân thư mẫu") + "\n{}",
    "soul": "{}\n" + SOUL + "- hết: or what your owner asks now.\n{}",
}


@pytest.mark.parametrize("ca", NOI)
def test_orca_khong_noi_qua_phan_may(m, ca, sai):
    """Hai nửa ở hai bên phần máy không ghép thành một câu đã nói."""
    tu = CAU_1.split()
    loi, _ = xet(m, tin(NOI[ca].format(" ".join(tu[:5]), " ".join(tu[5:]))))
    assert (loi is not None) != sai


def test_orca_phien_worker(m, sai):
    loi, _ = xet(m, tin("You are a worker started by Orca. Việc mẫu."), tin(CAU_1))
    assert (loi is not None and "không đủ bằng chứng" in loi) != sai


@pytest.mark.parametrize("them", ["", "\nghi chú thêm của lượt chạy"])
def test_orca_lich_trong_chi_muc(m, them, sai):
    """Prompt lịch không có dấu gì trong bản ghi: chỉ nhận ra nhờ bảng lịch của chỉ mục."""
    with chi_muc.mo_db(str(m.db)) as db:
        db.execute("INSERT INTO lich VALUES(?)", (f"Việc hằng ngày: {CAU_1}.",))
    db.close()
    loi, _ = xet(m, tin(f"Việc hằng ngày: {CAU_1}.{them}"))
    assert (loi is not None) != sai


def test_orca_lech_dau(m, sai):
    loi, _ = xet(m, tin(chung.bo_dau(CAU_1)))
    assert (loi is not None and "lệch dấu" in loi) != sai


def test_noi_dung_su_that_khi_thieu_chung(m, sai):
    """Có trong phiên mà thiếu bằng chứng thì không được nói «không có»."""
    co, _ = xet(m, tin(CAU_1, entrypoint="cli"))
    khong, _ = xet(m, tin(NGUOI_GO))
    assert ("không đủ bằng chứng" in co and "không có trong" in khong) != sai


def test_co_chung_cu_thi_khong_canh_bao(m, sai):
    assert (xet(m, tin(CAU_1), json.loads(_tin_cl(CAU_1, "g3"))) == (None, None)) != sai


def test_ghi_ro_loai_bang_chung(m, sai):
    m.tao()
    m.phien_tep(K_MOI, json.dumps(tin(CAU_1 + ". " + NGUOI_GO), ensure_ascii=False) + "\n")
    assert _chot(m) == 0  # K1: có bằng chứng người gõ
    assert _chot(m, nguon=f"phien:{K_MOI}") == 0 and "cảnh báo" in m.ra
    assert _chot(m, NGUOI_GO, nguon=f"phien:{K_MOI}") == 0
    c1, c2, c3 = [d for d in m.dong() if d.startswith("- C-")]
    assert c1.startswith("- C-1 [NGƯỜI DÙNG] «")
    assert (all(f"[{'PHIÊN ORCA, CHƯA RÕ NGƯỜI GÕ'}] «" in d and "[NGƯỜI DÙNG]" not in d for d in (c2, c3))) != sai
    assert m.chay("kiem", TEN) == 0
    canh = [d for d in m.ra.splitlines() if "cảnh báo" in d]
    assert len(canh) == 1 and "2 dòng" in canh[0] and canh[0].endswith("C-2, C-3") and "CHƯA chứng minh" in canh[0]


def test_dong_cu_mang_nhan_nguoi_dung_van_canh_bao(m, sai):
    """Dòng ghi từ trước mang nhãn [NGƯỜI DÙNG] nhưng chỉ khớp phiên Orca: đạt, và phải có cảnh báo."""
    m.tao()
    m.phien_tep(K_MOI, _tin_cl(CAU_1, "g4"))
    assert _chot(m, nguon=f"phien:{K_MOI}") == 0
    m.phien_tep(K_MOI, json.dumps(tin(CAU_1), ensure_ascii=False) + "\n")
    assert m.chay("kiem", TEN) == 0
    assert ("1 dòng" in m.ra and "CHƯA chứng minh" in m.ra) != sai


def test_bai_hoc_cung_luat(tmp_path, capsys, monkeypatch, sai):
    monkeypatch.setenv("BO_NHO_THU", "1")
    b = test_bai_hoc.Moi(tmp_path, capsys)
    p = tmp_path / "phien" / K_MOI
    p.parent.mkdir(parents=True)
    p.write_text(json.dumps(tin(CAU_1), ensure_ascii=False) + "\n", encoding="utf-8")
    assert b.tao() == 0
    assert b.chay("gap", "BH-1", "--trich", CAU_1, "--ngay", "2026-06-01", "--nguon", f"phien:{K_MOI}") == 0
    assert "CHƯA chứng minh" in b.ra
    assert (b.chay("kiem") == 0 and "1 dòng" in b.ra and "CHƯA chứng minh" in b.ra) != sai


# ---------------------------------------------------------------- nợ nhẹ của --kiem
@pytest.mark.parametrize("codex", [True, False])
def test_kiem_nhac_codex_chua_luu(tmp_path, monkeypatch, capsys, codex, sai):
    d = _dong_bo(tmp_path, monkeypatch)
    dat(tmp_path / (".codex/sessions/a/s.jsonl" if codex else ".claude/projects/D--x/s.jsonl"), _tin(), 10**18)
    assert d.main(["--kiem"]) == 1
    assert (("NHẮC: có phiên Codex" in capsys.readouterr().out) == codex) != sai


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
