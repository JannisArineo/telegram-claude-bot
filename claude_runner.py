import asyncio
import os

# Absolute Pfade — kein PATH nötig
NODE_EXE  = r"C:\Program Files\nodejs\node.exe"
CLAUDE_JS = r"C:\Users\User\AppData\Roaming\npm\node_modules\@anthropic-ai\claude-code\cli.js"

# Standard-Arbeitsverzeichnis
DEFAULT_WORKDIR = r"C:\Users\User\Desktop\Projects"

# Aktives Arbeitsverzeichnis pro User (user_id → path)
working_dirs: dict[int, str] = {}


def get_workdir(user_id: int) -> str:
    return working_dirs.get(user_id, DEFAULT_WORKDIR)


def set_workdir(user_id: int, path: str) -> bool:
    """Setzt das Arbeitsverzeichnis. Gibt False zurück wenn Pfad nicht existiert."""
    if os.path.isdir(path):
        working_dirs[user_id] = path
        return True
    return False


async def ask_claude(prompt: str, user_id: int, timeout: int = 300) -> str:
    """
    Ruft Claude Code CLI mit vollem Zugriff auf.
    Arbeitet im konfigurierten Verzeichnis des Users.
    """
    workdir = get_workdir(user_id)

    cmd = [
        NODE_EXE, CLAUDE_JS,
        "--print",
        "--dangerously-skip-permissions",
        prompt,
    ]

    try:
        proc = await asyncio.create_subprocess_exec(
            *cmd,
            stdout=asyncio.subprocess.PIPE,
            stderr=asyncio.subprocess.PIPE,
            cwd=workdir,
        )

        try:
            stdout, stderr = await asyncio.wait_for(
                proc.communicate(),
                timeout=timeout,
            )
        except asyncio.TimeoutError:
            proc.kill()
            return "⏱ Timeout — Aufgabe hat zu lange gedauert."

        if proc.returncode != 0:
            err = stderr.decode("utf-8", errors="replace").strip()
            # Auch bei Fehlercode kann stdout nützliche Infos haben
            out = stdout.decode("utf-8", errors="replace").strip()
            if out:
                return out
            return f"❌ Fehler:\n{err}"

        answer = stdout.decode("utf-8", errors="replace").strip()
        return answer if answer else "_(Keine Ausgabe)_"

    except FileNotFoundError:
        return "❌ node.exe nicht gefunden unter:\n`C:\\Program Files\\nodejs\\node.exe`"
    except Exception as exc:
        return f"❌ Unerwarteter Fehler: {exc}"


async def check_claude_available() -> bool:
    try:
        proc = await asyncio.create_subprocess_exec(
            NODE_EXE, CLAUDE_JS, "--version",
            stdout=asyncio.subprocess.PIPE,
            stderr=asyncio.subprocess.PIPE,
        )
        await asyncio.wait_for(proc.communicate(), timeout=10)
        return proc.returncode == 0
    except Exception:
        return False
