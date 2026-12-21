"""Cài/gỡ thủ công sau duyệt. Đo và kiểm bảng không ghi cấu hình."""
import argparse
import json
import os
import sqlite3
import subprocess
import sys
import tempfile
import time
import uuid
from datetime import datetime
from pathlib import Path

THU = Path(__file__).resolve().parent
sys.path[:0] = [str(THU), str(THU.parent)]
import nhac
import nho_chung as nc
from chung import VN, CauHinh

SU_KIEN = "UserPromptSubmit"
HOOK = str(THU / "hook_nhac.py")


def nhom(phan_xa):
    args = ["-I", "-X", "utf8", HOOK] + (["--phan-xa"] if phan_xa else [])
    return {"hooks": [{"type": "command", "command": sys.executable, "args": args, "timeout": 2}]}


def sao_luu(goc, p, du):
    thu = goc / "sao-luu"
    nc.ngoai_drive(thu)
    thu.mkdir(parents=True, exist_ok=True)
    bak = thu / f"{p.name}-{datetime.now(VN):%Y%m%d-%H%M%S}-{uuid.uuid4().hex}.bak"
    with bak.open("xb") as f:
        f.write(du)
        f.flush()
        os.fsync(f.fileno())
    if nc.doc_tep(bak)[1] != nc.bam(du):
        raise ValueError("Bản sao không khớp")
    return bak


def sua(goc, p, cai, phan_xa=False, chung=False):
    if p.name != "settings.local.json" and not (chung and p == CauHinh().settings_claude):
        raise ValueError("Thiếu cờ cấu hình chung hoặc sai đích")
    with nc.giu_khoa(goc, "cai-hook"):
        du, h = nc.doc_tep(p)
        o = nhac.doc_json(du if du is not None else b"{}")
        co_hooks = "hooks" in o
        hooks = o.setdefault("hooks", {})
        co_su_kien = SU_KIEN in hooks
        ds = hooks.setdefault(SU_KIEN, [])
        if not isinstance(ds, list):
            raise ValueError("Nhóm hook hỏng")
        cu = [x for x in ds if x in (nhom(False), nhom(True))]
        if len(cu) > 1 or any("hook_nhac.py" in json.dumps(x) and x not in cu for x in ds):
            raise ValueError("Hook đã thay đổi, cần kiểm tra tay")
        if (not cai and not cu) or (cai and cu == [nhom(phan_xa)]):
            return
        moc = goc / "sao-luu" / (nc.bam(str(p.resolve()).encode()) + ".json")
        trang_thai, bam = nc.doc_tep(moc)
        if cu:
            if cai:
                ds[ds.index(cu[0])] = nhom(phan_xa)
            else:
                ds.remove(cu[0])
                if trang_thai:
                    co_hooks, co_su_kien = nhac.doc_json(trang_thai)
                    if not ds and not co_su_kien:
                        del hooks[SU_KIEN]
                    if not hooks and not co_hooks:
                        del o["hooks"]
        else:
            ds.append(nhom(phan_xa))
        bak = sao_luu(goc, p, du if du is not None else b"{}")
        if not cu:
            nc.ghi_an_toan(moc, json.dumps([co_hooks, co_su_kien]).encode(), bam)
        nc.ghi_an_toan(p, (json.dumps(o, ensure_ascii=False, indent=2) + "\n").encode(), h)
        return bak


def lich_su(db, bang, so, mau):
    from contextlib import closing
    tong = chen = 0
    with closing(sqlite3.connect(db.resolve().as_uri() + "?mode=ro", uri=True)) as conn:
        for (s,) in conn.execute("SELECT goc FROM tin ORDER BY ts DESC"):
            chu = nhac.loi_nguoi(s)
            if not chu:
                continue
            tong += 1
            ma, tep = nhac.do(chu, bang)
            if tep:
                chen += 1
                if chen <= mau:
                    print(tong, ma, tep, repr(chu[:240]))
            if tong == so:
                break
    print(f"{tong} lượt, chèn {chen} ({100 * chen / max(1, tong):.2f}%)")
    if tong < 200:
        raise ValueError("Chưa đủ 200 lượt")


def do_lanh(bang):
    with tempfile.TemporaryDirectory() as tam:
        if bang:
            with (Path(tam) / "phan-xa.json").open("xb") as f:
                f.write(bang.read_bytes())
        o = dict(session_id=str(uuid.uuid4()), cwd=tam, hook_event_name=SU_KIEN, prompt="abc def\n" * 6400)
        raw = json.dumps(o).encode()
        lenh = nhom(bool(bang))["hooks"][0]
        t = time.perf_counter()
        r = subprocess.run([lenh["command"], *lenh["args"]], input=raw, capture_output=True,
                           env=dict(os.environ, BO_NHO_LAM_VIEC=tam), timeout=2, check=True)
        ms = (time.perf_counter() - t) * 1000
        if not json.loads(r.stdout)["hookSpecificOutput"]["additionalContext"] or ms >= 300:
            raise ValueError(f"Không đạt {ms:.1f} ms")
        print(f"50 KiB, {ms:.1f} ms")


def main():
    a = argparse.ArgumentParser()
    nh = a.add_mutually_exclusive_group(required=True)
    for ten in ("cai", "go", "kiem-bang", "thu-lich-su", "do-lanh"):
        nh.add_argument("--" + ten, action="store_true")
    dich = a.add_mutually_exclusive_group()
    dich.add_argument("--bot")
    dich.add_argument("--cau-hinh-chung", action="store_true")
    a.add_argument("--phan-xa", action="store_true")
    a.add_argument("--bang", type=Path)
    a.add_argument("--so", type=int, default=200)
    a.add_argument("--mau", type=int, default=20)
    x = a.parse_args()
    ch = CauHinh()
    goc = ch.lam_viec
    if x.bang and (x.cai or x.go):
        a.error("--bang chỉ dùng khi đo")
    p = x.bang or goc / "phan-xa.json"
    if x.kiem_bang or x.thu_lich_su or (x.phan_xa and not x.go):
        bang = nhac.nap(p, True)
    if x.kiem_bang:
        print(len(bang), "cụm hợp lệ")
    elif x.thu_lich_su:
        lich_su(ch.db, bang, max(200, x.so), x.mau)
    elif x.do_lanh:
        do_lanh(p if x.phan_xa else None)
    else:
        if x.bot:
            bots = Path.home() / ".orca" / "bots"
            bot = (bots / x.bot).resolve()
            if bot.parent != bots.resolve() or not bot.is_dir():
                a.error("Bot không hợp lệ")
            dich = bot / ".claude" / "settings.local.json"
        elif x.cau_hinh_chung:
            dich = ch.settings_claude
        else:
            a.error("Cần --bot hoặc --cau-hinh-chung")
        print(sua(goc, dich, x.cai, x.phan_xa, x.cau_hinh_chung) or "Không đổi")


if __name__ == "__main__":
    try:
        main()
    except Exception as e:
        sys.exit(str(e))
