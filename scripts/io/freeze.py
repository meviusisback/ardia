import collections, os, subprocess, sys, threading, time
from pathlib import Path
import lab
mode, minutes = sys.argv[1], float(sys.argv[2])
t0 = time.time(); at = lambda: f"{time.time() - t0:6.1f}s"
def say(*a): print("IO", at(), *a, flush=True)
lab.PAGE = lab.PAGE.replace("</script>", ";let f0=0;(function r(){f0++;requestAnimationFrame(r)})();setInterval(()=>{if(f0&&document.visibilityState=='visible'){f0=0;fetch('/log?p='+me+'&w=raf',{keepalive:true})}},400);</script>")
L = lab.Lab(mode)
env = {}
if mode == "disk": env = {"LD_PRELOAD": str(lab.ROOT / "slow.so"), "SLOW_LOG": str(L.out / "slow.log")}
L.launch(env); s = L.seat(0)
def cmd(p):
    try: return Path(f"/proc/{p}/cmdline").read_bytes().replace(b"\0", b" ").decode(errors="replace")
    except OSError: return ""
group = [int(p) for p in os.listdir("/proc") if p.isdigit() and "ardia" in cmd(p) and "--type=" not in cmd(p) and "python" not in cmd(p) and "bash" not in cmd(p)[:20]]
pid = max(group, key=lambda p: int(Path(f"/proc/{p}/statm").read_text().split()[1])); say("main process", pid, cmd(pid)[:120])
stop = False; worst = collections.defaultdict(float); stacks = 0
def root(p): return subprocess.run(["sudo", "cat", p], capture_output=True, text=True).stdout
def stack():
    r = subprocess.run(["sudo", "timeout", "20", "eu-stack", "-1", "-m", "-n", "70", "-p", str(pid)], capture_output=True, text=True)
    return "\n".join(l[:230] for l in (r.stdout + r.stderr[-400:]).splitlines())
def watch():
    global stacks
    base = f"/proc/{pid}/task/{pid}"; last = None; since = time.time(); cpu0 = 0; taken = False; idle = set()
    helper = subprocess.Popen(["sudo", "sh", "-c", f"while read x; do cat {base}/syscall 2>/dev/null || echo gone; done"], stdin=subprocess.PIPE, stdout=subprocess.PIPE, text=True, bufsize=1)
    def look():
        st = Path(base + "/stat").read_text().rsplit(")", 1)[1].split(); switches = Path(base + "/status").read_text().split("\nvoluntary_ctxt_switches:")[1].split()[0]
        helper.stdin.write("\n"); sc = helper.stdout.readline().split() or ["?"]
        return st[0], switches, sc[0], sc[-2] if len(sc) > 2 else sc[0], int(st[11]) + int(st[12])
    while not stop:
        try: state, switches, number, sp, cpu = look()
        except (OSError, IndexError): say("MAIN PROCESS GONE"); return
        now = time.time(); key = (switches, sp)
        if key != last:
            if taken: say(f"MAIN THREAD FREE after {now - since:.1f}s"); worst[number] = max(worst[number], now - since); taken = False
            last, since, cpu0 = key, now, cpu
        held = now - since
        if held > 1.2 and not taken and sp not in idle and number not in ("232", "281", "441") and stacks < 40:
            text = stack(); frames = [l for l in text.splitlines() if l.startswith("#")]
            if len(frames) <= 18 and any("g_main_context_iteration" in f for f in frames[:4]) and "ChromeMain" in text: idle.add(sp)
            else:
                taken = True; stacks += 1; say(f"MAIN THREAD HELD {held:.1f}s state={state} syscall={number} cpu_ticks={cpu - cpu0}"); print(text, flush=True)
            try: after = look(); last = (after[1], after[3]) if after[3] == sp or state == "R" else last
            except (OSError, IndexError): pass
        time.sleep(.2)
threading.Thread(target=watch, daemon=True).start()
def gpu(): return sorted(int(p) for p in os.listdir("/proc") if p.isdigit() and "--type=gpu-process" in cmd(p))
def frames():
    known = gpu(); say("gpu process", known, cmd(known[0])[:400] if known else ""); quiet = False
    while not stop:
        time.sleep(.5); seen = gpu()
        if seen != known: say("GPU PROCESS CHANGED", known, "->", seen); known = seen
        beats = [t for a, b, t in L.logs[-400:] if b == "raf"]; age = time.monotonic() - beats[-1] if beats else 0
        if age > 2.5 and not quiet: quiet = True; say(f"NO PAGE DRAWS for {age:.1f}s, tabs", len(L.tabs()))
        elif quiet and age < 1: quiet = False; say(f"PAGES DRAW AGAIN after {beats[-1] - max([t for t in beats if t < beats[-1] - 1.5] or [beats[0]]):.1f}s")
threading.Thread(target=frames, daemon=True).start()
lat = collections.defaultdict(list)
def timed(name, f):
    a = time.time()
    try: f()
    except Exception as e: say("FAILED", name, type(e).__name__, str(e)[:120])
    d = time.time() - a; lat[name].append(d)
    if d > 3: say(f"SLOW {name} {d:.1f}s")
n = 0; end = t0 + minutes * 60; beat = 0
while time.time() < end:
    n += 1; p = f"p{n}"
    timed("status", lambda: L.call("status"))
    timed("tab", lambda: L.open(p))
    def page():
        k = L.count(p, "input"); s.click(520, 90); s.type("abc"); L.wait(lambda: L.count(p, "input") > k, 25, "page input")
    timed("page-type", page)
    def copy(): s.key("ctrl", "a"); s.key("ctrl", "c"); time.sleep(.2); s.key("ctrl", "l"); time.sleep(.3); s.key("ctrl", "v"); time.sleep(.3); s.key("esc"); s.key("esc"); L.call("status")
    timed("copy-paste-bar", copy)
    def nav(): s.key("ctrl", "l"); time.sleep(.4); s.type(f"127.0.0.1:{L.port}/q{n}"); s.key("ret"); L.wait(lambda: L.count(f"q{n}", "load"), 30, "navigate")
    timed("bar-navigate", nav)
    if n % 6 == 0:
        for _ in range(4): s.key("ctrl", "w"); time.sleep(.3)
        timed("after-close", lambda: L.call("status"))
    if time.time() - beat > 60: beat = time.time(); say("alive, rounds", n, "tabs", len(L.tabs()))
    time.sleep(5)
stop = True; time.sleep(.5)
say("DONE rounds", n); [say(f"latency {k}: n={len(v)} median={sorted(v)[len(v)//2]:.2f}s max={max(v):.2f}s") for k, v in lat.items()]
say("longest non-idle holds by syscall", dict(worst))
L.shot("end"); L.close()
