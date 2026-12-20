"""Git helpers for /git, /diff, /commit, /review (Claude Code-style code workflow)."""
import shutil
import subprocess

_NW = getattr(subprocess, "CREATE_NO_WINDOW", 0)


def _git(kok, *args, sn=30, hata=False):
    if not shutil.which("git"):
        return 127, "git is not installed"
    try:
        r = subprocess.run(["git", "-C", kok, *args], capture_output=True, text=True, encoding="utf-8", errors="replace",
                           timeout=sn, creationflags=_NW)
        return r.returncode, (r.stdout or "") + (r.stderr if (r.returncode and hata) else "")
    except Exception as e:  # noqa
        return 1, str(e)


def depo_mu(kok):
    k, o = _git(kok, "rev-parse", "--is-inside-work-tree")
    return k == 0 and o.strip() == "true"


def durum(kok):
    if not depo_mu(kok):
        return None
    _, dal = _git(kok, "symbolic-ref", "--short", "HEAD")
    _, st = _git(kok, "status", "--short")
    _, log = _git(kok, "log", "--oneline", "-n", "5")
    return dal.strip(), st.rstrip(), log.rstrip()


def fark(kok, sinir=14000):
    """Staged + unstaged changes (and the names of new files). -> (text, truncated)"""
    kod, d1 = _git(kok, "diff", "HEAD", "--no-color")
    if kod or not d1.strip():  # no commits yet, or nothing tracked changed
        _, d1 = _git(kok, "diff", "--cached", "--no-color")
        _, d2 = _git(kok, "diff", "--no-color")
        d1 += d2
    _, yeni = _git(kok, "ls-files", "--others", "--exclude-standard")
    metin = d1
    if yeni.strip():
        metin += "\n# New untracked files:\n" + yeni
    return (metin[:sinir], len(metin) > sinir)


def commit(kok, mesaj):
    k, o = _git(kok, "add", "-A", hata=True)
    if k:
        return False, o
    k, o = _git(kok, "commit", "-m", mesaj, hata=True)
    return k == 0, o.strip()


def ilkle(kok):
    return _git(kok, "init")
