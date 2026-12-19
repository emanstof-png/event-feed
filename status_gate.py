"""status_gate.py BASE_REF: fail when code changed and STATUS.md did not.
Run by the Check workflow on every pull request. Code = .py files, workflows, readers/, preferences.json."""
import subprocess, sys

def is_code(path):
    return (path.endswith(".py") or path.startswith(".github/workflows/")
            or path.startswith("readers/") or path == "preferences.json")

def verdict(files):
    code = [f for f in files if is_code(f)]
    if code and "STATUS.md" not in files:
        return "FAIL: code changed but STATUS.md did not: " + ", ".join(code[:8])
    return "OK"

if __name__ == "__main__":
    base = sys.argv[1] if len(sys.argv) > 1 else "origin/main"
    out = subprocess.run(["git", "diff", "--name-only", f"{base}...HEAD"], capture_output=True, text=True, check=True)
    v = verdict([l.strip() for l in out.stdout.splitlines() if l.strip()])
    print(v)
    sys.exit(0 if v == "OK" else 1)
