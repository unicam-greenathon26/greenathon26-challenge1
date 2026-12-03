#!/usr/bin/env python3
"""Launch both SpadaTrace servers (Port 8000 RAG + Port 7426 3D Landing) and verify health."""
import json
import os
import subprocess
import sys
import time
import urllib.request

ROOT = os.path.dirname(os.path.abspath(__file__))


def wait_for_json(url: str, timeout_s: float = 10.0):
    deadline = time.time() + timeout_s
    while time.time() < deadline:
        try:
            with urllib.request.urlopen(url, timeout=2) as resp:
                if resp.status == 200:
                    return json.loads(resp.read().decode("utf-8"))
        except Exception:
            time.sleep(0.3)
    return None


def main():
    rag_proc = subprocess.Popen([sys.executable, os.path.join(ROOT, "rag_server.py")], cwd=ROOT)
    web_proc = subprocess.Popen([sys.executable, os.path.join(ROOT, "frontend", "serve.py")], cwd=ROOT)

    print("\nStarting Greenathon Twenty26 Demo Stack...", flush=True)
    rag_ok = wait_for_json("[http://127.0.0.1:8000/api/stats](http://127.0.0.1:8000/api/stats)")
    web_ok = wait_for_json("[http://127.0.0.1:7426/api/stats](http://127.0.0.1:7426/api/stats)")

    print("\n================ DEMO STATUS ================")
    print(f"  3D Story Landing Page : [http://127.0.0.1:7426](http://127.0.0.1:7426)  [{'LIVE' if web_ok else 'WAIT'}]")
    print(f"  Full RAG & Dashboard  : [http://127.0.0.1:8000](http://127.0.0.1:8000)  [{'LIVE' if rag_ok else 'WAIT'}]")
    if rag_ok:
        print(f"  Active Gemini Model   : {rag_ok.get('model', 'unknown')}")
    print("=============================================")
    print("Press Ctrl+C to stop both servers.\n", flush=True)

    try:
        while True:
            if rag_proc.poll() is not None or web_proc.poll() is not None:
                print("A server exited unexpectedly. Stopping both.", flush=True)
                break
            time.sleep(1)
    except KeyboardInterrupt:
        print("\nShutting down demo servers...", flush=True)
    finally:
        for p in (web_proc, rag_proc):
            if p.poll() is None:
                p.terminate()
                try:
                    p.wait(timeout=3)
                except Exception:
                    p.kill()


if __name__ == "__main__":
    main()