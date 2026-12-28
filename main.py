"""Sandbox entrypoint: copy PREDICTED.json to /output, byte-identical.

The live bot is bot.py; it runs on the entrant's own infrastructure
against predicted.gg paper forex markets. Nothing else written here
is scored.
"""
import hashlib
import json
import os
import shutil


def validate_receipt(path: str) -> None:
    """Fail loudly if the bind receipt is missing or malformed.

    The sandbox scores the copied PREDICTED.json, so a truncated or
    wrong file should error here instead of silently scoring zero.
    The copy itself stays byte-identical; this only reads the source.
    """
    if not os.path.isfile(path):
        raise FileNotFoundError(f"PREDICTED.json not found at {path}")
    if os.path.getsize(path) > 16384:
        raise ValueError("PREDICTED.json exceeds the 16384-byte bind limit")
    with open(path, "rb") as fh:
        payload = json.loads(fh.read().decode("utf-8"))
    missing = [key for key in ("handle", "order", "receipt") if key not in payload]
    if missing:
        raise ValueError(f"PREDICTED.json missing keys: {', '.join(missing)}")
    nonce = str(payload["order"].get("client_order_id", ""))
    if not nonce.startswith("mf1:") or len(nonce) != 44:
        raise ValueError("bind order client_order_id is not an mf1: nonce")
    if not payload["receipt"].get("signature"):
        raise ValueError("bind receipt has no signature")


def main() -> None:
    src = "/bot/PREDICTED.json" if os.path.exists("/bot/PREDICTED.json") else os.path.join(
        os.path.dirname(os.path.abspath(__file__)), "PREDICTED.json"
    )
    out_dir = "/output" if os.path.isdir("/output") else os.path.join(
        os.path.dirname(os.path.abspath(__file__)), "output"
    )
    validate_receipt(src)
    os.makedirs(out_dir, exist_ok=True)
    dest = os.path.join(out_dir, "PREDICTED.json")
    # Copy via a temp file in the same directory, then rename, so a
    # crash mid-copy never leaves a half-written receipt in /output.
    tmp = dest + ".tmp"
    shutil.copyfile(src, tmp)
    os.replace(tmp, dest)
    # The grader runs this twice and expects byte-identical output;
    # verify the copy hash matches the source before reporting done.
    def sha256(path: str) -> str:
        with open(path, "rb") as fh:
            return hashlib.sha256(fh.read()).hexdigest()

    if sha256(src) != sha256(dest):
        raise IOError("copied PREDICTED.json is not byte-identical to source")
    print(f"wrote {dest} ({os.path.getsize(dest)} bytes)")


if __name__ == "__main__":
    main()
