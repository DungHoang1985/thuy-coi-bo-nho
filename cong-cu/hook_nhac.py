"""UserPromptSubmit đồng bộ. Không in chẩn đoán, kể cả khi không nạp được module."""
import sys


def main():
    import json
    from pathlib import Path
    sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
    sys.path.insert(0, str(Path(__file__).resolve().parent))
    import nhac
    if sys.argv[1:] not in ([], ["--phan-xa"]):
        return
    raw = sys.stdin.buffer.read(65537)
    if len(raw) > 65536:
        return
    loi = nhac.xu_ly(nhac.doc_json(raw), bool(sys.argv[1:]))
    if loi:
        ra = {"hookSpecificOutput": {"hookEventName": "UserPromptSubmit", "additionalContext": loi}}
        sys.stdout.buffer.write(json.dumps(ra).encode("ascii"))
        sys.stdout.buffer.flush()


if __name__ == "__main__":
    try:
        main()
    except Exception:
        sys.stdout = None
