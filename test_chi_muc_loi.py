"""Hội thoại tự đặt, gồm cả dòng JSON chứa nửa cặp UTF-16."""
import json
import os

import pytest

import chi_muc
import loc
from test_bat_bien import sai  # noqa: F401


@pytest.mark.parametrize("uid", [None, "ma\udfff"])
def test_utf16_le(tmp_path, uid, sai):
    p = tmp_path / "nguon" / "du-an" / "gia.jsonl"
    p.parent.mkdir(parents=True)
    nguon = [("claude", tmp_path / "nguon", (".jsonl",))]
    with chi_muc.mo_db(tmp_path / "thu.db") as db:
        for i, chu in enumerate(["trước\ud800 sau 😀", "tiếp tục"]):
            with p.open("a", encoding="utf8") as f:
                print(json.dumps(dict(type="user", uuid=uid if not i else "tiep", cwd="x\udc01",
                                      entrypoint="cli", message=dict(content=chu))), file=f)
            chi_muc.cap_nhat(db, nguon)
        assert ([x[0] for x in db.execute("SELECT goc FROM tin ORDER BY id")]
                == ["trước\ufffd sau 😀", "tiếp tục"]) != sai


@pytest.mark.parametrize("noi", ["cli", "codex"])
@pytest.mark.parametrize("chu", ["Kiểm mù PR #7", "Xác nhận hẹp phần ghi", "Review PR #8"])
def test_tieu_de_worker(noi, chu, sai):
    assert (loc.loc_noi_dung(chu, noi) == (chu, None)
            and loc.loc_noi_dung(chu, noi, worker=True)[0] is None) != sai


@pytest.mark.parametrize("dau", ["/", "\\"])
def test_lich_ho_so(monkeypatch, dau, sai):
    nha = "Q:/Thu/" + "Mẫu (1)+"
    monkeypatch.setattr(loc, "_LICH", loc._mau_lich(nha))
    chu = "Làm Đợt 3 trong tệp " + (nha + "/.orca/automations/thu.md").replace("/", dau)
    assert (loc.loc_noi_dung(chu, "cli") == (None, "lich")
            and loc.loc_noi_dung(chu.replace("Mẫu", "Khác"), "cli")[0]
            and loc.loc_noi_dung(chu.replace(".orca", ".orca-tam"), "cli")[0] is not None) != sai


def test_ten_tep_khong_utf8(tmp_path, monkeypatch, sai):
    du_an = tmp_path / "nguon" / "du-an"
    du_an.mkdir(parents=True)
    p_tot = du_an / "tot.jsonl"
    dong = json.dumps(dict(type="user", uuid="u-tot", cwd="x", entrypoint="cli",
                           message=dict(content="tiếp tục"))) + "\n"
    p_tot.write_text(dong, encoding="utf-8")
    if os.name != "nt":
        p_la = os.fsencode(du_an) + b"/la-\xff.jsonl"
        with open(p_la, "wb") as f:
            f.write(dong.encode("utf-8"))
    else:
        liet_ke_goc = chi_muc.liet_ke

        def liet_ke_gia(nguon, loi=None, lich_su=False):
            return [("claude/du-an/la-\udcff.jsonl", str(p_tot), p_tot.stat())] + liet_ke_goc(nguon, loi, lich_su)

        monkeypatch.setattr(chi_muc, "liet_ke", liet_ke_gia)
    nguon = [("claude", tmp_path / "nguon", (".jsonl",))]
    with chi_muc.mo_db(tmp_path / "thu.db") as db:
        kq = chi_muc.cap_nhat(db, nguon)
        goc = [x[0] for x in db.execute("SELECT goc FROM tin ORDER BY id")]
    # Thông báo lỗi phải mã hóa được UTF-8, và tệp hợp lệ khác vẫn lập chỉ mục bình thường.
    sach = all(x.encode("utf-8") for x in kq["loi_doc"])
    assert (len(kq["loi_doc"]) == 1 and sach and goc == ["tiếp tục"]) != sai
