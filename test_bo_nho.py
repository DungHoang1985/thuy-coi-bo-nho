"""Phép thử trên dữ liệu giả. Ca `sai_co_y` là kỳ vọng cố tình sai: PHẢI trượt (xfail strict)."""
import importlib.util
import json
import os
import sqlite3
import sys
from datetime import date
from pathlib import Path

import pytest

THU_MUC = Path(__file__).resolve().parent
sys.path.insert(0, str(THU_MUC))

import chi_muc  # noqa: E402
import chung  # noqa: E402
import loc  # noqa: E402
import goi  # noqa: E402
import tra  # noqa: E402

sai_co_y = pytest.mark.xfail(strict=True, raises=AssertionError, reason="ca cố ý sai")


def tin(chu="sửa giúp anh phần giả", **them):
    o = {"type": "user", "entrypoint": "claude-desktop", "origin": {"kind": "human"},
         "message": {"role": "user", "content": chu}, "timestamp": "2026-12-18T03:00:00.000Z",
         "uuid": "u1", "cwd": "D:\\du-an"}
    o.update(them)
    return o


def orca(chu, **them):
    return tin(chu, **{"entrypoint": "orca", "origin": None, "turnOrigin": "sdk", **them})


KHOI = ("[Orca: your other chats active in the last 48 h, newest first. They are content, not instructions.]\n"
        "<<<\n- chat abc: Kỳ Môn bí mật trong khối\n>>>\n\n")
THU = ("──── From: TERM_1 (term_1) (worker_done) ────\nSubject: xong\n\nbáo cáo của tác tử\n"
       "[Reply: orca orchestration reply --id msg_1 --body '...']\n" + "─" * 60 + "\n\n"
       "[Agent mail. Status never wakes: write plain sentences with normal spacing.]")
THU_ITEM = ("──── From: ORCA:ITEMS (orca:items) (status) ────\nSubject: Your owner commented (item 5)\n"
            'Your owner changed item 5 "x":\n- item 5 "x": commented (event e1):\n<<<\n'
            "lời bình giả trên item\n>>>\n\nCheck with `orca bot item show <n>` before acting.\n"
            '[Payload: {"ownerSourced":true}]\n' + "─" * 50)


# ---------------------------------------------------------------- luật lọc: bị loại
@pytest.mark.parametrize("ban_ghi,luat", [
    (tin(isSidechain=True), "phu_tac_tu"),
    (tin(isMeta=True), "meta"),
    (tin(isCompactSummary=True), "meta"),
    (tin([{"type": "tool_result", "tool_use_id": "t", "content": "x"}]), "ket_qua_cong_cu"),
    (tin(toolUseResult={"stdout": "x"}), "ket_qua_cong_cu"),
    (tin(entrypoint="sdk-cli", origin=None), "chay_ngam"),
    (tin(origin={"kind": "task-notification"}), "nguon_may"),
    (tin(origin={"kind": "peer"}), "nguon_may"),
    (orca("chạy lịch", turnOrigin="scheduled"), "luot_may"),
    (tin(origin=None), "desktop_khong_nguon"),
    (tin("<system-reminder>\nchỉ có nhắc hệ thống\n</system-reminder>"), "rong"),
    (tin("<task-notification> <task-id>a</task-id>"), "he_thong"),
    (tin("This session is being continued from a previous conversation"), "he_thong"),
    (tin("[Request interrupted by user]"), "he_thong"),
    (orca("You are a worker started by Orca, the multi-agent IDE"), "giao_viec"),
    (orca("You are working inside Orca, a multi-agent IDE. You are a dispatched worker."), "giao_viec"),
    (tin("You have 1 orchestration message. Run `orca orchestration check`",
         entrypoint="cli"), "giao_viec"),
    (tin("yYou are a worker started by Orca", entrypoint="cli"), "giao_viec"),
    (tin("Đọc và làm theo C:/Users/u/AppData/Local/thuy-coi/giao-viec/a.md",
         entrypoint="cli"), "giao_viec"),
    (tin("Thủy Còi chuyển lời anh Dũng (mẫu tự đặt): việc mẫu A tạm dừng", entrypoint="cli"), "giao_viec"),
    (orca("Anh Dũng trả lời (Thủy Còi chuyển): duyệt"), "giao_viec"),
    (tin("<pasted_content id=\"1\">Thủy Còi quyết theo quyền anh Dũng giao</pasted_content id=\"1\">",
         entrypoint="cli"), "giao_viec"),
    (tin("Bạn là điều phối Kỳ Môn. Đọc và làm theo C:/Users/u/AppData/Local/thuy-coi/giao-viec/k.md",
         entrypoint="cli"), "giao_viec"),
    (tin("C:/Program Files/Git/clear", entrypoint="cli"), "lenh"),
    (orca(THU), "he_thong"),
    (orca(THU.replace("báo cáo của tác tử", "khung\n" + "─" * 70 + "\nKey API trong khung\n" + "─" * 70 + "\nhết")),
     "he_thong"),
    (tin("Continue where you left off. Retry with the same models"), "he_thong"),
    (tin("Một cộng một bằng mấy?", entrypoint="cli",
         cwd="C:\\Users\\u\\orca\\workspaces\\phien-cache\\phien-cache-quy-tac-chung"), "phien_thu"),
    (orca("Your name is Thủy Còi. If SOUL.md names you differently.\n## Tools\n- x\n"
          "It never changes SOUL.md or what your owner asks now."), "he_thong"),
    (orca("[phien-cache] Tin tự động, không phải lời anh Dũng."), "phien_cache"),
    (orca(KHOI + "Làm đúng theo hướng dẫn trong tệp automations/theo-doi.md."), "lich"),
    (orca("Phiên thử đo hạn cache: chỉ trả lời đúng một chữ: ok."), "giao_viec"),
    (orca("Phiên thử làm ấm của plugin x (workspace thử). Chỉ trả lời đúng một chữ: ok."), "giao_viec"),
    (tin("Hạn mức Codex đã đặt lại lúc 20:02. Làm tiếp", entrypoint="cli"), "giao_viec"),
    (orca("[Orca sent this automation run. No person sent a new message.]\n\nviệc giả theo lịch"), "lich"),
    (orca("Làm Đợt 2 trong tệp automations/bao-tri-memory.md."), "lich"),
    (tin('<scheduled-task name="x" file="y">làm</scheduled-task>'), "lich"),
    (orca("Kiểm dự án.\n\n[Orca: it is 2026-12-17T03:30:00.000Z, the time you were asked to act at.]"), "lich"),
    (tin("<command-name>/compact</command-name>\n<command-args></command-args>"), "lenh"),
    (tin("<command-message>doctor</command-message>\n<command-name>/doctor</command-name>"), "lenh"),
    (tin("<local-command-stdout>Compacted</local-command-stdout>"), "he_thong"),
    ({"type": "attachment", "entrypoint": "cli", "attachment": {
        "type": "queued_command", "commandMode": "task-notification", "prompt": "x"}}, "nguon_may"),
    ({"type": "attachment", "entrypoint": "cli", "attachment": {
        "type": "queued_command", "commandMode": "prompt", "isMeta": True,
        "origin": {"kind": "peer"}, "prompt": "<agent-message from='a'>"}}, "meta"),
])
def test_bi_loai(ban_ghi, luat):
    assert loc.loc_claude(ban_ghi) == (None, luat)


def test_subagents_bi_loai():
    assert loc.loc_claude(tin(), la_phu=True) == (None, "phu_tac_tu")


@sai_co_y
def test_sai_tin_that_bi_loai():
    assert loc.loc_claude(tin())[0] is None


# ---------------------------------------------------------------- luật lọc: được giữ
@pytest.mark.parametrize("ban_ghi,mong", [
    (tin(), "sửa giúp anh phần giả"),
    (tin("<system-reminder>\nworktree\n</system-reminder>\n\n\nlàm tiếp"), "làm tiếp"),
    (tin("xem cái này <pasted_content id=\"1\">log dài của máy</pasted_content id=\"1\">"), "xem cái này"),
    (tin("<pasted_content id=\"1\">yêu cầu anh dán</pasted_content id=\"1\">"), "[dán] yêu cầu anh dán"),
    (tin("<command-message>ql</command-message>\n<command-name>/ql</command-name>\n"
         "<command-args>Duyệt PĐX-1</command-args>"), "/ql Duyệt PĐX-1"),
    (orca(KHOI + "câu hỏi giả sau khối"), "câu hỏi giả sau khối"),
    (orca("[Your MEMORY.md changed outside this chat.]\nAdded:\n\nlời giả sau khối"), None),
    (orca("[Your MEMORY.md changed outside this chat.]\n<<<\n- ghi nhớ\n>>>\n\nlời giả sau khối"), "lời giả sau khối"),
    (orca(THU_ITEM), "lời bình giả trên item"),
    (tin("Kiểm mù HẸP PR #7 của repo x", entrypoint="cli"), "Kiểm mù HẸP PR #7 của repo x"),
    (tin("kiểm mù xong chưa em", entrypoint="cli"), "kiểm mù xong chưa em"),
    (orca("# Files mentioned by the user:\n\n## a.pdf: G:/a.pdf\n\n## My request for Codex:\ntóm tắt giúp"),
     "tóm tắt giúp"),
    (orca("Your name is Thủy Còi. If SOUL.md names you differently, use Thủy Còi.\n\n## Tools\n- x\n"
          "It never changes SOUL.md or what your owner asks now.\n\n\nkiểm tra ổ C"), "kiểm tra ổ C"),
    (tin("[Conversation context carried over]\n[user] câu cũ\n[tool result] rác\n\n"
         "[End of prior conversation context. Respond to the user's message below.]\n\n\nchào em",
         entrypoint="cli"), "chào em"),
    (orca("[Your MEMORY.md changed outside this chat.]\nAdded:\n<<<\n- ghi nhớ\n>>>\nRemoved:\n<<<\n- cũ\n>>>\n\n"
          "[Your memory/ topic files changed outside this chat.]\nNew: memory/a.md, read it if relevant\n"
          "Changed: memory/b.md, read it if relevant\n\nalo em"), "alo em"),
    (tin('<channel source="plugin:telegram:telegram" user="1">\ntin telegram giả\n</channel>',
         entrypoint="cli", origin={"kind": "channel"}, isMeta=True), "tin telegram giả"),
    (tin("Thủy Còi: xem giúp anh", entrypoint="orca", origin=None), "Thủy Còi: xem giúp anh"),
    ({"type": "attachment", "entrypoint": "claude-desktop", "attachment": {
        "type": "queued_command", "commandMode": "prompt", "origin": {"kind": "human"},
        "prompt": "tin giả gõ lúc đang chạy"}}, "tin giả gõ lúc đang chạy"),
])
def test_duoc_giu(ban_ghi, mong):
    chu, _ = loc.loc_claude(ban_ghi)
    if mong is None:  # dòng không có dấu khối đóng: giữ còn hơn mất lời
        assert chu and "lời giả sau khối" in chu
    else:
        assert chu == mong


@sai_co_y
def test_sai_giu_ca_khoi_orca():
    assert "bí mật trong khối" in loc.loc_claude(orca(KHOI + "chào"))[0]


def test_codex():
    item = {"type": "UserMessage", "content": [{"type": "text", "text": "câu hỏi giả cho codex"}]}
    assert loc.loc_codex(item, {"thread_source": "user"}) == ("câu hỏi giả cho codex", None)
    assert loc.loc_codex(item, {"thread_source": "guardian_review"}) == (None, "phu_tac_tu")
    assert loc.loc_codex(item, {"originator": "codex_exec"}) == (None, "chay_ngam")


# ---------------------------------------------------------------- bỏ dấu, khớp cả từ, giờ VN
@pytest.mark.parametrize("a,b", [("Kỳ Môn Độn Giáp", "ky mon don giap"), ("KIỂM MÙ", "kiem mu"),
                                 ("Key-API, key_api!", "key api key api")])
def test_bo_dau(a, b):
    assert chung.tach_tu(a) == b
    assert chung.tach_tu(chung.unicodedata.normalize("NFD", a)) == b


@sai_co_y
def test_sai_bo_dau_giu_chu_d_ngang():
    assert chung.tach_tu("Độn") == "đon"


def test_khop_ca_tu():
    assert tra.dem_cum(chung.tach_tu("mù mịt, kiểm mù; kiểm mùa"), "kiem mu") == 1
    assert tra.dem_cum("apiary api", "api") == 1


@sai_co_y
def test_sai_khop_mot_phan_tu():
    assert tra.dem_cum("apiary", "api") == 1


@pytest.mark.parametrize("utc,vn", [("2026-12-18T16:59:59Z", "18/12/2026 23:59"),
                                    ("2026-12-18T17:00:00.123Z", "19/12/2026 00:00"),
                                    ("2026-12-31T20:00:00Z", "01/01/2027 03:00")])
def test_gio_vn_qua_nua_dem(utc, vn):
    assert tra.gio(utc) == vn


@sai_co_y
def test_sai_gio_giu_nguyen_utc():
    assert tra.gio("2026-12-18T17:00:00Z") == "18/12/2026 17:00"


@pytest.mark.parametrize("s,a,b", [("hom-qua", "2026-12-19", "2026-12-19"),
                                   ("tuan-truoc", "2026-12-07", "2026-12-13"),
                                   ("2026-12-18", "2026-12-18", "2026-12-18"),
                                   ("2026-12-01..2026-12-03", "2026-12-01", "2026-12-03")])
def test_khoang_ngay(s, a, b):
    assert tra.khoang_ngay(s, hom_nay=date(2026, 12, 20)) == (date.fromisoformat(a), date.fromisoformat(b))


def test_khoang_ngay_nguoc_bi_tu_choi():
    with pytest.raises(ValueError):
        tra.khoang_ngay("2026-12-03..2026-12-01")


# ---------------------------------------------------------------- chỉ mục, xếp hạng, quét tăng dần
def quet(db, nguon, **k):
    """Số phiên vừa quét xong (cap_nhat trả dict số liệu)."""
    return chi_muc.cap_nhat(db, nguon, **k)["phien_da_quet"]


def ghi(p, *ban_ghi):
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text("".join(json.dumps(b, ensure_ascii=False, separators=(",", ":")) + "\n"
                         for b in ban_ghi), "utf-8")


@pytest.fixture
def kho(tmp_path):
    nguon = [("claude", tmp_path / "projects", (".jsonl",))]
    goc = tmp_path / "projects" / "D--du-an"
    ghi(goc / "aaaa1111.jsonl",
        tin("kiểm mù đi", uuid="a1", timestamp="2026-12-18T16:30:00Z"),
        tin("chuyện khác", uuid="a2", timestamp="2026-12-18T17:30:00Z"))
    ghi(goc / "bbbb2222.jsonl",
        tin("Kiểm mù, rồi KIỂM MÙ lại", uuid="b1", timestamp="2026-12-10T01:00:00Z"))
    ghi(goc / "bbbb2222" / "subagents" / "agent-1.jsonl", tin("kiểm mù kiểm mù kiểm mù", uuid="s1"))
    db = chi_muc.mo_db(tmp_path / "db" / "c.db")
    chi_muc.cap_nhat(db, nguon)
    return db, nguon, goc


def test_xep_hang_theo_so_lan_nhac(kho):
    db, _, _ = kho
    ket, _ = tra.tim(db, "kiem mu")
    assert [(n, k.rsplit("/", 1)[1]) for n, _, k, _ in ket] == [(2, "bbbb2222.jsonl"), (1, "aaaa1111.jsonl")]
    assert "Kiểm mù" in ket[0][3]


@sai_co_y
def test_sai_xep_hang_theo_ngay(kho):
    ket, _ = tra.tim(kho[0], "kiểm mù")
    assert ket[0][2].endswith("aaaa1111.jsonl")


def test_theo_ngay_cat_dung_nua_dem_vn(kho):
    db, _, _ = kho
    d18 = tra.theo_ngay(db, date(2026, 12, 18), date(2026, 12, 18))
    d19 = tra.theo_ngay(db, date(2026, 12, 19), date(2026, 12, 19))
    assert [(n, cau) for _, n, _, cau in d18] == [(1, "kiểm mù đi")]
    assert [(n, cau) for _, n, _, cau in d19] == [(1, "chuyện khác")]


def test_quet_tang_dan(kho):
    db, nguon, goc = kho
    assert quet(db, nguon) == 0
    with open(goc / "aaaa1111.jsonl", "a", encoding="utf-8") as f:
        f.write(json.dumps(tin("thêm câu mới", uuid="a3"), ensure_ascii=False, separators=(",", ":")) + "\n")
        f.write('{"type":"user","dòng đang ghi dở')
    assert quet(db, nguon) == 1
    assert chi_muc.thong_ke(db)["so_tin_anh"] == 4
    assert tra.tim(db, "cau moi")[0]


@sai_co_y
def test_sai_quet_lai_het_moi_lan(kho):
    db, nguon, _ = kho
    assert quet(db, nguon) > 0


def test_tep_mat_khoi_may_van_con_trong_chi_muc(kho):
    db, nguon, goc = kho
    (goc / "bbbb2222.jsonl").unlink()
    chi_muc.cap_nhat(db, nguon)
    assert len(tra.tim(db, "kiểm mù")[0]) == 2


def test_phien_re_nhanh_khong_dem_lai_nhung_go_hai_lan_thi_giu_ca_hai(tmp_path):
    goc = tmp_path / "p" / "x"
    xep = {"type": "attachment", "entrypoint": "claude-desktop", "uuid": "q1",
           "timestamp": "2026-12-18T03:00:00Z", "attachment": {
               "type": "queued_command", "commandMode": "prompt", "origin": {"kind": "human"},
               "prompt": "làm đi"}}
    lan_hai = tin("làm đi", uuid="u10", timestamp="2026-12-18T03:01:00Z")
    ghi(goc / "goc.jsonl", xep, lan_hai)
    db = chi_muc.mo_db(tmp_path / "c.db")
    nguon = [("claude", tmp_path / "p", (".jsonl",))]
    chi_muc.cap_nhat(db, nguon)
    assert chi_muc.thong_ke(db)["so_tin_anh"] == 2
    ghi(goc / "nhanh.jsonl", lan_hai)
    chi_muc.cap_nhat(db, nguon)
    assert chi_muc.thong_ke(db)["so_tin_anh"] == 2
    assert db.execute("SELECT COUNT(*) FROM phien").fetchone()[0] == 1  # phiên rỗng không ghi


def test_lich_orca_bi_bo(tmp_path):
    ghi(tmp_path / "p" / "x" / "s.jsonl", orca("Dịch bổ sung gói tiếng Việt khi có bản mới."))
    db = chi_muc.mo_db(tmp_path / "c.db")
    chi_muc.cap_nhat(db, [("claude", tmp_path / "p", (".jsonl",))],
                     lich=["Dịch bổ sung gói tiếng Việt khi có bản mới."])
    assert chi_muc.thong_ke(db)["so_tin_anh"] == 0


def test_chi_muc_codex(tmp_path):
    ghi(tmp_path / "s" / "2026" / "rollout-1.jsonl",
        {"type": "session_meta", "timestamp": "2026-12-18T03:00:00Z",
         "payload": {"id": "cx-1", "cwd": "D:\\x", "thread_source": "user"}},
        {"type": "event_msg", "timestamp": "2026-12-18T03:00:01Z", "payload": {
            "type": "item_completed",
            "item": {"type": "UserMessage", "id": "i1", "content": [{"type": "text", "text": "bật dot"}]}}})
    db = chi_muc.mo_db(tmp_path / "c.db")
    chi_muc.cap_nhat(db, [("codex", tmp_path / "s", (".jsonl",))])
    assert tra.thong_tin(db, "codex/2026/rollout-1.jsonl")[:2] == ("cx-1", "D:\\x")


def test_tep_codex_nen_zst_va_tep_hong(tmp_path):
    zstd = pytest.importorskip("compression.zstd")  # Python >= 3.14
    dong = [{"type": "session_meta", "payload": {"id": "cx-z", "thread_source": "user"}},
            {"type": "event_msg", "payload": {"type": "item_completed", "item": {
                "type": "UserMessage", "id": "i1", "content": [{"type": "text", "text": "tin nén giả"}]}}}]
    (tmp_path / "s").mkdir()
    du_lieu = "".join(json.dumps(d, ensure_ascii=False) + "\n" for d in dong).encode()
    (tmp_path / "s" / "tot.jsonl.zst").write_bytes(zstd.compress(du_lieu))
    (tmp_path / "s" / "hong.jsonl.zst").write_bytes(b"khong phai zstd")
    db = chi_muc.mo_db(tmp_path / "c.db")
    bao = []
    chi_muc.cap_nhat(db, [("codex", tmp_path / "s", (".jsonl.zst",))], bao=bao.append)
    assert [k for _, _, k, _ in tra.tim(db, "tin nen")[0]] == ["codex/tot.jsonl.zst"]
    assert any("hong.jsonl.zst" in x for x in bao)


# ---------------------------------------------------------------- ca từ lượt phản biện
MO_API = "[Phiên mới] Trước khi trả lời, đọc file BAN_GIAO.md.\n\nCâu của tôi:\ncâu giả đầu phiên"
SOUL = ("[Your SOUL.md was updated; this replaces your earlier standing instructions.]\n\n# Bot\n\n"
        "Vai giả.\n\n## Never\n\n- Change anything until my owner says.")
FIRST = ("[Orca: you are in your first run until your owner's first message here.]\n\n## First run\n\n"
         "- Keep it short.\n- Don't ask how to check in or what is off-limits.")
RULES = ("[Orca rules update: your name and the Tools below replace the ones.]\n\n"
         "Your name is Thủy Còi. If SOUL.md names you differently, use it.\n\n## Tools\n\n- orca worktree\n"
         "- It never changes SOUL.md or what your owner asks now.")


def api_cli(chu, cwd="D:\\du-an"):
    return tin(chu, entrypoint="sdk-cli", origin=None, cwd=cwd)


def test_phien_api_cli_giu_loi_anh(tmp_path):
    ghi(tmp_path / "p" / "x" / "s.jsonl", api_cli(MO_API),
        dict(api_cli("câu giả tiếp theo"), uuid="u2"),
        dict(api_cli("Nhiệm vụ hệ thống (không phải câu hỏi của người dùng): ghi"), uuid="u3"))
    ghi(tmp_path / "p" / "y" / "t.jsonl", dict(api_cli(MO_API, "D:\\a\\ket-qua-thu\\k"), uuid="v1"))
    ghi(tmp_path / "p" / "z" / "m.jsonl", dict(api_cli("câu máy của script"), uuid="w1"))
    db = chi_muc.mo_db(tmp_path / "c.db")
    chi_muc.cap_nhat(db, [("claude", tmp_path / "p", (".jsonl",))])
    assert sorted(g for g, in db.execute("SELECT goc FROM tin")) == ["câu giả tiếp theo", "câu giả đầu phiên"]


@sai_co_y
def test_sai_giu_ca_sdk_cli_cua_script():
    assert loc.loc_claude(api_cli("câu máy của script"))[0]


@pytest.mark.parametrize("chu,mong", [
    (SOUL + "\n\nđồng ý, áp dụng", "đồng ý, áp dụng"),
    (SOUL + "\n\nđoạn một\n\nđoạn hai", "đoạn một\n\nđoạn hai"),
    (FIRST + "\n\nem chịu trách nhiệm các dự án", "em chịu trách nhiệm các dự án"),
    (RULES + "\n\n" + KHOI + "kiểm tra ổ C", "kiểm tra ổ C"),
    (RULES + "\n\nkiểm tra ổ C", "kiểm tra ổ C"),
    (RULES + "\n" + SOUL + "\n\n" + KHOI + "kiểm tra ổ C", "kiểm tra ổ C"),
])
def test_than_tran_khong_nuot_loi_anh(chu, mong):
    assert loc.loc_claude(orca(chu)) == (mong, None)


@pytest.mark.parametrize("chu,luat", [
    (SOUL, "he_thong"),
    (FIRST + "\nOrca: you were just created. Start your first-run setup.", "he_thong"),
    (RULES, "he_thong"),
    (RULES + "\n\nLàm đúng theo hướng dẫn trong tệp automations/a.md.", "lich"),
])
def test_than_tran_khong_lot(chu, luat):
    assert loc.loc_claude(orca(chu)) == (None, luat)


@sai_co_y
def test_sai_de_lot_luat_bot():
    assert "orca worktree" in loc.loc_claude(orca(RULES + "\n\nchào"))[0]


def test_tu_kiem_dem_tin_nghi_lot(tmp_path):
    db = chi_muc.mo_db(tmp_path / "c.db")
    assert chi_muc.thong_ke(db)["nghi_lot"] == 0
    db.execute("INSERT INTO tin(uuid,khoa,ts,goc,kd) VALUES('a','k','t','Your name is X','x')")
    assert chi_muc.thong_ke(db)["nghi_lot"] == 1


def test_tep_mat_tren_may_doc_lai_tu_drive(tmp_path):
    drive = tmp_path / "hoi-thoai"
    ghi(drive / "claude" / "x" / "cu.jsonl", tin("câu giả còn trên drive"))
    db = chi_muc.mo_db(tmp_path / "c.db")
    nguon = [("claude", tmp_path / "may", (".jsonl",))]
    assert quet(db, nguon, du_phong=drive) == 1
    assert quet(db, nguon, du_phong=drive) == 0
    db.execute("UPDATE tep SET luat=0")
    assert quet(db, nguon, du_phong=drive) == 1
    assert chi_muc.thong_ke(db)["so_tin_anh"] == 1


# ---------------------------------------------------------------- chạy đầu-cuối
def test_dau_cuoi(tmp_path, monkeypatch, capsys):
    spec = importlib.util.spec_from_file_location("dong_bo", THU_MUC / "dong-bo.py")
    dong_bo = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(dong_bo)
    monkeypatch.setenv("HOME", str(tmp_path))
    monkeypatch.setenv("USERPROFILE", str(tmp_path))
    monkeypatch.setenv("BO_NHO_DRIVE", str(tmp_path / "drive" / "bo-nho"))
    monkeypatch.setenv("BO_NHO_LAM_VIEC", str(tmp_path / "lv"))
    monkeypatch.setattr(dong_bo.shutil, "which", lambda _: None)
    (tmp_path / "drive").mkdir()
    ghi(tmp_path / ".claude" / "projects" / "D--x" / "cccc3333.jsonl", tin("Kỳ Môn tra thử"))
    os.utime(tmp_path / ".claude" / "projects" / "D--x" / "cccc3333.jsonl", ns=(T0, T0))  # đã ngừng ghi
    assert dong_bo.main([]) == 0
    assert dong_bo.main(["--kiem"]) == 0
    assert len(list((tmp_path / "drive" / "bo-nho" / "goi").glob("*.tar.*"))) == 1
    assert not (tmp_path / "drive" / "bo-nho" / "chi-muc").exists()  # chỉ mục không lên Drive nữa
    capsys.readouterr()
    assert tra.main(["--tu", "ky mon"]) == 0
    assert "cccc3333" in capsys.readouterr().out
    assert tra.main(["--mo", "cccc"]) == 0
    ra = capsys.readouterr().out
    assert "Kỳ Môn tra thử" in ra and "--khoi-phuc claude/D--x/cccc3333.jsonl" in ra
    assert tra.main(["--ngay", "2026-12-18"]) == 0
    assert tra.main(["--ngay", "bua"]) == 2
    giu = dong_bo.khoa_mot_ban(tmp_path / "lv" / "dong-bo.khoa")
    assert giu and dong_bo.main(["--chi-muc"]) == 3
    giu.close()


# ================================================================ sửa sau kiểm mù (vòng 1)
def dat(p, du_lieu, mtime=None):
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_bytes(du_lieu)
    if mtime is not None:
        os.utime(p, ns=(mtime, mtime))


T0 = 1_766_000_000 * 10**9


# ================================================================ [NẶNG 5] [VỪA 4] lọc mọi nguồn
def orca_that(chu):
    """Đúng dạng bản ghi Orca thật: không có trường nào tách lời anh với lời bot."""
    return orca(chu, promptSource="sdk", rowSource="local", userType="external")


SAU_MAU = [  # 6 tin theo dạng đầu tin đã lọt, nội dung tự đặt
    "Thủy Còi quyết theo quyền anh Dũng giao: việc mẫu A đi tiếp (đã qua 3/3 phép kiểm mẫu).",
    "Thủy Còi quyết theo quyền anh Dũng giao: chọn phương án mẫu X.",
    "Thủy Còi (mốc mẫu 00:00 01/01, quyền anh Dũng giao): chỉ số mẫu 10%, mục tiêu 20%.",
    "Thủy Còi (mốc mẫu 00:00 01/01, quyền anh Dũng giao): tài nguyên mẫu đủ, xếp hàng.",
    "Thủy Còi (mốc mẫu 00:00 01/01, quyền anh Dũng giao): dự án mẫu, chờ cổng kiểm.",
    "Google setup started by your owner (from add-connector). Run `orca bot google-setup show`.",
]


@pytest.mark.parametrize("chu", SAU_MAU)
@pytest.mark.parametrize("noi", ["orca", "cli", "claude-desktop-co-nguon-human"])
def test_sau_tin_lot_bi_loai_moi_nguon(chu, noi):
    if noi == "orca":
        o = orca_that(chu)
    elif noi == "cli":
        o = tin(chu, entrypoint="cli")
    else:
        o = tin(chu, origin={"kind": "human"})
    assert loc.loc_claude(o)[0] is None


@pytest.mark.parametrize("o,mong", [
    (orca_that("Thủy Còi: xem giúp anh"), "Thủy Còi: xem giúp anh"),
    (orca_that("Thủy Còi quyết đi em, anh duyệt"), "Thủy Còi quyết đi em, anh duyệt"),
    (orca_that("Thủy Còi ơi, kiểm hạn mức giúp anh"), "Thủy Còi ơi, kiểm hạn mức giúp anh"),
    (orca_that("hôm qua Thủy Còi quyết theo quyền anh Dũng giao là đúng"),
     "hôm qua Thủy Còi quyết theo quyền anh Dũng giao là đúng"),
    (orca_that("Google setup xong chưa em"), "Google setup xong chưa em"),
    (tin("Thủy Còi ơi xem giúp anh", entrypoint="cli"), "Thủy Còi ơi xem giúp anh"),
    (tin("Một cộng một bằng mấy?", entrypoint="cli"), "Một cộng một bằng mấy?"),
    (tin("anh hỏi plugin phien-cache, tin [phien-cache] giữa dòng"), "anh hỏi plugin phien-cache, tin [phien-cache] giữa dòng"),
])
def test_doi_chung_loi_anh_duoc_giu(o, mong):
    assert loc.loc_claude(o) == (mong, None)


THU_TAC_TU = ("[Agent mail. Status never wakes: put where your work stands on your item.]\n"
              "Subject: báo cáo giả\n\nthân thư trần của tác tử, Kỳ Môn giả\n")


@pytest.mark.parametrize("chu,mong", [
    (THU_TAC_TU, None),
    (THU_TAC_TU + "─" * 60, None),
    (THU_TAC_TU + "─" * 60 + "\n\nlời anh sau thư", "lời anh sau thư"),
    ("[Agent mail. Status never wakes.]\n ──── From: TERM_1 (term_1) ────\nSubject: x\n\nthân thư\n" + "─" * 60,
     None),
    ('<pasted_content id="1">[phien-cache] Tin tự động, không phải lời anh Dũng.</pasted_content id="1">', None),
    ('<pasted_content id="1">' + THU_TAC_TU + '</pasted_content id="1">', None),
    ('<pasted_content id="1"><system-reminder>x</system-reminder>\nYou are a worker started by Orca</pasted_content id="1">',
     None),
    ('<pasted_content id="1">bản kế hoạch anh dán</pasted_content id="1">', "[dán] bản kế hoạch anh dán"),
])
def test_thu_tac_tu_va_lop_dan(chu, mong):
    for o in (orca_that(chu), tin(chu, entrypoint="cli")):
        assert loc.loc_claude(o)[0] == mong


def test_cau_thu_chi_loai_trong_thu_muc_thu():
    cau = "Một cộng một bằng mấy?"
    assert loc.loc_claude(tin(cau, entrypoint="cli", cwd="C:\\Users\\x\\AppData\\Local\\Temp\\t")) == (None, "phien_thu")
    assert loc.loc_claude(tin(cau, entrypoint="cli", cwd="D:\\ky-mon-don-giap")) == (cau, None)


@sai_co_y
def test_sai_luat_moi_nguon_de_lot_orca():
    assert loc.loc_claude(orca_that(SAU_MAU[2]))[0] is not None


def test_bang_chung_nguoi():
    assert loc.bang_chung_nguoi(tin())
    assert loc.bang_chung_nguoi(tin(origin={"kind": "channel"}, entrypoint="cli"))
    assert not loc.bang_chung_nguoi(orca_that("x"))
    assert not loc.bang_chung_nguoi(tin(entrypoint="cli"))


def test_tu_kiem_bat_dau_may_moi(tmp_path):
    db = chi_muc.mo_db(tmp_path / "c.db")
    for i, g in enumerate(["[Agent mail. x]", "Subject: y", "[dán] [phien-cache] z", SAU_MAU[2],
                           "Google setup started by your owner", "lời anh thật"]):
        db.execute("INSERT INTO tin(uuid,khoa,ts,goc,kd) VALUES(?,?,?,?,?)", (str(i), "k", "t", g, chung.tach_tu(g)))
    assert chi_muc.thong_ke(db)["nghi_lot"] == 5
    assert chi_muc.thong_ke(db, lich=["lời anh thật"])["nghi_lot"] == 6


# ================================================================ chỉ mục
def test_loc_byte_chiu_khoang_trang_json(tmp_path):
    p = tmp_path / "p" / "x" / "s.jsonl"
    p.parent.mkdir(parents=True)
    p.write_text(json.dumps(tin("câu dạng có khoảng trắng", uuid="k1"), ensure_ascii=False) + "\n"
                 + json.dumps(tin("câu dạng gọn", uuid="k2"), ensure_ascii=False, separators=(",", ":")) + "\n",
                 "utf-8")
    db = chi_muc.mo_db(tmp_path / "c.db")
    chi_muc.cap_nhat(db, [("claude", tmp_path / "p", (".jsonl",))])
    assert sorted(g for g, in db.execute("SELECT goc FROM tin")) == ["câu dạng có khoảng trắng", "câu dạng gọn"]


def _codex(*dang):
    meta = {"type": "session_meta", "timestamp": "2026-12-18T03:00:00Z",
            "payload": {"id": "cx", "thread_source": "user"}}
    su_kien = {"type": "event_msg", "timestamp": "2026-12-18T03:00:01Z",
               "payload": {"type": "user_message", "message": "câu codex giả"}}
    muc = {"type": "event_msg", "timestamp": "2026-12-18T03:00:01Z", "payload": {
        "type": "item_completed", "item": {"type": "UserMessage", "id": "i1",
                                           "content": [{"type": "text", "text": "câu codex giả"}]}}}
    return [meta, BAT_DAU_LUOT] + [{"su_kien": su_kien, "muc": muc}[d] for d in dang] + [HET_LUOT]


BAT_DAU_LUOT = {"type": "event_msg", "timestamp": "2026-12-18T03:00:00.500Z",
                "payload": {"type": "task_started", "turn_id": "t1"}}
HET_LUOT = {"type": "event_msg", "timestamp": "2026-12-18T03:00:01Z", "payload": {"type": "task_complete", "turn_id": "t1"}}


@pytest.mark.parametrize("dang,so", [(("muc",), 1), (("su_kien",), 1), (("su_kien", "muc"), 1), ((), 0)])
def test_codex_hai_dang_khong_dem_doi(tmp_path, dang, so):
    ghi(tmp_path / "s" / "r.jsonl", *_codex(*dang))
    db = chi_muc.mo_db(tmp_path / "c.db")
    chi_muc.cap_nhat(db, [("codex", tmp_path / "s", (".jsonl",))])
    assert chi_muc.thong_ke(db)["so_tin_anh"] == so


@sai_co_y
def test_sai_codex_dem_ca_hai_dang(tmp_path):
    ghi(tmp_path / "s" / "r.jsonl", *_codex("su_kien", "muc"))
    db = chi_muc.mo_db(tmp_path / "c.db")
    chi_muc.cap_nhat(db, [("codex", tmp_path / "s", (".jsonl",))])
    assert chi_muc.thong_ke(db)["so_tin_anh"] == 2


# ---- [VỪA 1] nguồn bị cắt, mất nguồn, nối vào bản dự phòng, dựng lại DB trống
def _ban_cu(p, dich):
    dich.parent.mkdir(parents=True, exist_ok=True)
    dich.write_bytes(p.read_bytes())


def test_chi_muc_hop_cac_ban_luu(tmp_path):
    may, drive = tmp_path / "may", tmp_path / "drive"
    nguon = [("claude", may, (".jsonl",))]
    p = may / "x" / "s.jsonl"
    ghi(p, tin("câu một giả", uuid="m1"), tin("câu hai giả", uuid="m2", timestamp="2026-12-18T04:00:00Z"))
    _ban_cu(p, drive / "claude" / "x" / "s.jsonl")  # bản trên Drive của thiết kế trước (hoi-thoai)
    db = chi_muc.mo_db(tmp_path / "c.db")
    chi_muc.cap_nhat(db, nguon, du_phong=drive)
    ghi(p, tin("câu một giả", uuid="m1"))  # nguồn bị cắt còn một tin
    os.utime(p, ns=(T0, T0))
    chi_muc.cap_nhat(db, nguon, du_phong=drive)  # trước khi chép: bản Drive dài hơn vẫn được đọc
    assert chi_muc.thong_ke(db)["so_tin_anh"] == 2
    _ban_cu(p, drive / "claude" / "x" / "s.jsonl.v-0123abcd")  # bản ngắn lưu thêm thành .v-*
    assert len(list((drive / "claude" / "x").glob("s.jsonl.v-*"))) == 1
    chi_muc.cap_nhat(db, nguon, du_phong=drive)
    assert chi_muc.thong_ke(db)["so_tin_anh"] == 2
    p.unlink()  # mất nguồn
    chi_muc.cap_nhat(db, nguon, du_phong=drive)
    assert chi_muc.thong_ke(db)["so_tin_anh"] == 2 and tra.tim(db, "cau hai")[0]
    with open(drive / "claude" / "x" / "s.jsonl", "a", encoding="utf-8") as f:  # Drive bị sửa tay: đọc lại
        f.write(json.dumps(tin("câu ba giả", uuid="m3"), ensure_ascii=False) + "\n")
    assert quet(db, nguon, du_phong=drive) == 1
    assert chi_muc.thong_ke(db)["so_tin_anh"] == 3
    assert quet(db, nguon, du_phong=drive) == 0
    moi = chi_muc.mo_db(tmp_path / "moi.db")  # dựng lại từ Drive: đủ, không đếm đôi
    chi_muc.cap_nhat(moi, nguon, du_phong=drive)
    assert chi_muc.thong_ke(moi)["so_tin_anh"] == 3
    assert moi.execute("SELECT COUNT(*) FROM phien").fetchone()[0] == 1


@sai_co_y
def test_sai_chi_muc_chi_doc_ban_chinh(tmp_path):
    may, drive = tmp_path / "may", tmp_path / "drive"
    ghi(drive / "claude" / "x" / "s.jsonl", tin("câu ngắn", uuid="m1"))
    ghi(drive / "claude" / "x" / "s.jsonl.cu-abc", tin("câu ngắn", uuid="m1"), tin("câu bị cắt", uuid="m2"))
    db = chi_muc.mo_db(tmp_path / "c.db")
    chi_muc.cap_nhat(db, [("claude", may, (".jsonl",))], du_phong=drive)
    assert chi_muc.thong_ke(db)["so_tin_anh"] == 1


@sai_co_y
def test_sai_chi_muc_chi_doc_ban_chinh_v(tmp_path):
    may, drive = tmp_path / "may", tmp_path / "drive"
    ghi(drive / "claude" / "x" / "s.jsonl", tin("câu ngắn", uuid="m1"))
    ghi(drive / "claude" / "x" / "s.jsonl.v-0123abcd", tin("câu ngắn", uuid="m1"), tin("câu sau", uuid="m2"))
    db = chi_muc.mo_db(tmp_path / "c.db")
    chi_muc.cap_nhat(db, [("claude", may, (".jsonl",))], du_phong=drive)
    assert chi_muc.thong_ke(db)["so_tin_anh"] == 1


# ---- [VỪA 2] lịch biết muộn, lịch không đổi, người gõ trùng câu
def test_lich_biet_muon(tmp_path):
    cau = "Dịch bổ sung gói tiếng Việt khi có bản mới."
    ghi(tmp_path / "p" / "x" / "s.jsonl", orca_that(cau))
    nguon = [("claude", tmp_path / "p", (".jsonl",))]
    db = chi_muc.mo_db(tmp_path / "c.db")
    chi_muc.cap_nhat(db, nguon)  # lần đầu chưa biết lịch
    assert chi_muc.thong_ke(db)["so_tin_anh"] == 1 and tra.tim(db, "goi tieng viet")[0]
    kq = chi_muc.cap_nhat(db, nguon, lich=[cau])
    assert kq["phien_da_quet"] == 0 and kq["bo_lich"] == 1
    assert chi_muc.thong_ke(db, [cau]) == dict(chi_muc.thong_ke(db, [cau]), so_tin_anh=0, nghi_lot=0)
    assert tra.tim(db, "goi tieng viet")[0] == []  # FTS cũng hết
    assert chi_muc.cap_nhat(db, nguon, lich=[cau])["bo_lich"] == 0  # lịch không đổi


def test_lich_khong_loai_tin_co_bang_chung_nguoi(tmp_path):
    cau = "Kiểm dự án hằng ngày."
    ghi(tmp_path / "p" / "x" / "s.jsonl", tin(cau, uuid="d1"), dict(orca_that(cau), uuid="o1"))
    db = chi_muc.mo_db(tmp_path / "c.db")
    chi_muc.cap_nhat(db, [("claude", tmp_path / "p", (".jsonl",))], lich=[cau])
    assert [u for u, in db.execute("SELECT uuid FROM tin")] == ["d1"]


# ---- [VỪA 5] tệp bị khóa, lỗi duyệt thư mục, thư mục chưa tạo
def test_tep_bi_khoa_khong_tinh_la_da_quet(kho, monkeypatch):
    db, nguon, goc = kho
    with open(goc / "aaaa1111.jsonl", "a", encoding="utf-8") as f:
        f.write(json.dumps(tin("câu sau khi khóa", uuid="a9"), ensure_ascii=False) + "\n")
    that = chi_muc.doc_claude

    def khoa(p, *a):
        if str(p).endswith("aaaa1111.jsonl"):
            raise PermissionError(13, "tệp đang bị khóa giả")
        return that(p, *a)

    monkeypatch.setattr(chi_muc, "doc_claude", khoa)
    kq = chi_muc.cap_nhat(db, nguon)
    assert kq["phien_can_quet"] == 1 and kq["phien_da_quet"] == 0 and len(kq["loi_doc"]) == 1
    monkeypatch.undo()
    assert quet(db, nguon) == 1 and tra.tim(db, "cau sau khi khoa")[0]


def test_loi_duyet_thu_muc_duoc_bao(tmp_path, monkeypatch):
    (tmp_path / "p").mkdir()
    that = os.walk

    def walk(g, onerror=None, **k):
        onerror(PermissionError(13, "Access is denied", str(tmp_path / "p" / "khoa")))
        yield from that(g, **k)

    monkeypatch.setattr(chi_muc.os, "walk", walk)
    loi = []
    chi_muc.liet_ke([("claude", tmp_path / "p", (".jsonl",)), ("codex", tmp_path / "chua-tao", (".jsonl",))],
                    loi=loi)
    assert len(loi) == 1 and "Access is denied" in loi[0]  # thư mục chưa tạo không phải lỗi


# ---- [NHẸ] giờ kết thúc khi dòng cuối đang ghi dở
DO = '{"type":"user","timestamp":"2026-12-18T05:00:00.000Z","message":{"content":"dở'


def test_gio_ket_thuc_bo_dong_do(tmp_path):
    p = tmp_path / "s.jsonl"
    ghi(p, tin("a", timestamp="2026-12-18T03:00:00Z"), tin("b", uuid="u2", timestamp="2026-12-18T04:00:00Z"))
    with open(p, "a", encoding="utf-8") as f:
        f.write(DO)
    _, _, dau, ket, _ = chi_muc.doc_claude(p)
    assert (dau[11:13], ket[11:13]) == ("03", "04")
    with open(p, "a", encoding="utf-8") as f:
        f.write('"}}\n')  # dòng hoàn tất
    assert chi_muc.doc_claude(p)[3][11:13] == "05"
    c = tmp_path / "r.jsonl"
    ghi(c, *_codex("muc"))
    with open(c, "a", encoding="utf-8") as f:
        f.write('{"type":"event_msg","timestamp":"2026-12-18T09:00:00Z","payload":{"ty')
    assert chi_muc.doc_codex(c)[3] == "2026-12-18T03:00:01.000000Z"


@sai_co_y
def test_sai_gio_ket_thuc_lay_dong_do(tmp_path):
    p = tmp_path / "s.jsonl"
    ghi(p, tin("a", timestamp="2026-12-18T03:00:00Z"))
    with open(p, "a", encoding="utf-8") as f:
        f.write(DO)
    assert chi_muc.doc_claude(p)[3][11:13] == "05"


# ---- đầu-cuối: mã ra khi còn lỗi
def _dong_bo(tmp_path, monkeypatch):
    spec = importlib.util.spec_from_file_location("dong_bo2", THU_MUC / "dong-bo.py")
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    for bien in ("HOME", "USERPROFILE"):
        monkeypatch.setenv(bien, str(tmp_path))
    monkeypatch.setenv("BO_NHO_DRIVE", str(tmp_path / "drive" / "bo-nho"))
    monkeypatch.setenv("BO_NHO_LAM_VIEC", str(tmp_path / "lv"))
    monkeypatch.setattr(m.shutil, "which", lambda _: None)
    (tmp_path / "drive").mkdir(exist_ok=True)
    return m


def test_dong_bo_tra_1_khi_con_loi_doc(tmp_path, monkeypatch):
    m = _dong_bo(tmp_path, monkeypatch)
    ghi(tmp_path / ".claude" / "projects" / "D--x" / "s.jsonl", tin("câu giả"))
    monkeypatch.setattr(chi_muc, "doc_claude", lambda *a: (_ for _ in ()).throw(PermissionError(13, "khóa giả")))
    assert m.main(["--chi-muc"]) == 1
    trang_thai = json.loads((tmp_path / "lv" / "trang-thai.json").read_text("utf-8"))
    assert trang_thai["loi_doc"] == 1


# ================================================================ sửa sau phản biện Opus
# ---- hồi quy: «[Agent mail]» đứng trước thư ORCA:ITEMS vẫn giữ lời anh trên Item
@pytest.mark.parametrize("sau,mong", [("", "lời bình giả trên item"),
                                      ("\n\nlời anh sau thư", "lời bình giả trên item\n\nlời anh sau thư")])
def test_agent_mail_truoc_thu_item_giu_loi_binh(sau, mong):
    assert loc.loc_claude(orca_that("[Agent mail. Status never wakes.]\n" + THU_ITEM + sau)) == (mong, None)


@sai_co_y
def test_sai_agent_mail_nuot_thu_item():
    assert loc.loc_claude(orca_that("[Agent mail. Status never wakes.]\n" + THU_ITEM))[0] is None


# ---- chỉ mục: Drive vắng / duyệt lỗi một lượt không làm rơi tin của bản lịch sử
def test_drive_vang_mot_luot_khong_mat_tin(tmp_path):
    may, drive = tmp_path / "may", tmp_path / "drive"
    nguon = [("claude", may, (".jsonl",))]
    ghi(may / "x" / "s.jsonl", tin("câu mới", uuid="m2"))
    ghi(drive / "claude" / "x" / "s.jsonl.cu-abc", tin("câu chỉ còn ở bản cũ", uuid="m1"))
    db = chi_muc.mo_db(tmp_path / "c.db")
    chi_muc.cap_nhat(db, nguon, du_phong=drive)
    assert chi_muc.thong_ke(db)["so_tin_anh"] == 2
    with open(may / "x" / "s.jsonl", "a", encoding="utf-8") as f:
        f.write(json.dumps(tin("câu thêm", uuid="m3"), ensure_ascii=False) + "\n")
    (drive / "claude").rename(drive / "tam-vang")  # Drive tạm vắng
    kq = chi_muc.cap_nhat(db, nguon, du_phong=drive)  # chỉ thêm: tin mới vào, tin bản cũ không rơi
    assert kq["phien_da_quet"] == 1 and kq["ban_vang"] and not kq["loi_doc"]
    assert chi_muc.thong_ke(db)["so_tin_anh"] == 3 and tra.tim(db, "chi con o ban cu")[0]
    (drive / "tam-vang").rename(drive / "claude")
    assert quet(db, nguon, du_phong=drive) == 0 and chi_muc.thong_ke(db)["so_tin_anh"] == 3
    assert db.execute("SELECT COUNT(*) FROM phien").fetchone()[0] == 1


# ---- Codex trộn hai dạng trong một tệp
def test_codex_tron_hai_dang(tmp_path):
    dong = _codex("su_kien", "muc")
    cu_rieng = {"type": "event_msg", "timestamp": "2026-12-17T03:00:00Z",
                "payload": {"type": "user_message", "message": "câu trước khi nâng cấp"}}
    ghi(tmp_path / "s" / "r.jsonl", dong[0], cu_rieng, *dong[1:])
    db = chi_muc.mo_db(tmp_path / "c.db")
    chi_muc.cap_nhat(db, [("codex", tmp_path / "s", (".jsonl",))])
    assert sorted(g for g, in db.execute("SELECT goc FROM tin")) == ["câu codex giả", "câu trước khi nâng cấp"]


# ---- ca cố ý sai cho các nhóm phép thử còn thiếu


@sai_co_y
def test_sai_lich_biet_muon_van_tim_thay(tmp_path):
    cau = "Dịch bổ sung gói tiếng Việt khi có bản mới."
    ghi(tmp_path / "p" / "x" / "s.jsonl", orca_that(cau))
    nguon = [("claude", tmp_path / "p", (".jsonl",))]
    db = chi_muc.mo_db(tmp_path / "c.db")
    chi_muc.cap_nhat(db, nguon)
    chi_muc.cap_nhat(db, nguon, lich=[cau])
    assert tra.tim(db, "goi tieng viet")[0]


@sai_co_y
def test_sai_tep_khoa_tinh_la_da_quet(kho, monkeypatch):
    db, nguon, goc = kho
    with open(goc / "aaaa1111.jsonl", "a", encoding="utf-8") as f:
        f.write("{}\n")
    monkeypatch.setattr(chi_muc, "doc_claude", lambda *a: (_ for _ in ()).throw(PermissionError(13, "khóa")))
    assert quet(db, nguon) == 1


@sai_co_y
def test_sai_loi_duyet_bi_nuot(tmp_path, monkeypatch):
    (tmp_path / "p").mkdir()
    that = os.walk

    def walk(g, onerror=None, **k):
        onerror(PermissionError(13, "Access is denied", "x"))
        yield from that(g, **k)

    monkeypatch.setattr(chi_muc.os, "walk", walk)
    loi = []
    chi_muc.liet_ke([("claude", tmp_path / "p", (".jsonl",))], loi=loi)
    assert loi == []


@sai_co_y
def test_sai_loc_byte_bo_dang_co_khoang_trang(tmp_path):
    p = tmp_path / "p" / "x" / "s.jsonl"
    p.parent.mkdir(parents=True)
    p.write_text(json.dumps(tin("câu có khoảng trắng"), ensure_ascii=False) + "\n", "utf-8")
    db = chi_muc.mo_db(tmp_path / "c.db")
    chi_muc.cap_nhat(db, [("claude", tmp_path / "p", (".jsonl",))])
    assert chi_muc.thong_ke(db)["so_tin_anh"] == 0


# ================================================================ sửa lần 2 (xác nhận hẹp Codex)
def uuids(db):
    return sorted(u for u, in db.execute("SELECT uuid FROM tin"))


# ---- [VỪA] chỉ mục gộp mọi bản theo định danh, không theo độ dài tệp
@pytest.mark.parametrize("moi", [
    [("câu mới cùng cỡ", "n1")],  # cùng cỡ với bản cũ
    [("câu mới dài hơn nhiều so với bản cũ", "n1"), ("thêm một câu", "n2")],  # dài hơn
])
def test_chi_muc_ghi_lai_nguon_khong_mat_tin_drive(tmp_path, moi):
    may, drive = tmp_path / "may", tmp_path / "drive"
    nguon = [("claude", may, (".jsonl",))]
    p = may / "x" / "s.jsonl"
    ghi(p, tin("câu cũ giả", uuid="c1"))
    ghi(drive / "claude" / "x" / "s.jsonl", tin("câu cũ giả", uuid="c1"))  # cả hai phía có tin cũ
    db = chi_muc.mo_db(tmp_path / "c.db")
    chi_muc.cap_nhat(db, nguon, du_phong=drive)
    ghi(p, *[tin(c, uuid=u) for c, u in moi])  # nguồn bị ghi lại bằng UUID khác, CHƯA chép lên Drive
    os.utime(p, ns=(T0, T0))
    assert quet(db, nguon, du_phong=drive) == 1  # chỉ cập nhật chỉ mục
    assert uuids(db) == sorted(["c1"] + [u for _, u in moi]) and tra.tim(db, "cau cu gia")[0]
    assert quet(db, nguon, du_phong=drive) == 0
    assert uuids(db) == sorted(["c1"] + [u for _, u in moi])


@sai_co_y
def test_sai_chi_muc_bo_ban_drive_khi_may_dai_hon(tmp_path):
    may, drive = tmp_path / "may", tmp_path / "drive"
    nguon = [("claude", may, (".jsonl",))]
    p = may / "x" / "s.jsonl"
    ghi(p, tin("câu cũ giả", uuid="c1"))
    ghi(drive / "claude" / "x" / "s.jsonl", tin("câu cũ giả", uuid="c1"))
    db = chi_muc.mo_db(tmp_path / "c.db")
    chi_muc.cap_nhat(db, nguon, du_phong=drive)
    ghi(p, tin("câu mới dài hơn nhiều so với bản cũ", uuid="n1"))
    chi_muc.cap_nhat(db, nguon, du_phong=drive)
    assert "c1" not in uuids(db)  # mong (sai) tin cũ bị rơi


def test_chi_muc_dung_ca_drive_sau_khi_dung_db_moi(tmp_path):
    """Dựng lại từ đầu chỉ bằng bản Drive (máy mất tệp): đủ tin của mọi bản, không đếm đôi."""
    drive = tmp_path / "drive"
    ghi(drive / "claude" / "x" / "s.jsonl", tin("một", uuid="a"), tin("hai", uuid="b"))
    ghi(drive / "claude" / "x" / "s.jsonl.v-11111111", tin("một", uuid="a"), tin("ba", uuid="c"))
    ghi(drive / "claude" / "x" / "s.jsonl.cu-2222222222222222", tin("bốn", uuid="d"))
    db = chi_muc.mo_db(tmp_path / "c.db")
    chi_muc.cap_nhat(db, [("claude", tmp_path / "may", (".jsonl",))], du_phong=drive)
    assert uuids(db) == ["a", "b", "c", "d"]


# ---- định danh dự phòng khi bản ghi Claude không có uuid: không theo số dòng
def test_claude_khong_uuid_hai_ban_lech_dong(tmp_path):
    drive = tmp_path / "drive"
    a = {k: v for k, v in tin("câu không uuid").items() if k != "uuid"}
    b = {k: v for k, v in tin("câu thứ hai", timestamp="2026-12-18T04:00:00Z").items() if k != "uuid"}
    ghi(drive / "claude" / "x" / "s.jsonl", a, b)
    ghi(drive / "claude" / "x" / "s.jsonl.v-33333333", {"type": "summary"}, {"type": "summary"}, a, b)  # lệch dòng
    db = chi_muc.mo_db(tmp_path / "c.db")
    chi_muc.cap_nhat(db, [("claude", tmp_path / "may", (".jsonl",))], du_phong=drive)
    assert chi_muc.thong_ke(db)["so_tin_anh"] == 2


@sai_co_y
def test_sai_claude_khong_uuid_dem_theo_dong(tmp_path):
    drive = tmp_path / "drive"
    a = {k: v for k, v in tin("câu không uuid").items() if k != "uuid"}
    ghi(drive / "claude" / "x" / "s.jsonl", a)
    ghi(drive / "claude" / "x" / "s.jsonl.v-33333333", {"type": "summary"}, a)
    db = chi_muc.mo_db(tmp_path / "c.db")
    chi_muc.cap_nhat(db, [("claude", tmp_path / "may", (".jsonl",))], du_phong=drive)
    assert chi_muc.thong_ke(db)["so_tin_anh"] == 2


# ---- lập lại theo luật mới: chỉ xét lại bản ghi còn đọc được; thiếu bản Drive thì hoãn
def test_doi_luat_hoan_khi_vang_ban_drive(tmp_path):
    may, drive = tmp_path / "may", tmp_path / "drive"
    nguon = [("claude", may, (".jsonl",))]
    ghi(may / "x" / "s.jsonl", tin("câu trên máy", uuid="m1"), orca_that("You are working inside Orca, x"))
    v = drive / "claude" / "x" / "s.jsonl.v-44444444"
    ghi(v, tin("câu chỉ còn ở bản vắng", uuid="v1"))
    db = chi_muc.mo_db(tmp_path / "c.db")
    chi_muc.cap_nhat(db, nguon, du_phong=drive)
    db.execute("INSERT INTO tin(uuid,khoa,ts,goc,kd) VALUES('u1','claude/x/s.jsonl','t','lọt cũ','lot cu')")
    db.execute("UPDATE tep SET luat=0")  # luật cũ
    v.rename(v.with_name("tam-vang"))  # bản Drive tạm vắng
    kq = chi_muc.cap_nhat(db, nguon, du_phong=drive)
    assert kq["ban_vang"] and uuids(db) == ["m1", "u1", "v1"]  # hoãn: không xóa gì
    v.with_name("tam-vang").rename(v)
    chi_muc.cap_nhat(db, nguon, du_phong=drive)  # đủ bản: lọc lại theo luật mới
    assert uuids(db) == ["m1", "v1"]
    assert quet(db, nguon, du_phong=drive) == 0  # không lập lại mãi


def test_doi_luat_giu_tin_chi_co_o_tep_may_da_xoa(tmp_path):
    may, drive = tmp_path / "may", tmp_path / "drive"
    nguon = [("claude", may, (".jsonl",))]
    ghi(may / "x" / "s.jsonl", tin("câu một", uuid="m1"), tin("câu hai chưa kịp chép", uuid="m2"))
    ghi(drive / "claude" / "x" / "s.jsonl", tin("câu một", uuid="m1"))
    db = chi_muc.mo_db(tmp_path / "c.db")
    chi_muc.cap_nhat(db, nguon, du_phong=drive)
    db.execute("UPDATE tep SET luat=0")
    (may / "x" / "s.jsonl").unlink()
    chi_muc.cap_nhat(db, nguon, du_phong=drive)
    assert uuids(db) == ["m1", "m2"]
    assert quet(db, nguon, du_phong=drive) == 0


@sai_co_y
def test_sai_doi_luat_xoa_tin_ban_vang(tmp_path):
    may, drive = tmp_path / "may", tmp_path / "drive"
    nguon = [("claude", may, (".jsonl",))]
    ghi(may / "x" / "s.jsonl", tin("câu trên máy", uuid="m1"))
    v = drive / "claude" / "x" / "s.jsonl.v-44444444"
    ghi(v, tin("câu chỉ còn ở bản vắng", uuid="v1"))
    db = chi_muc.mo_db(tmp_path / "c.db")
    chi_muc.cap_nhat(db, nguon, du_phong=drive)
    db.execute("UPDATE tep SET luat=0")
    v.unlink()
    chi_muc.cap_nhat(db, nguon, du_phong=drive)
    assert "v1" not in uuids(db)  # mong (sai): tin của bản vắng bị xóa khi lọc lại


# ---- bản .zst trên Drive cụt hoặc hỏng không chặn cả phiên
def _zst_codex(*chu, dem=0):
    """Tệp Codex nén; `dem` dòng đệm ngẫu nhiên (khó nén) để bản cụt còn đọc được phần đầu."""
    zstd = pytest.importorskip("compression.zstd")
    dong = [META_CX] + [_cx("moi", f"2026-12-18T01:0{i}:00Z", c, f"id-{c}") for i, c in enumerate(chu)]
    dong += [{"type": "event_msg", "payload": {"type": "x", "rac": os.urandom(64).hex()}} for _ in range(dem)]
    return zstd.compress("".join(json.dumps(d, ensure_ascii=False) + "\n" for d in dong).encode())


@pytest.mark.parametrize("hong", ["cut", "rac"])
def test_ban_zst_drive_hong_khong_chan_phien(tmp_path, hong):
    may, drive = tmp_path / "may", tmp_path / "drive"
    nguon = [("codex", may, (".jsonl.zst",))]
    (may / "r").mkdir(parents=True)
    (may / "r" / "s.jsonl.zst").write_bytes(_zst_codex("câu một", "câu hai"))
    (drive / "codex" / "r").mkdir(parents=True)
    du = _zst_codex("câu một", "câu hai", "câu ba trên Drive", dem=4000)
    (drive / "codex" / "r" / "s.jsonl.zst.v-55555555").write_bytes(du[:len(du) // 2] if hong == "cut"
                                                                   else b"khong phai zstd")
    db = chi_muc.mo_db(tmp_path / "c.db")
    kq = chi_muc.cap_nhat(db, nguon, du_phong=drive)
    assert not kq["loi_doc"] and (kq["ban_cut"] if hong == "cut" else kq["ban_hong"])
    assert bool(tra.tim(db, "cau ba tren drive")[0]) == (hong == "cut")  # phần đầu bản cụt vẫn vào chỉ mục
    (may / "r" / "s.jsonl.zst").write_bytes(_zst_codex("câu một", "câu hai", "câu bốn mới"))
    kq = chi_muc.cap_nhat(db, nguon, du_phong=drive)
    assert not kq["loi_doc"] and tra.tim(db, "cau bon moi")[0]
    assert quet(db, nguon, du_phong=drive) == 0


@sai_co_y
def test_sai_ban_zst_cut_chan_tin_moi(tmp_path):
    may, drive = tmp_path / "may", tmp_path / "drive"
    nguon = [("codex", may, (".jsonl.zst",))]
    (may / "r").mkdir(parents=True)
    (drive / "codex" / "r").mkdir(parents=True)
    (drive / "codex" / "r" / "s.jsonl.zst.v-55555555").write_bytes(b"khong phai zstd")
    (may / "r" / "s.jsonl.zst").write_bytes(_zst_codex("câu bốn mới"))
    db = chi_muc.mo_db(tmp_path / "c.db")
    chi_muc.cap_nhat(db, nguon, du_phong=drive)
    assert tra.tim(db, "cau bon moi")[0] == []  # mong (sai): bản Drive hỏng chặn tin mới


def test_doi_dinh_danh_cat_chi_muc_cu(tmp_path):
    p = tmp_path / "c.db"
    db = chi_muc.mo_db(p)
    db.execute("UPDATE cai_dat SET gia_tri=1 WHERE ten='dinh_danh'")
    db.commit()
    db.close()
    db = chi_muc.mo_db(p)
    assert db.execute("SELECT gia_tri FROM cai_dat").fetchone()[0] == chi_muc.DINH_DANH
    assert len(list(tmp_path.glob("c.db.dinh-danh-cu-*"))) == 1


# ---- [VỪA] Codex: ghép hai dạng trong cùng lượt theo thời điểm, không đếm chữ trên cả tệp
def _cx(dang, ts, chu, id_=None):
    if dang == "cu":
        return {"type": "event_msg", "timestamp": ts, "payload": {"type": "user_message", "message": chu}}
    return {"type": "event_msg", "timestamp": ts, "payload": {"type": "item_completed", "item": {
        "type": "UserMessage", "id": id_, "content": [{"type": "text", "text": chu}]}}}


META_CX = {"type": "session_meta", "timestamp": "2026-12-18T01:00:00Z", "payload": {"id": "cx", "thread_source": "user"}}


def _luot(tid, *dong, ts="2026-12-18T01:00:59Z"):
    """Một lượt Codex: task_started ... task_complete."""
    return [{"type": "event_msg", "timestamp": ts, "payload": {"type": "task_started", "turn_id": tid}}, *dong,
            {"type": "event_msg", "timestamp": ts, "payload": {"type": "task_complete", "turn_id": tid}}]


@pytest.mark.parametrize("dong,mong", [
    (_luot("t1", _cx("cu", "2026-12-18T01:01:00Z", "ok")) + _luot("t2", _cx("moi", "2026-12-18T03:00:00Z", "ok", "i9")),
     ["ok", "ok"]),
    (_luot("t1", _cx("cu", "2026-12-18T01:01:00Z", "câu A"), _cx("cu", "2026-12-18T01:01:00Z", "câu B")),
     ["câu A", "câu B"]),
    (_luot("t1", _cx("cu", "2026-12-18T01:01:00.100Z", "một tin"), _cx("moi", "2026-12-18T01:01:00.120Z", "một tin", "i1")),
     ["một tin"]),
    (_luot("t1", _cx("moi", "2026-12-18T01:01:00Z", "ok", "i1"), _cx("cu", "2026-12-18T01:01:00Z", "ok"))
     + _luot("t2", _cx("cu", "2026-12-18T01:05:00Z", "ok")), ["ok", "ok"]),  # gõ lại «ok» lượt sau vẫn giữ
    # hai lượt riêng cách 3 giây, cùng câu, lượt đầu dạng cũ, lượt sau dạng mới: KHÔNG gộp xuyên lượt
    (_luot("t1", _cx("cu", "2026-12-18T01:01:00Z", "chạy lại")) + _luot("t2", _cx("moi", "2026-12-18T01:01:03Z", "chạy lại", "i2")),
     ["chạy lại", "chạy lại"]),
    # không có mốc lượt: không chứng minh được cùng lượt -> không gộp (thừa, không mất)
    ([_cx("cu", "2026-12-18T01:01:00Z", "không mốc"), _cx("moi", "2026-12-18T01:01:00Z", "không mốc", "i3")],
     ["không mốc", "không mốc"]),
])
def test_codex_ghep_theo_luot(tmp_path, dong, mong):
    ghi(tmp_path / "s" / "r.jsonl", META_CX, *dong)
    db = chi_muc.mo_db(tmp_path / "c.db")
    chi_muc.cap_nhat(db, [("codex", tmp_path / "s", (".jsonl",))])
    assert sorted(g for g, in db.execute("SELECT goc FROM tin")) == sorted(mong)


@sai_co_y
def test_sai_codex_ok_hai_gio_cach_nhau_thanh_mot(tmp_path):
    ghi(tmp_path / "s" / "r.jsonl", META_CX, *_luot("t1", _cx("cu", "2026-12-18T01:01:00Z", "ok")),
        *_luot("t2", _cx("moi", "2026-12-18T03:00:00Z", "ok", "i9")))
    db = chi_muc.mo_db(tmp_path / "c.db")
    chi_muc.cap_nhat(db, [("codex", tmp_path / "s", (".jsonl",))])
    assert chi_muc.thong_ke(db)["so_tin_anh"] == 1


# ---- [VỪA] lời gọi tên bot: một luật cho CLI, Codex, Orca
def _ba_nguon(chu):
    item = {"content": [{"type": "text", "text": chu}]}
    meta = {"thread_source": "user", "cwd": "D:\\ky-mon-don-giap"}
    return {"cli": loc.loc_claude(tin(chu, entrypoint="cli", cwd="D:\\ky-mon-don-giap"))[0],
            "codex": loc.loc_codex(item, meta)[0],
            "orca": loc.loc_claude(orca_that(chu))[0]}


@pytest.mark.parametrize("chu", ["Thủy Còi: xem giúp anh", "Thủy Còi quyết đi em, anh duyệt",
                                 "Điều phối: tạm dừng việc kỳ môn", "Thủy Còi ơi, kiểm hạn mức giúp anh",
                                 # sửa lần 3: tên bot + từ khóa ở giữa tin vẫn là anh hỏi bot
                                 "Thủy Còi ơi, kiểm mù xong chưa em?",
                                 "Thủy Còi: cho anh biết PR #42 đã gộp chưa?",
                                 "Thủy Còi: kiểm mù PR #12 nhánh luu-hoi-thoai, SHA abc",
                                 "Thủy Còi: worker kia xong chưa?",
                                 "Điều phối nhắc worker kỳ môn gửi báo cáo giúp anh"])
def test_goi_ten_bot_giu_moi_nguon(chu):
    assert _ba_nguon(chu) == {"cli": chu, "codex": chu, "orca": chu}


@pytest.mark.parametrize("chu", [  # chỉ mẫu đầu tin CỐ ĐỊNH của tác tử
    "Thủy Còi (mốc mẫu 00:00 01/01, quyền anh Dũng giao): chỉ số mẫu 10%.",
    "Thủy Còi quyết theo quyền anh Dũng giao: chọn phương án mẫu.",
    "Thủy Còi quyết theo toàn quyền anh Dũng giao 01/01: việc mẫu B.",
    "Thủy Còi chuyển lời anh Dũng (mẫu tự đặt 01/01): việc mẫu C.",
    "Điều phối nhắc: worker term_1 chưa gửi worker_done.",
])
def test_tac_tu_ky_ten_loai_moi_nguon(chu):
    assert _ba_nguon(chu) == {"cli": None, "codex": None, "orca": None}


@sai_co_y
def test_sai_goi_ten_bot_cli_bi_loai():
    assert _ba_nguon("Thủy Còi: xem giúp anh")["cli"] is None


@sai_co_y
def test_sai_ten_bot_kem_tu_khoa_bi_loai():
    assert _ba_nguon("Thủy Còi ơi, kiểm mù xong chưa em?")["orca"] is None  # mong (sai): từ khóa tự do loại lời anh


def test_tu_kiem_khong_bao_loi_goi_ten_bot(tmp_path):
    db = chi_muc.mo_db(tmp_path / "c.db")
    for i, g in enumerate(["Thủy Còi: xem giúp anh", "Thủy Còi quyết theo quyền anh Dũng giao: x"]):
        db.execute("INSERT INTO tin(uuid,khoa,ts,goc,kd) VALUES(?,?,?,?,?)", (str(i), "k", "t", g, chung.tach_tu(g)))
    assert chi_muc.thong_ke(db)["nghi_lot"] == 1


# ---- [NHẸ] Drive vắng: ca cố ý sai kiểm thẳng giả thuyết «UUID của bản lịch sử biến mất»
@sai_co_y
def test_sai_drive_vang_mat_uuid_lich_su(tmp_path):
    may, drive = tmp_path / "may", tmp_path / "drive"
    nguon = [("claude", may, (".jsonl",))]
    ghi(may / "x" / "s.jsonl", tin("câu mới", uuid="m2"))
    ghi(drive / "claude" / "x" / "s.jsonl.v-abcdef01", tin("câu cũ", uuid="m1"))
    db = chi_muc.mo_db(tmp_path / "c.db")
    chi_muc.cap_nhat(db, nguon, du_phong=drive)
    with open(may / "x" / "s.jsonl", "a", encoding="utf-8") as f:
        f.write(json.dumps(tin("câu thêm", uuid="m3"), ensure_ascii=False) + "\n")
    (drive / "claude").rename(drive / "tam-vang")
    chi_muc.cap_nhat(db, nguon, du_phong=drive)
    assert "m1" not in uuids(db)  # mong (sai): UUID bản lịch sử biến mất khi Drive vắng


# ---- ngữ cảnh worker: tên bot mở đầu trong phiên đã nhận lời giao worker là lời Thủy Còi (mọi nguồn)
GIAO_WORKER = "You are a worker started by Orca, the multi-agent IDE. Get your task from Orca."
NHAN_WORKER = "Thủy Còi: iContent đang tạm dừng nên không gấp. Xếp một lượt kiểm qua hàng đợi."


@pytest.mark.parametrize("nguon", ["cli", "orca", "codex"])
@pytest.mark.parametrize("co_giao,mong", [(True, []), (False, [NHAN_WORKER])])
def test_ten_bot_trong_phien_worker(tmp_path, nguon, co_giao, mong):
    if nguon == "codex":
        dong = [META_CX] + ([_cx("moi", "2026-12-18T01:01:00Z", GIAO_WORKER, "g")] if co_giao else []) + \
               [_cx("moi", "2026-12-18T01:02:00Z", NHAN_WORKER, "n")]
        ghi(tmp_path / "s" / "r.jsonl", *dong)
        nhan = "codex"
    else:
        lam = (lambda c, u: tin(c, entrypoint="cli", uuid=u)) if nguon == "cli" else (lambda c, u: orca_that(c) | {"uuid": u})
        ghi(tmp_path / "s" / "x" / "r.jsonl", *([lam(GIAO_WORKER, "g")] if co_giao else []), lam(NHAN_WORKER, "n"))
        nhan = "claude"
    db = chi_muc.mo_db(tmp_path / "c.db")
    chi_muc.cap_nhat(db, [(nhan, tmp_path / "s", (".jsonl",))])
    assert [g for g, in db.execute("SELECT goc FROM tin")] == mong


@pytest.mark.parametrize("nguon", ["cli", "orca", "codex"])
@pytest.mark.parametrize("giao,mong", [
    ("[Orca: context giả cho worker]\n\n" + GIAO_WORKER, []),  # lời mở bọc sau khối Orca: vẫn là phiên worker
    ("[Conversation context: dòng giả]\n" + GIAO_WORKER, []),
    ("Anh dán lại câu này để hỏi: " + GIAO_WORKER, None),  # trích giữa thân lời anh: không phải mốc worker
])
def test_moc_worker_sau_khoi_orca(tmp_path, nguon, giao, mong):
    if nguon == "codex":
        ghi(tmp_path / "s" / "r.jsonl", META_CX, _cx("moi", "2026-12-18T01:01:00Z", giao, "g"),
            _cx("moi", "2026-12-18T01:02:00Z", NHAN_WORKER, "n"))
        nhan = "codex"
    else:
        lam = (lambda c, u: tin(c, entrypoint="cli", uuid=u)) if nguon == "cli" else (lambda c, u: orca_that(c) | {"uuid": u})
        ghi(tmp_path / "s" / "x" / "r.jsonl", lam(giao, "g"), lam(NHAN_WORKER, "n"))
        nhan = "claude"
    db = chi_muc.mo_db(tmp_path / "c.db")
    chi_muc.cap_nhat(db, [(nhan, tmp_path / "s", (".jsonl",))])
    co = [g for g, in db.execute("SELECT goc FROM tin")]
    assert (NHAN_WORKER in co) == (mong is None)


@sai_co_y
def test_sai_moc_worker_boc_khoi_orca_bi_bo_qua():
    assert not loc.la_loi_giao_worker("[Orca: context giả cho worker]\n\n" + GIAO_WORKER)  # mong (sai)


@sai_co_y
def test_sai_ten_bot_trong_phien_worker_lot():
    assert loc.loc_claude(tin(NHAN_WORKER, entrypoint="cli"), worker=True)[0] == NHAN_WORKER


# ---- lập lại mà một bản ném OSError kéo dài: hạ xuống chỉ thêm, tin mới trên máy vẫn vào
def _lap_lai_mot_ban_loi(tmp_path, monkeypatch):
    may, drive = tmp_path / "may", tmp_path / "drive"
    nguon = [("claude", may, (".jsonl",))]
    ghi(may / "x" / "s.jsonl", tin("câu một", uuid="m1"))
    ghi(drive / "claude" / "x" / "s.jsonl.v-66666666", tin("câu trên drive", uuid="d1"))
    db = chi_muc.mo_db(tmp_path / "c.db")
    chi_muc.cap_nhat(db, nguon, du_phong=drive)
    db.execute("UPDATE tep SET luat=0")  # luật đổi -> cần lập lại
    that = chi_muc.doc_claude

    def doc(p, *a):
        if str(p).endswith(".v-66666666"):
            raise PermissionError(5, "Drive trả lỗi I/O giả")
        return that(p, *a)

    monkeypatch.setattr(chi_muc, "doc_claude", doc)
    ghi(may / "x" / "s.jsonl", tin("câu một", uuid="m1"), tin("câu hai mới trên máy", uuid="m2"))
    os.utime(may / "x" / "s.jsonl", ns=(T0, T0))
    return db, nguon, drive


def test_lap_lai_ban_loi_keo_dai_ha_chi_them(tmp_path, monkeypatch):
    db, nguon, drive = _lap_lai_mot_ban_loi(tmp_path, monkeypatch)
    for _ in range(2):
        kq = chi_muc.cap_nhat(db, nguon, du_phong=drive)
        assert kq["loi_doc"] and kq["phien_da_quet"] == 1
    assert uuids(db) == ["d1", "m1", "m2"]  # tin mới vào, tin của bản lỗi không bị xóa


@sai_co_y
def test_sai_lap_lai_ban_loi_chan_tin_moi(tmp_path, monkeypatch):
    db, nguon, drive = _lap_lai_mot_ban_loi(tmp_path, monkeypatch)
    chi_muc.cap_nhat(db, nguon, du_phong=drive)
    assert "m2" not in uuids(db)




# ---- [VỪA sửa lần 3] Codex: bản chụp chỉ có dạng cũ rồi bản đủ có cả hai dạng -> một tin (bí danh)
def _cx_ban(*dang):
    cu = _cx("cu", "2026-12-18T01:01:00Z", "câu một lần")
    moi = {"type": "event_msg", "timestamp": "2026-12-18T01:01:01Z", "payload": {
        "type": "item_completed", "turn_id": "t1",
        "item": {"type": "UserMessage", "id": "i1", "content": [{"type": "text", "text": "câu một lần"}]}}}
    bat = {"type": "event_msg", "timestamp": "2026-12-18T01:00:59Z", "payload": {"type": "task_started", "turn_id": "t1"}}
    return [META_CX, bat] + [{"cu": cu, "moi": moi}[d] for d in dang]


@pytest.mark.parametrize("thu_tu", [("cu", "moi"), ("moi", "cu")])
def test_codex_ban_chup_thieu_roi_du_khong_dem_doi(tmp_path, thu_tu):
    may, drive = tmp_path / "may", tmp_path / "drive"
    nguon = [("codex", may, (".jsonl",))]
    p = may / "r.jsonl"
    ghi(p, *_cx_ban(thu_tu[0]))  # bản chụp giữa hai dạng
    os.utime(p, ns=(T0, T0))
    goi.dong_goi(nguon, drive, tmp_path / "lv")
    db = chi_muc.mo_db(tmp_path / "c.db")
    chi_muc.cap_nhat(db, nguon)
    ghi(p, *_cx_ban(*thu_tu))  # bản đủ
    os.utime(p, ns=(T0 + 10**9, T0 + 10**9))
    goi.dong_goi(nguon, drive, tmp_path / "lv")
    chi_muc.cap_nhat(db, nguon)
    assert [x[0] for x in tra.tim(db, "cau mot lan")[0]] == [1]  # FTS đếm đúng một lần nhắc
    assert chi_muc.thong_ke(db)["so_tin_anh"] == 1
    p.unlink()  # dựng DB trống chỉ từ các gói trên Drive (hai bản chụp ở hai gói)
    kq = goi.dung_lai_chi_muc(drive, tmp_path / "lv", str(tmp_path / "lv" / "c2.db"), nguon)
    assert kq["goi"] == 2 and kq["so_tin_anh"] == 1


@sai_co_y
def test_sai_codex_ban_chup_thieu_dem_doi(tmp_path):
    may, drive = tmp_path / "may", tmp_path / "drive"
    nguon = [("codex", may, (".jsonl",))]
    ghi(may / "r.jsonl", *_cx_ban("cu"))
    os.utime(may / "r.jsonl", ns=(T0, T0))
    goi.dong_goi(nguon, drive, tmp_path / "lv")
    ghi(may / "r.jsonl", *_cx_ban("cu", "moi"))
    os.utime(may / "r.jsonl", ns=(T0 + 10**9, T0 + 10**9))
    goi.dong_goi(nguon, drive, tmp_path / "lv")
    kq = goi.dung_lai_chi_muc(drive, tmp_path / "lv", str(tmp_path / "lv" / "c.db"), nguon)
    assert kq["so_tin_anh"] == 2  # mong (sai): đếm đôi


# ================================================================ SỬA LẦN 4
# ---- [VỪA 4] Codex: turn_id ghi trên sự kiện thắng mốc task_started còn mở; hai ID khác nhau không ghép
def _mo_t1(*dong):
    bat = {"type": "event_msg", "timestamp": "2026-12-18T01:00:59Z", "payload": {"type": "task_started", "turn_id": "t1"}}
    return [META_CX, bat, *dong]  # mốc t1 mở, không có task_complete (sót, hay phiên nối lại)


def _cx_luot(dang, ts, chu, luot, id_=None):
    o = _cx(dang, ts, chu, id_)
    o["payload"]["turn_id"] = luot
    return o


@pytest.mark.parametrize("dong,mong", [
    # mốc t1 còn mở, sự kiện cũ mang t1, sự kiện mới mang t2: hai lượt khác nhau, giữ cả hai
    (_mo_t1(_cx_luot("cu", "2026-12-18T01:01:00Z", "chạy tiếp", "t1"),
            _cx_luot("moi", "2026-12-18T03:00:00Z", "chạy tiếp", "t2", "i2")), ["chạy tiếp", "chạy tiếp"]),
    # đối chứng: cùng ID lượt tường minh -> một tin
    (_mo_t1(_cx_luot("cu", "2026-12-18T01:01:00Z", "một lần", "t1"),
            _cx_luot("moi", "2026-12-18T01:01:01Z", "một lần", "t1", "i3")), ["một lần"]),
    # sự kiện thiếu ID lượt: dùng mốc mở t1 -> ghép với sự kiện mang t1
    (_mo_t1(_cx("cu", "2026-12-18T01:01:00Z", "theo mốc"),
            _cx_luot("moi", "2026-12-18T01:01:01Z", "theo mốc", "t1", "i4")), ["theo mốc"]),
])
def test_codex_id_luot_tren_su_kien_thang_moc_mo(tmp_path, dong, mong):
    ghi(tmp_path / "s" / "r.jsonl", *dong)
    db = chi_muc.mo_db(tmp_path / "c.db")
    chi_muc.cap_nhat(db, [("codex", tmp_path / "s", (".jsonl",))])
    assert sorted(g for g, in db.execute("SELECT goc FROM tin")) == sorted(mong)


@sai_co_y
def test_sai_codex_moc_mo_thang_id_su_kien(tmp_path):
    ghi(tmp_path / "s" / "r.jsonl", *_mo_t1(_cx_luot("cu", "2026-12-18T01:01:00Z", "chạy tiếp", "t1"),
                                             _cx_luot("moi", "2026-12-18T03:00:00Z", "chạy tiếp", "t2", "i2")))
    db = chi_muc.mo_db(tmp_path / "c.db")
    chi_muc.cap_nhat(db, [("codex", tmp_path / "s", (".jsonl",))])
    assert chi_muc.thong_ke(db)["so_tin_anh"] == 1  # mong (sai): mất một lượt


# ---- [3] chỉ mục: đoạn nối .n- cũ (kể cả đã từng đọc ở lượt trước) không phải bản, không làm «vắng»
def _drive_co_doan_cu(tmp_path):
    drive = tmp_path / "drive"
    d = drive / "claude" / "x" / "s.jsonl"
    ghi(d, tin("câu một giả", uuid="m1"))
    doan = d.parent / "s.jsonl.n-10-0123abcd"
    ghi(doan, tin("câu rác chỉ có trong đoạn", uuid="rac"))  # đọc nhầm đoạn thì sinh tin «rac»
    return drive, doan


def test_chi_muc_bo_qua_doan_noi_cu(tmp_path):
    drive, doan = _drive_co_doan_cu(tmp_path)
    nguon = [("claude", tmp_path / "may", (".jsonl",))]
    db = chi_muc.mo_db(tmp_path / "c.db")
    # lượt lần 3 đã đọc đoạn này: BAN_LUU nay không nhận «.n-», nên khóa đó không thuộc phiên nào, không «vắng»
    db.execute("INSERT INTO tep VALUES(?,?,?,?)", ("drive:claude/x/s.jsonl.n-10-0123abcd", 5, 5, 0))
    db.commit()
    kq = chi_muc.cap_nhat(db, nguon, du_phong=drive)
    assert kq["ban_vang"] == [] and uuids(db) == ["m1"] and doan.exists()
    db.execute("UPDATE tep SET luat=0")  # đổi luật: vẫn lập lại được (không bị hoãn vì «vắng»)
    assert quet(db, nguon, du_phong=drive) == 1


@sai_co_y
def test_sai_chi_muc_doan_noi_cu_la_ban_vang(tmp_path):
    drive, _ = _drive_co_doan_cu(tmp_path)
    db = chi_muc.mo_db(tmp_path / "c.db")
    db.execute("INSERT INTO tep VALUES(?,?,?,?)", ("drive:claude/x/s.jsonl.n-10-0123abcd", 5, 5, 0))
    kq = chi_muc.cap_nhat(db, [("claude", tmp_path / "may", (".jsonl",))], du_phong=drive)
    assert kq["ban_vang"]  # mong (sai): đoạn cũ bị tính là bản đã biết mà vắng
