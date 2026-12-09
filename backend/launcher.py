"""CyberTrace desktop launcher: one double-click starts everything and opens CyberTrace in its own app window.
Started by CyberTrace.vbs (no black console windows). Closing the app window stops the backend and the local blockchain."""
import os, shutil, socket, subprocess, sys, time, urllib.request

HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.dirname(HERE)
FRONT = os.path.join(ROOT, "frontend"); CONTRACTS = os.path.join(ROOT, "contracts"); DATA = os.path.join(HERE, "data")
PORT = int(os.environ.get("CYBERTRACE_PORT", "8765")); URL = f"http://127.0.0.1:{PORT}"
NOWIN = getattr(subprocess, "CREATE_NO_WINDOW", 0)
LOG = os.path.join(DATA, "launcher.log")

def log(msg):
    try:
        os.makedirs(DATA, exist_ok=True)
        with open(LOG, "a", encoding="utf-8") as f: f.write(time.strftime("%Y-%m-%d %H:%M:%S ") + str(msg) + "\n")
    except OSError: pass

def port_open(port, host="127.0.0.1"):
    try:
        with socket.create_connection((host, port), timeout=0.5): return True
    except OSError: return False

def wait_http(url, seconds, tick=lambda: None):
    end = time.time() + seconds
    while time.time() < end:
        try:
            with urllib.request.urlopen(url, timeout=2) as r:
                if r.status == 200: return True
        except Exception: pass
        tick(); time.sleep(0.4)
    return False

def newest_mtime(folder, exts=(".ts", ".tsx", ".css", ".html", ".json", ".js")):
    m = 0
    for base, dirs, files in os.walk(folder):
        dirs[:] = [d for d in dirs if d not in ("node_modules", "dist", ".git")]
        for f in files:
            if f.endswith(exts): m = max(m, os.path.getmtime(os.path.join(base, f)))
    return m

def needs_build(front=FRONT):
    idx = os.path.join(front, "dist", "index.html")
    return not os.path.exists(idx) or newest_mtime(front) > os.path.getmtime(idx)

def find_browser():
    """Edge ships with Windows 10/11; Chrome is the fallback. Returns a path or None."""
    cands = []
    for var in ("PROGRAMFILES(X86)", "PROGRAMFILES", "LOCALAPPDATA"):
        b = os.environ.get(var)
        if b:
            cands += [os.path.join(b, "Microsoft", "Edge", "Application", "msedge.exe"), os.path.join(b, "Google", "Chrome", "Application", "chrome.exe")]
    cands += [shutil.which(x) for x in ("msedge", "chrome", "google-chrome", "chromium")]
    return next((c for c in cands if c and os.path.exists(c)), None)

def kill_tree(p):
    if p is None or p.poll() is not None: return
    try:
        if os.name == "nt": subprocess.run(["taskkill", "/PID", str(p.pid), "/T", "/F"], capture_output=True, creationflags=NOWIN)
        else: p.terminate()
    except Exception as e: log(f"kill failed: {e}")

class Splash:
    """Tiny status window; silently does nothing if Tk is unavailable."""
    def __init__(self):
        self.root = None
        try:
            import tkinter as tk
            self.root = tk.Tk(); self.root.title("CyberTrace"); self.root.geometry("380x110"); self.root.resizable(False, False)
            tk.Label(self.root, text="CyberTrace", font=("Segoe UI", 16, "bold")).pack(pady=(14, 2))
            self.var = tk.StringVar(value="Starting…"); tk.Label(self.root, textvariable=self.var, font=("Segoe UI", 10)).pack()
            self.root.update()
        except Exception: self.root = None
    def say(self, text):
        log(text)
        if self.root:
            try: self.var.set(text); self.root.update()
            except Exception: self.root = None
    def tick(self):
        if self.root:
            try: self.root.update()
            except Exception: self.root = None
    def close(self):
        if self.root:
            try: self.root.destroy()
            except Exception: pass
            self.root = None
    def error(self, text):
        self.close()
        try:
            import tkinter as tk; from tkinter import messagebox
            r = tk.Tk(); r.withdraw(); messagebox.showerror("CyberTrace could not start", text + f"\n\nDetails: {LOG}"); r.destroy()
        except Exception: pass

def run_poll(cmd, cwd, splash, timeout):
    """Run a command without a console window while keeping the splash responsive."""
    p = subprocess.Popen(cmd, cwd=cwd, shell=True, stdout=open(LOG, "a"), stderr=subprocess.STDOUT, creationflags=NOWIN)
    end = time.time() + timeout
    while p.poll() is None:
        if time.time() > end: kill_tree(p); return -1
        splash.tick(); time.sleep(0.2)
    return p.returncode

def main():
    sp = Splash(); procs = []
    try:
        py = os.path.join(HERE, ".venv", "Scripts", "python.exe")
        if not os.path.exists(py): py = os.path.join(HERE, ".venv", "bin", "python")          # non-Windows testing
        if not os.path.exists(py): return sp.error("Setup has not been run yet. Double-click setup.bat once, then open CyberTrace again.")
        if needs_build():
            if not os.path.isdir(os.path.join(FRONT, "node_modules")): return sp.error("Setup has not been run yet (frontend packages missing). Double-click setup.bat once.")
            sp.say("Preparing the dashboard (first start only, about a minute)…")
            if run_poll("npm run build", FRONT, sp, 600) != 0 or needs_build(): return sp.error("Building the dashboard failed. Check that Node.js is installed and setup.bat finished without errors.")
        if os.path.isdir(os.path.join(CONTRACTS, "node_modules")) and not port_open(8545):
            sp.say("Starting the local blockchain…")
            procs.append(subprocess.Popen("npx hardhat node", cwd=CONTRACTS, shell=True, stdout=open(LOG, "a"), stderr=subprocess.STDOUT, creationflags=NOWIN))
            end = time.time() + 60
            while not port_open(8545) and time.time() < end: sp.tick(); time.sleep(0.4)
            if port_open(8545):
                sp.say("Deploying the evidence contract…")
                run_poll("npx hardhat run scripts/deploy.js --network localhost", CONTRACTS, sp, 120)
            else: log("Hardhat did not start; the app will use the database hash chain.")
        if not wait_http(URL + "/api/health", 1):
            sp.say("Starting the CyberTrace engine…")
            procs.append(subprocess.Popen([py, "-m", "uvicorn", "app.main:app", "--host", "127.0.0.1", "--port", str(PORT)], cwd=HERE,
                                          stdout=open(LOG, "a"), stderr=subprocess.STDOUT, creationflags=NOWIN))
            if not wait_http(URL + "/api/health", 90, sp.tick): return sp.error("The backend did not start. Port %d may be blocked or in use." % PORT)
        sp.say("Opening CyberTrace…"); br = find_browser()
        if br:
            prof = os.path.join(DATA, "appwindow"); os.makedirs(prof, exist_ok=True)
            win = subprocess.Popen([br, f"--app={URL}", f"--user-data-dir={prof}", "--no-first-run", "--window-size=1400,900"])
            sp.close(); win.wait()                                   # closing the app window ends the session
        else:
            import webbrowser; webbrowser.open(URL); sp.close()
            import tkinter as tk
            r = tk.Tk(); r.title("CyberTrace is running"); r.geometry("340x90")
            tk.Label(r, text=f"CyberTrace is open in your browser ({URL}).\nClose this window to stop it.").pack(pady=18); r.mainloop()
    except Exception as e:
        log(f"launcher error: {type(e).__name__}: {e}"); sp.error(f"{type(e).__name__}: {e}")
    finally:
        for p in reversed(procs): kill_tree(p)

if __name__ == "__main__": main()
