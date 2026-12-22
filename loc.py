"""LUẬT LỌC: chỉ giữ lời anh Dũng gõ, bỏ mọi thứ do máy hoặc tác tử khác sinh ra.

Đổi luật thì tăng PHIEN_BAN_LUAT để lần chạy sau lập lại toàn bộ chỉ mục.

Theo bản ghi (xét trước khi đọc chữ):
  phu_tac_tu       tệp trong subagents/ hoặc isSidechain: lời giao giữa các tác tử
  meta             isMeta / tóm tắt nén (riêng tin Telegram của anh thì giữ)
  ket_qua_cong_cu  tool_result / toolUseResult
  chay_ngam        entrypoint sdk-cli, codex_exec: script gọi AI, không phải người gõ.
                   Trừ phiên công cụ API-CLI anh tự làm: mở bằng «[Phiên mới]… Câu của tôi:»
                   và thư mục không phải chỗ chạy thử (Temp, ket-qua-thu)
  nguon_may        origin không phải human/channel (task-notification, peer, coordinator...)
  luot_may         turnOrigin scheduled / task_notification / peer / host_synthetic...
  desktop_khong_nguon  claude-desktop luôn ghi origin=human cho người; thiếu là máy
Theo nội dung (sau khi gỡ phần bọc):
  bỏ <system-reminder>, khối [Orca: ...]/[Your ...] kèm <<<...>>>, thư tác tử «──── From:»
  (giữ lại lời anh bình luận/trả lời trên Item Orca nằm trong thư ORCA:ITEMS)
  giao_viec        lời giao cho worker, brief dispatch, điều phối nhắc
  phien_cache      tin [phien-cache]
  lich             lịch tự động (Automation, tự hẹn giờ)
  lenh             lệnh slash dựng sẵn, lệnh không kèm chữ
  he_thong         thông báo hệ thống khác (kể cả «Google setup started…» của Orca)
  phien_thu        câu dò «Một cộng một bằng mấy?» — CHỈ trong thư mục thử (phien-cache, Temp...)
Áp cho MỌI nguồn (orca, cli, desktop, codex) GIỐNG HỆT nhau: mọi luật nội dung ở trên, và lời mở đầu
  bằng tên bot («Thủy Còi…», «Điều phối…»). ƯU TIÊN KHÔNG MẤT LỜI ANH: không có trường cấu trúc nào tách
  lời anh với lời Thủy Còi gửi qua Orca (đều entrypoint=orca, turnOrigin=sdk, promptSource=sdk,
  rowSource=local), nên KHÔNG dò từ khóa tự do (PR #, kiểm mù, SHA... anh cũng gõ). Tên bot mở đầu chỉ bị
  loại khi có dấu hiệu CHẮC CHẮN của lời tác tử:
    - ngữ cảnh: phiên worker (đã nhận lời giao «You are a worker started by Orca» / «You are working inside
      Orca» / «=== TASK ===»): ở đó tên bot mở đầu là Thủy Còi nhắn worker. Mốc xét ở ĐẦU phần còn lại sau khi
      gỡ nhắc hệ thống và khối/thư Orca đứng trước (luật 10: lời mở bọc sau khối ngữ cảnh Orca vẫn nhận);
    - mẫu đầu tin cố định của Thủy Còi khi tự quyết/chuyển lời thay anh (_TEN_BOT_CHAC): «Thủy Còi quyết
      theo (toàn) quyền anh Dũng giao», «Thủy Còi (…, quyền anh Dũng giao)», «Thủy Còi chuyển lời anh Dũng (…»,
      «Điều phối nhắc:». Anh không tự gọi mình là «anh Dũng» trong những khuôn này; «Điều phối nhắc worker …»
      (không dấu hai chấm) là anh ra lệnh: GIỮ.
  Còn lại («Thủy Còi ơi, kiểm mù xong chưa em?», «Thủy Còi: cho anh biết PR #42 đã gộp chưa?») là anh gọi
  bot: GIỮ.
Thư tác tử: «[Agent mail…]» kèm «Subject:» / «──── From:» theo sau -> bỏ cả thân thư tới vạch đóng.
Đoạn dán (<pasted_content>): tháo lớp dán rồi áp lại TOÀN BỘ luật máy ở trên.
Lịch Orca (so nội dung với prompt lịch, ở chi_muc.py) chỉ áp cho tin không có bằng chứng người gõ
  (bang_chung_nguoi): claude-desktop có origin=human, hoặc tin kênh Telegram thì giữ dù trùng chữ.
"""
import os
import re

PHIEN_BAN_LUAT = 12

_DAU_KHOI = (
    "[Orca:", "[Orca rules update", "[Your ", "[You have ", "[Since your last message",
    "[For your information", "[This worker", "[To give this worker", "[Conversation context",
    "[Agent mail", "[Reply:", "[Payload:",
)
# theo sau dòng đầu là thân trần (cả tệp SOUL.md, lời giới thiệu bot), không có <<<>>>
_KHOI_THAN_TRAN = ("[Your SOUL.md", "[Orca rules update", "[Orca: you are in your first run")
_MO_DAU_BOT = re.compile(r"^Your name is [^\n]*SOUL\.md")
_HET_THAN_TRAN = re.compile(
    r"(or what your owner asks now\.|Start your first-run setup\.)\s*$|^- Don't ask how to check in")

_HE_THONG = (
    "<task-notification", "<local-command", "<agent-message", "<side-sessions-event",
    "<artifact", "<environment_context", "<user_instructions", "<cross-session",
    "[Request interrupted", "This session is being continued", "Background (from the session",
    "# AGENTS.md instructions", "[Conversation context", "Caveat: The messages below",
    "Base directory for this skill", "Continue where you left off", "Nhiệm vụ hệ thống (không phải",
    "Google setup started",
)
_LENH_DUNG_SAN = {
    "/compact", "/clear", "/model", "/resume", "/doctor", "/config", "/login", "/logout",
    "/usage", "/status", "/effort", "/fast", "/autocompact", "/auto-mode", "/remote-control",
    "/mcp", "/plugin", "/permissions", "/context", "/cost", "/exit", "/rename", "/goal",
}
# một ký tự lạ đứng đầu: `orca terminal send` đôi khi lặp phím đầu ("yYou have 1 ...")
_GIAO_VIEC = re.compile(
    r"^.?(You are a worker started by Orca|You are working inside Orca|"
    r"You have \d+ orchestration messages?|=== (TASK|CLI COMMANDS|SUB-DISPATCH) ===|"
    r"Anh Dũng (trả lời|nhắn) \(Thủy Còi|Orca restarted\. Resume|"
    r"Đọc và làm theo [^\n]{0,80}thuy-coi[/\\]giao-viec|Phiên thử [^\n]{0,80}([:.] [Cc]hỉ trả lời|\(workspace thử\):))"
)
# chỉ áp cho terminal (cli/codex): đầu lời giao việc dạng tiêu đề, không có tên bot
_TAC_TU_GO = re.compile(
    r"^Hạn mức (Codex|Claude) đã đặt lại|"
    r"^[^\n]{0,120}Đọc và làm theo [^\n]{0,80}thuy-coi[/\\]giao-viec"
)
_TIEU_DE_WORKER = re.compile(
    r"^(Kiểm mù( HẸP)? PR #|SOÁT PR #|XÁC NHẬN HẸP|Xác nhận hẹp |Review( vòng \d+)? PR #)"
)
# áp cho MỌI nguồn như nhau: tên bot mở đầu (một ký tự lạ đứng trước: lặp phím của orca terminal send)
_TEN_BOT_DAU = re.compile(r"^.?(Thủy Còi|Điều phối)\b")
# mẫu đầu tin CỐ ĐỊNH của tác tử, neo ở đầu tin (không dò từ khóa ở giữa tin)
_TEN_BOT_CHAC = re.compile(
    r"^.?(Thủy Còi (quyết theo (toàn )?quyền anh Dũng giao|chuyển lời anh Dũng \(|\([^)\n]{0,80}quyền anh Dũng giao\))"
    r"|Điều phối nhắc:)")


_LOI_GIAO_WORKER = re.compile(r"^.?(You are a worker started by Orca|You are working inside Orca|=== TASK ===)")


def tac_tu_ky_ten(chu, worker=False):
    """Lời tác tử mở đầu bằng tên bot: mẫu đầu tin cố định, hoặc trong phiên worker (cùng luật mọi nguồn)."""
    return bool(_TEN_BOT_CHAC.match(chu) or (worker and _TEN_BOT_DAU.match(chu)))


def la_loi_giao_worker(chu):
    """Tin mở phiên worker (sau đó tên bot mở đầu là lời Thủy Còi nhắn worker). Xét ĐẦU phần còn lại sau khi
    gỡ nhắc hệ thống và các khối/thư Orca đứng trước (lời mở có thể bị bọc sau một khối ngữ cảnh Orca); một
    đoạn trích nằm giữa thân lời người gõ thì không tính."""
    s = _NHAC.sub("", chu or "").lstrip()
    return bool(_LOI_GIAO_WORKER.match(s) or _LOI_GIAO_WORKER.match(go_boc(s)))
_CAU_THU = re.compile(r"^Một cộng một bằng mấy\?$")
_MOI_TRUONG_THU = re.compile(r"(?i)[/\\](Temp|ket-qua-thu|thu-lam-am|[\w.-]*phien-cache[\w.-]*)([/\\]|$)")
_LENH_GIT_BASH = re.compile(r"^C:/Program Files/Git/[\w-]+$")  # "/clear" bị Git Bash đổi thành đường dẫn


def _mau_lich(nha):
    # Chỉ nhận lịch của đúng hồ sơ đang chạy, kể cả tên có ký tự đặc biệt.
    goc = nha.replace("\\", "/").rstrip("/") + "/.orca"
    orca = r"[/\\]".join(re.escape(x) for x in goc.split("/"))
    return re.compile(
        r"^(<scheduled-task|Làm (đúng theo hướng dẫn|Đợt \d+) trong (tệp )?(automations/|"
        rf"(?i:{orca})(?=[/\\]|$))|Look around: find what is waiting)"
    )


_LICH = _mau_lich(os.path.expanduser("~"))
_HEN_GIO = re.compile(r"^\[Orca: it is \d{4}-\d\d-\d\dT[^\]]*the time you were asked to act at", re.M)
_CHAY_LICH = re.compile(r"^\[Orca sent this automation run", re.M)
_NHAC = re.compile(r"<system-reminder>.*?</system-reminder>", re.S)
_DAN = re.compile(r"<pasted_content[^>]*>(.*?)</pasted_content[^>]*>", re.S)
_KENH = re.compile(r"<channel [^>]*>(.*?)</channel>", re.S)
_ARGS = re.compile(r"<command-args>(.*?)</command-args>", re.S)
_TEN_LENH = re.compile(r"<command-name>\s*(.*?)\s*</command-name>", re.S)
_MO_PHIEN_API_CLI = "[Phiên mới] Trước khi trả lời"
_CAU_CUA_TOI = "\nCâu của tôi:\n"
_THU_MUC_THU = re.compile(r"[/\\](Temp|ket-qua-thu)([/\\]|$)", re.I)
_HET_HOI_THOAI_CU = "[End of prior conversation context."
_VACH = re.compile(r"^─{20,}\s*$")
_MUC_BO_NHO = re.compile(r"^(Added|Removed|Changed|New|Deleted):($| memory/)")


def _loi_anh_tren_item(thu):
    """Lời anh bình luận / trả lời câu hỏi trên Item, nằm trong thư ORCA:ITEMS."""
    if not thu or "From: ORCA:ITEMS" not in thu[0]:
        return []
    ra, i = [], 0
    while i < len(thu):
        dong = thu[i]
        if dong.startswith("- item ") and re.search(r": (commented|answered your question)\b", dong):
            if i + 1 < len(thu) and thu[i + 1].strip() == "<<<":
                j = i + 2
                than = []
                while j < len(thu) and thu[j].strip() != ">>>":
                    than.append(thu[j])
                    j += 1
                ra.append("\n".join(than).strip())
                i = j
        i += 1
    return [x for x in ra if x]


def _bo_than_tran(dong, i, chat=False):
    """Trả (dòng tiếp theo cần xét, lời người gõ nằm lẫn trong đoạn này)."""
    n = len(dong)
    j = i + 1
    while j < n and not dong[j].startswith(_DAU_KHOI + ("──── From:",)):
        j += 1
    het = [k for k in range(i, j) if _HET_THAN_TRAN.search(dong[k])]
    if het:
        return j, dong[het[-1] + 1:j]
    if chat:  # không có mốc hết thân: phần dưới chỉ là phỏng đoán, không làm chứng được
        return j, []
    if j < n:  # còn khối khác phía sau: lời người gõ (nếu có) nằm sau khối cuối
        return j, []
    # thân là phần cuối tin: giữ các đoạn cuối không phải gạch đầu dòng / tiêu đề
    doan = re.split(r"\n[ \t]*\n", "\n".join(dong[i + 1:]).strip())
    giu = []
    while len(doan) > 1 and not any(x.startswith(("- ", "#")) for x in doan[-1].split("\n")):
        giu.insert(0, doan.pop())
    return n, "\n\n".join(giu).split("\n") if giu else []


def _het_than(dong, j, la_bo_nho):
    """Bỏ thân <<<...>>> sau dòng đầu khối; khối bộ nhớ còn có các mục Added:/Removed:/New:."""
    n = len(dong)
    while j < n:
        s = dong[j].strip()
        if s == "<<<":
            sau = 0
            while j < n:
                s = dong[j].strip()
                sau += 1 if s == "<<<" else -1 if s == ">>>" else 0
                j += 1
                if sau == 0:
                    break
        elif la_bo_nho and _MUC_BO_NHO.match(s):
            j += 1
        else:
            break
    return j


def _bo_mo_dau(chu):
    """Cắt đoạn chép lại hội thoại cũ và danh sách tệp kèm của Codex, giữ phần sau cùng."""
    if chu.startswith("# Files mentioned by the user"):
        _, thay, sau = chu.partition("\n## My request")
        chu = sau.partition("\n")[2] if thay else ""
    _, thay, sau = chu.rpartition(_HET_HOI_THOAI_CU)
    if thay:  # bỏ nốt phần còn lại của dòng đóng ngoặc
        chu = sau.partition("]")[2]
    return chu.strip()


def _het_thu(dong, i):
    """Dòng vạch đóng thư. Thân thư có thể chứa vạch (khung hộp xin quyền), nên vạch đóng
    phải đứng trước một thư khác, một khối Orca hoặc hết tin; không có thì lấy vạch cuối."""
    cuoi = len(dong)
    for j in range(i + 1, len(dong)):
        if not _VACH.match(dong[j]):
            continue
        cuoi = j
        sau = next((x for x in dong[j + 1:] if x.strip()), "")
        if not sau or sau.lstrip().startswith(("──── From:",) + _DAU_KHOI):
            return j
    return cuoi


NGAT = "\x00"  # chỗ phần máy bị gỡ (chế độ chặt): trích đoạn không được nối qua


def go_boc(chu, chat=False):
    """Gỡ khối Orca và thư tác tử, trả về phần người gõ.

    chat (chỉ dùng để làm chứng, xem loi_orca): chỗ nào không chắc ranh giới phần máy thì BỎ thay vì giữ, và đặt
    NGAT vào chỗ đã gỡ. Mặc định thì ngược lại: thà giữ thừa còn hơn mất lời người dùng."""
    dong = _bo_mo_dau(chu.replace("\r\n", "\n")).split("\n")
    giu, i, n = [], 0, len(dong)
    while i < n:
        d = dong[i]
        if d.lstrip().startswith("──── From:"):
            j = _het_thu(dong, i)
            if chat:
                giu.append(NGAT)
            if not chat or any(x.startswith("Your owner ") for x in dong[i:j]):
                giu.extend(_loi_anh_tren_item(dong[i:j]))
            i = j + 1
            continue
        if d.startswith(_KHOI_THAN_TRAN) or _MO_DAU_BOT.match(d):
            i, loi = _bo_than_tran(dong, i, chat)
            giu.extend([NGAT] if chat else [])
            giu.extend(loi)
            continue
        if d.startswith(_DAU_KHOI):
            giu.extend([NGAT] if chat else [])
            j = i
            if not d.rstrip().endswith("]"):  # khối nhiều dòng
                k = i + 1
                while k < n and k - i < 60 and not dong[k].rstrip().endswith("]"):
                    k += 1
                if chat and not (k < n and k - i < 60):
                    break  # khối không thấy chỗ đóng
                j = k if k < n and k - i < 60 else i
            dau_than = j + 1
            j = _het_than(dong, j + 1, d.startswith(("[Your MEMORY", "[Your memory")))
            if d.startswith("[Agent mail"):  # tiêu đề thư đứng trước: bỏ cả Subject và thân thư
                k = next((x for x in range(j, n) if dong[x].strip()), n)
                if k < n and dong[k].lstrip().startswith("Subject:"):
                    j = _het_thu(dong, k) + 1
                elif chat and j == dau_than and k < n and not dong[k].lstrip().startswith("──── From:"):
                    break  # thư không rõ thân tới đâu
                # «──── From:» theo sau: để vòng chính xử lý (giữ lời anh trên thư ORCA:ITEMS)
            i = j
            continue
        giu.append(d)
        i += 1
    return "\n".join(giu).strip()


def _luat_may(chu, noi, cwd="", worker=False):
    """Luật theo nội dung áp cho phần chữ đã gỡ bọc. Trả tên luật hoặc None (là lời người)."""
    if chu.startswith("[phien-cache]") or chu[1:].startswith("[phien-cache]"):
        return "phien_cache"
    if chu.startswith(_HE_THONG):
        return "he_thong"
    if _LICH.match(chu) or _HEN_GIO.search(chu) or _CHAY_LICH.search(chu):
        return "lich"
    if _GIAO_VIEC.match(chu) or tac_tu_ky_ten(chu, worker):
        return "giao_viec"
    if _LENH_GIT_BASH.match(chu):
        return "lenh"
    if noi in ("cli", "codex") and (_TAC_TU_GO.match(chu) or (worker and _TIEU_DE_WORKER.match(chu))):
        return "giao_viec"
    if _CAU_THU.match(chu) and _MOI_TRUONG_THU.search(cwd or ""):
        return "phien_thu"
    return None


def loc_noi_dung(chu, noi, cwd="", worker=False, chat=False):
    """Trả (lời anh, None) hoặc (None, tên luật đã loại). `noi`: entrypoint; `cwd`: thư mục phiên;
    `worker`: phiên đã nhận lời giao worker (xem la_loi_giao_worker); `chat`: xem go_boc."""
    trang = " \t\r\n" + NGAT if chat else None
    chu = _NHAC.sub(f"\n{NGAT}\n" if chat else "", chu or "").strip(trang)
    if not chu:
        return None, "rong"
    kenh = _KENH.findall(chu)
    if kenh:
        chu = "\n".join(x.strip() for x in kenh).strip()
    if _HEN_GIO.search(chu) or _CHAY_LICH.search(chu):
        return None, "lich"
    chu = go_boc(chu, chat).strip(trang)
    if chu.startswith(_MO_PHIEN_API_CLI):
        chu = chu.partition(_CAU_CUA_TOI)[2].strip()
    if not chu:
        return None, "he_thong"
    if chu.lstrip().startswith(("<command-name>", "<command-message>")):
        ten = _TEN_LENH.search(chu)
        args = _ARGS.search(chu)
        ten = ten.group(1) if ten else ""
        args = args.group(1).strip() if args else ""
        if not args or ten in _LENH_DUNG_SAN:
            return None, "lenh"
        chu = f"{ten} {args}"
    luat = _luat_may(chu, noi, cwd, worker)
    if luat:
        return None, luat
    # anh dán kèm lời: chỉ lấy lời gõ; chỉ dán không: giữ đầu đoạn dán
    go = _DAN.sub(f"\n{NGAT}\n" if chat else " ", chu).strip(trang)
    if go:
        luat = _luat_may(go, noi, cwd, worker)
        if luat:
            return None, luat
        return go, None
    dan = "\n".join(x.strip() for x in _DAN.findall(chu)).strip()
    # tháo lớp dán rồi áp lại toàn bộ luật máy (dán lại lời giao, tin [phien-cache], thư tác tử...)
    dan = go_boc(_NHAC.sub("", dan).strip()) if dan else ""
    if not dan:
        return None, "rong"
    luat = _luat_may(dan, noi, cwd, worker)
    if luat:
        return None, luat
    return "[dán] " + dan[:2000], None


def la_tin_may(prompt):
    """Hook dùng cùng bộ gỡ bọc và luật nội dung với chỉ mục."""
    return la_loi_giao_worker(prompt) or loc_noi_dung(prompt, "cli")[0] is None


def _chu_cua(noi_dung):
    if isinstance(noi_dung, str):
        return noi_dung
    if isinstance(noi_dung, list):
        return "\n".join(b.get("text", "") for b in noi_dung
                         if isinstance(b, dict) and b.get("type") == "text")
    return ""


def mo_phien_api_cli(o):
    """Bản ghi mở phiên của công cụ API-CLI anh tự làm (người gõ dù chạy qua sdk-cli)."""
    return (o.get("type") == "user" and o.get("entrypoint") == "sdk-cli"
            and _chu_cua((o.get("message") or {}).get("content")).startswith(_MO_PHIEN_API_CLI)
            and not _THU_MUC_THU.search(o.get("cwd") or ""))


def bang_chung_nguoi(o):
    """Bản ghi có bằng chứng do người gõ (không chỉ dựa vào chữ): claude-desktop ghi origin=human
    cho người, tin kênh Telegram có origin=channel. Các nguồn khác (orca, cli) không phân biệt được."""
    nguon = ((o.get("attachment") or {}).get("origin") if o.get("type") == "attachment"
             else o.get("origin")) or {}
    kieu = nguon.get("kind")
    return kieu == "channel" or (o.get("entrypoint") == "claude-desktop" and kieu == "human")


def chu_tho_claude(o):
    """Chữ thô của bản ghi tin người dùng Claude (trước khi lọc)."""
    if o.get("type") == "attachment":
        return _chu_cua((o.get("attachment") or {}).get("prompt"))
    return _chu_cua((o.get("message") or {}).get("content"))


def loc_claude(o, la_phu=False, api_cli=False, worker=False, chat=False):
    """Một bản ghi jsonl của Claude Code -> (lời anh, None) | (None, luật).

    api_cli: phiên này đã có bản ghi mở đầu của công cụ API-CLI (xem mo_phien_api_cli)."""
    loai = o.get("type")
    dinh = o.get("attachment") or {}
    if loai == "attachment" and dinh.get("type") == "queued_command":
        if dinh.get("commandMode") == "task-notification":
            return None, "nguon_may"
        chu = _chu_cua(dinh.get("prompt"))
        nguon = dinh.get("origin") or {}
        meta = dinh.get("isMeta") or o.get("isMeta")
    elif loai == "user":
        noi_dung = (o.get("message") or {}).get("content")
        chu = _chu_cua(noi_dung)  # chỉ các khối text cùng cấp, không lấy chữ lồng trong kết quả
        co_ket_qua = isinstance(noi_dung, list) and any(
            isinstance(b, dict) and b.get("type") == "tool_result" for b in noi_dung)
        if (co_ket_qua and not chu.strip()) or (not co_ket_qua and o.get("toolUseResult") is not None):
            return None, "ket_qua_cong_cu"
        nguon = o.get("origin") or {}
        meta = o.get("isMeta")
    else:
        return None, "khong_phai_tin"
    if la_phu or o.get("isSidechain"):
        return None, "phu_tac_tu"
    kieu = nguon.get("kind")
    if o.get("isCompactSummary") or o.get("isVisibleInTranscriptOnly") or (meta and kieu != "channel"):
        return None, "meta"
    noi = o.get("entrypoint") or ""
    if noi == "sdk-cli" and not (api_cli or mo_phien_api_cli(o)):
        return None, "chay_ngam"
    if kieu and kieu not in ("human", "channel"):
        return None, "nguon_may"
    if o.get("turnOrigin") in ("scheduled", "task_notification", "peer", "host_synthetic",
                               "auto_continuation", "system") and kieu != "channel":
        return None, "luot_may"
    if noi == "claude-desktop" and kieu not in ("human", "channel"):
        return None, "desktop_khong_nguon"
    return loc_noi_dung(chu, noi, o.get("cwd") or "", worker, chat)


# dấu máy còn sót ở ĐẦU DÒNG sau khi gỡ: ranh giới phần máy không rõ, cả tin không làm chứng được
_SOT_MAY = re.compile(
    r"^[ \t]*(?:" + "|".join(re.escape(x) for x in _DAU_KHOI + _HE_THONG + (
        "──── From:", "Subject:", "<<<", ">>>", "[Orca", "[dán]", "[phien-cache]", "<system-reminder",
        "</system-reminder", "<pasted_content", "</pasted_content", "<scheduled-task", "<user-prompt-submit-hook",
        "You are a worker started by Orca", "You are working inside Orca"))
    + r"|=== [A-Z][A-Z -]+ ===|─{20,}|[A-Z]\w+(?::\S+)? hook (?:feedback|success|error|blocking|additional|stopped))",
    re.M)


def loi_orca(o, worker=False):
    """Phần chữ của một tin người dùng trong phiên Orca có THỂ là lời người gõ, hoặc None.

    Orca ghi lời chủ máy và lời máy gửi hộ cùng một dạng (entrypoint=orca, promptSource=sdk, không có origin), nên
    kết quả KHÔNG phải bằng chứng người gõ như bang_chung_nguoi. Bỏ phiên worker, đoạn dán và mọi phần máy nhận ra
    được trong tin; tin không tách sạch được thì bỏ cả."""
    if worker or o.get("entrypoint") != "orca" or bang_chung_nguoi(o):
        return None
    if o.get("type") == "user" and o.get("promptSource") != "sdk":
        return None
    chu, _ = loc_claude(o, chat=True)
    return None if not chu or _SOT_MAY.search(chu) else chu


def loc_codex(item, meta, worker=False):
    """item UserMessage của Codex + payload session_meta -> (lời anh, None) | (None, luật)."""
    if meta.get("thread_source") not in (None, "user"):
        return None, "phu_tac_tu"
    if meta.get("originator") == "codex_exec":
        return None, "chay_ngam"
    return loc_noi_dung(_chu_cua_codex(item.get("content")), "codex", meta.get("cwd") or "", worker)


def _chu_cua_codex(noi_dung):
    if not isinstance(noi_dung, list):
        return noi_dung or ""
    return "\n".join(b.get("text", "") for b in noi_dung if isinstance(b, dict) and b.get("text"))


# dấu của máy dùng cho tự kiểm sau khi lập chỉ mục (chi_muc.thong_ke): tin còn dấu này là lọt
_DAU_MAY = (
    "[Orca", "[Your ", "Your name is ", "## First run", "──── From:", "<system-reminder",
    "<task-notification", "[Agent mail", "Subject:", "[phien-cache]", "<pasted_content",
    "You are a worker started by Orca", "You are working inside Orca", "Google setup started",
)


def dau_may(goc):
    """Tin đã lưu còn mang dấu máy sinh không (tự kiểm, độc lập với đường lọc chính)."""
    s = goc[len("[dán] "):] if goc.startswith("[dán] ") else goc
    s = s.lstrip()
    return s.startswith(_DAU_MAY) or s[1:].startswith(_DAU_MAY) or tac_tu_ky_ten(s)
