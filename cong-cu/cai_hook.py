"""Cài/gỡ thủ công sau duyệt. Đo và kiểm bảng không ghi cấu hình."""
import argparse
import json
import os
import re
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
DAU = "SessionStart"
BOT = "thuy-coi-2"


def nhom(phan_xa, ten=SU_KIEN):
    tep = str(THU / "hook_dau_phien.py") if ten == DAU else HOOK
    args = ["-I", "-X", "utf8", tep] + (["--phan-xa"] if phan_xa and ten == SU_KIEN else [])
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


def dung_mau(x, mau):
    """Windows không phân biệt python.exe và python.EXE. Các trường khác vẫn phải khớp."""
    if x == mau:
        return True
    if os.name != "nt" or not isinstance(x, dict) or set(x) != {"hooks"}:
        return False
    ds = x["hooks"]
    if not isinstance(ds, list) or len(ds) != 1 or not isinstance(ds[0], dict):
        return False
    lenh = ds[0].get("command")
    return (isinstance(lenh, str) and lenh.lower() == sys.executable.lower()
            and ds[0] == (mau["hooks"][0] | {"command": lenh}))


def _duong_cu(x, ten, tep):
    """Chỉ cho phép thay đường dẫn tuyệt đối của Python và script trong mẫu."""
    try:
        lenh = x["hooks"][0]
        python, script = lenh["command"], lenh["args"][3]
        if not (Path(python).is_absolute() and Path(script).is_absolute() and Path(script).name == tep):
            return False
        # Đường cũ có thể đã mất. Chỉ nhận tên trình thông dịch quen thuộc, không chạy thử.
        if not re.fullmatch(r"python(?:3(?:\.[0-9]+t?)?)?(?:\.exe)?", Path(python).name, re.I | re.ASCII):
            return False
    except (KeyError, IndexError, TypeError):
        return False
    for px in (False, True):
        mau = nhom(px, ten)
        mau["hooks"][0]["command"] = python
        mau["hooks"][0]["args"][3] = script
        if x == mau:
            return True
    return False


def sua(goc, p, cai, phan_xa=False, chung=False, bam_go=None):
    if cai and bam_go is not None:
        raise ValueError("Chỉ dùng --bam-go khi gỡ")
    if p.name != "settings.local.json" and not (chung and p == CauHinh().settings_claude):
        raise ValueError("Thiếu cờ cấu hình chung hoặc sai đích")
    with nc.giu_khoa(goc, "cai-hook"):
        du, h = nc.doc_tep(p)
        o = nhac.doc_json(du if du is not None else b"{}")
        hooks = o.get("hooks", {})
        nen = ["hooks" in o, SU_KIEN in hooks, DAU in hooks]
        bot = (Path.home() / ".orca" / "bots" / BOT).resolve()
        ten_tep = {SU_KIEN: "hook_nhac.py"}
        if p.resolve() == bot / ".claude" / "settings.local.json":
            ten_tep[DAU] = "hook_dau_phien.py"
        print("Nhóm quản lý", ", ".join(ten_tep))
        moc = goc / "sao-luu" / (nc.bam(str(p.resolve()).encode()) + ".json")
        trang_thai, bam = nc.doc_tep(moc)
        doi = da_cai = False
        da_xac_nhan = False
        can_xac_nhan = None
        for i, (ten, tep) in enumerate(ten_tep.items(), 1):
            ds = hooks.get(ten, [])
            if not isinstance(ds, list):
                raise ValueError("Nhóm hook hỏng")
            cu = [x for x in ds if dung_mau(x, nhom(False, ten)) or dung_mau(x, nhom(True, ten))]
            if not cai and not cu:
                ung_vien = [x for x in ds if tep in json.dumps(x)]
                if len(ung_vien) == 1 and _duong_cu(ung_vien[0], ten, tep):
                    # Ràng buộc xác nhận với đích và toàn bộ cấu hình, kể cả nhóm thứ hai.
                    ma = nc.bam(str(p.resolve()).encode() + b"\0" + du)
                    print(ten, json.dumps(ung_vien[0], sort_keys=True))
                    if bam_go != ma:
                        can_xac_nhan = ma
                    da_xac_nhan = True
                    cu = ung_vien
            if len(cu) > 1 or any(tep in json.dumps(x) and x not in cu for x in ds):
                raise ValueError("Hook đã thay đổi, cần kiểm tra tay")
            if cu and not da_cai:
                da_cai = True
                if trang_thai is not None:
                    # Bản #7 lưu hai cờ. Bổ sung cờ SessionStart theo cấu hình trước nâng cấp.
                    cu_ngoai = nhac.doc_json(trang_thai)
                    if not isinstance(cu_ngoai, list) or len(cu_ngoai) not in (2, 3) or not all(
                            isinstance(v, bool) for v in cu_ngoai):
                        raise ValueError("Mốc cấu hình hỏng")
                    nen[:len(cu_ngoai)] = cu_ngoai
                else:
                    print("Cảnh báo thiếu mốc cấu hình, giữ các khóa rỗng hiện có khi gỡ.", file=sys.stderr)
            if cai:
                moi = nhom(phan_xa, ten)
                if cu:
                    if dung_mau(cu[0], moi):
                        continue
                    ds[ds.index(cu[0])] = moi
                else:
                    ds.append(moi)
                    hooks[ten] = ds
            elif cu:
                ds.remove(cu[0])
                if not ds and not nen[i]:
                    del hooks[ten]
            else:
                continue
            doi = True
        if can_xac_nhan:
            raise ValueError(f"Hook đã thay đổi. Kiểm tra cấu hình rồi gỡ với --bam-go {can_xac_nhan}")
        if bam_go is not None and not da_xac_nhan:
            raise ValueError("Không còn nhóm cần xác nhận")
        if not doi:
            return
        if hooks or nen[0]:
            o["hooks"] = hooks
        else:
            del o["hooks"]
        bak = sao_luu(goc, p, du if du is not None else b"{}")
        if cai:
            nc.ghi_an_toan(moc, json.dumps(nen).encode(), bam)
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
    a.add_argument("--bam-go", help="xác nhận cấu hình có đường dẫn cũ khi --go")
    a.add_argument("--bang", type=Path)
    a.add_argument("--so", type=int, default=200)
    a.add_argument("--mau", type=int, default=20)
    x = a.parse_args()
    if x.bam_go is not None and not x.go:
        a.error("--bam-go chỉ dùng khi --go")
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
        print(sua(goc, dich, x.cai, x.phan_xa, x.cau_hinh_chung, x.bam_go) or "Không đổi")


if __name__ == "__main__":
    try:
        main()
    except Exception as e:
        sys.exit(str(e))
