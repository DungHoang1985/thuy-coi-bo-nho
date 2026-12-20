"""Kiểm (CHỈ ĐỌC) thời hạn giữ phiên Claude Code: `cleanupPeriodDays` trong ~/.claude/settings.json.

    python -I -X utf8 dong-bo.py --kiem-giu-phien [SO_NGAY]   (mặc định 3650)

Mã này KHÔNG BAO GIỜ ghi settings.json, kể cả khi thiếu khóa: chỉ in cảnh báo để người sửa tay.
Phép thử `test_kho_drive.py::test_ma_khong_co_thao_tac_pha` quét tệp này: chỉ được mở tệp với chế độ "rb",
không có thao tác ghi, đổi tên, xóa.
"""
import json

KHOA = "cleanupPeriodDays"
MUC_MONG_MUON = 3650


def _doc(duong_dan):
    with open(duong_dan, "rb") as f:
        tho = f.read()
    o = json.loads(tho.decode("utf-8-sig"))
    if not isinstance(o, dict):
        raise ValueError("không phải đối tượng JSON")
    return o


def xem_thoi_han(duong_dan):
    """Giá trị cleanupPeriodDays hiện có (None nếu chưa đặt hoặc tệp không đọc được)."""
    try:
        return _doc(duong_dan).get(KHOA)
    except (OSError, ValueError):
        return None


def kiem_thoi_han(duong_dan, muc=MUC_MONG_MUON):
    """Trả {'gia_tri', 'dat': bool, 'canh_bao': str|None}. Chỉ đọc."""
    try:
        gia_tri = _doc(duong_dan).get(KHOA)
    except FileNotFoundError:
        return {"gia_tri": None, "dat": False,
                "canh_bao": f"chưa có {duong_dan}: Claude Code dùng mặc định 30 ngày, phiên cũ sẽ bị xóa. "
                            f"Thêm tay \"{KHOA}\": {muc}"}
    except (OSError, ValueError) as e:
        return {"gia_tri": None, "dat": False, "canh_bao": f"không đọc được {duong_dan}: {e}"}
    # bool là lớp con của int trong Python: True không phải số ngày
    if not isinstance(gia_tri, int) or isinstance(gia_tri, bool):
        return {"gia_tri": gia_tri, "dat": False,
                "canh_bao": f"{KHOA} = {gia_tri!r} không phải số nguyên. Sửa tay thành {muc}"}
    if gia_tri < muc:
        return {"gia_tri": gia_tri, "dat": False,
                "canh_bao": f"{KHOA} = {gia_tri} nhỏ hơn {muc}: phiên cũ hơn {gia_tri} ngày sẽ bị xóa. "
                            f"Sửa tay thành {muc}"}
    return {"gia_tri": gia_tri, "dat": True, "canh_bao": None}
