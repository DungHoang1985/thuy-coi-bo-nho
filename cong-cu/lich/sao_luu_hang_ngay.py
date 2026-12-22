# -*- coding: utf-8 -*-
"""Precheck của lịch Orca «Sao lưu bộ nhớ hằng ngày», đặt ở <thuy-coi>/theo-doi/. Orca: mã 0 = gọi AI, mã khác = bỏ qua.
Vì vậy chỉ thoát 1 khi kiem_hang_ngay.py trả đúng 10 (đạt); hỏng, sập, thiếu tệp hay hết giờ đều thoát 0."""
import os
import subprocess
import sys

ma = 0
try:
    H = os.path.dirname(os.path.abspath(__file__))
    KHO = os.environ.get("BO_NHO_KHO") or "D:/thuy-coi-bo-nho"
    PY = [sys.executable, "-I", "-X", "utf8"]
    with open(os.path.join(H, "sao-luu.log"), "wb") as f:  # mở là xóa nhật ký cũ
        ma = int(subprocess.run(
            [*PY, os.path.join(os.path.dirname(H), "cho_may.py"), "--nhe", "--cho-phut", "3", "--toi-da-phut", "6",
             "--chay", "--", *PY, KHO + "/cong-cu/kiem_hang_ngay.py", "--bot",
             os.path.expanduser("~/.orca/bots/thuy-coi-2")],
            stdout=f, stderr=subprocess.STDOUT, timeout=570,
            creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0)).returncode == 10)
finally:
    os._exit(ma)
