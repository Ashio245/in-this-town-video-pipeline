#!/usr/bin/env python3
"""Drive the owner's existing Arc browser tabs via AppleScript.

Arc only exposes `execute javascript` on the active tab, so this module selects
the requested tab (found by URL substring), runs the script, and optionally
restores the tab that was active before the call.

Usage:
  python scripts/arc_browser.py list
  python scripts/arc_browser.py active
  python scripts/arc_browser.py exec <url-substring> <js-file>
"""

from __future__ import annotations

import subprocess
import sys
import tempfile
from pathlib import Path

LIST_SCRIPT = """
on run argv
    tell application "Arc"
        set outText to ""
        repeat with wi from 1 to count of windows
            repeat with ti from 1 to (count of tabs of window wi)
                try
                    set u to URL of tab ti of window wi
                    set t to name of tab ti of window wi
                    set outText to outText & wi & "\\t" & ti & "\\t" & u & "\\t" & t & "\\n"
                end try
            end repeat
        end repeat
        return outText
    end tell
end run
"""

ACTIVE_SCRIPT = """
on run argv
    tell application "Arc"
        return URL of active tab of window 1 as text
    end tell
end run
"""

EXEC_SCRIPT = """
on run argv
    set jsPath to item 1 of argv
    set matchText to item 2 of argv
    set restoreURL to item 3 of argv
    set jsCode to read (POSIX file jsPath) as «class utf8»
    tell application "Arc"
        set targetIndex to 0
        set targetWindow to 1
        repeat with wi from 1 to count of windows
            repeat with ti from 1 to count of tabs of window wi
                try
                    if (URL of tab ti of window wi) contains matchText then
                        set targetIndex to ti
                        set targetWindow to wi
                        exit repeat
                    end if
                end try
            end repeat
            if targetIndex is not 0 then exit repeat
        end repeat
        if targetIndex is 0 then return "TAB_NOT_FOUND"
        select (tab targetIndex of window targetWindow)
        delay 0.6
        tell active tab of window targetWindow
            set r to execute javascript jsCode
        end tell
        if restoreURL is not "" then
            try
                repeat with ri from 1 to count of tabs of window targetWindow
                    if (URL of tab ri of window targetWindow) is restoreURL then
                        select (tab ri of window targetWindow)
                        exit repeat
                    end if
                end repeat
            end try
        end if
        if r is missing value then return ""
        return r as text
    end tell
end run
"""


def _run(script: str, args: list[str], timeout: int = 180) -> str:
    with tempfile.NamedTemporaryFile("w", suffix=".applescript", delete=False) as handle:
        handle.write(script)
        script_path = handle.name
    try:
        proc = subprocess.run(
            ["osascript", script_path, *args],
            capture_output=True,
            text=True,
            timeout=timeout,
        )
    finally:
        Path(script_path).unlink(missing_ok=True)
    if proc.returncode != 0:
        raise RuntimeError(proc.stderr.strip() or f"osascript failed ({proc.returncode})")
    return proc.stdout


def list_tabs() -> list[dict[str, str]]:
    rows = []
    for line in _run(LIST_SCRIPT, []).splitlines():
        parts = line.split("\t")
        if len(parts) == 4:
            rows.append({"window": parts[0], "tab": parts[1], "url": parts[2], "title": parts[3]})
    return rows


def active_url() -> str:
    return _run(ACTIVE_SCRIPT, []).strip()


def exec_js(url_substring: str, js: str, restore: bool = True, timeout: int = 180) -> str:
    restore_url = active_url() if restore else ""
    with tempfile.NamedTemporaryFile("w", suffix=".js", delete=False, encoding="utf-8") as handle:
        handle.write(js)
        js_path = handle.name
    try:
        return _run(EXEC_SCRIPT, [js_path, url_substring, restore_url], timeout=timeout)
    finally:
        Path(js_path).unlink(missing_ok=True)


if __name__ == "__main__":
    if len(sys.argv) < 2:
        raise SystemExit(__doc__)
    command = sys.argv[1]
    if command == "list":
        for row in list_tabs():
            print(f"{row['window']}\t{row['tab']}\t{row['url']}\t{row['title']}")
    elif command == "active":
        print(active_url())
    elif command == "exec":
        print(exec_js(sys.argv[2], Path(sys.argv[3]).read_text(encoding="utf-8")))
    else:
        raise SystemExit(__doc__)
