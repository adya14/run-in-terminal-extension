#!/usr/bin/env python3
"""
Native messaging host for Select → Run in Terminal (Windows).
Handles:
  - list_terminals: enumerate free Windows Terminal / cmd windows
  - run command: execute in existing or new terminal without stealing focus
"""

import sys
import struct
import json
import subprocess
import os
import ctypes

# ── Protocol helpers ──────────────────────────────────────────────────────

def read_message():
    raw = sys.stdin.buffer.read(4)
    if len(raw) < 4:
        return None
    length = struct.unpack('<I', raw)[0]
    data = sys.stdin.buffer.read(length)
    return json.loads(data.decode('utf-8'))

def send_message(obj):
    encoded = json.dumps(obj).encode('utf-8')
    sys.stdout.buffer.write(struct.pack('<I', len(encoded)))
    sys.stdout.buffer.write(encoded)
    sys.stdout.buffer.flush()

# ── Terminal helpers (Windows) ────────────────────────────────────────────

def list_terminals():
    """
    Use tasklist + wmic to find cmd.exe / powershell.exe processes
    that appear to be sitting idle (no child processes).
    Returns list of {id, name, free} dicts.
    Note: Windows doesn't expose terminal "busy" state easily;
    we approximate by checking if the process has no child processes.
    """
    try:
        result = subprocess.run(
            ['wmic', 'process', 'where',
             '(name="cmd.exe" or name="powershell.exe" or name="pwsh.exe")',
             'get', 'ProcessId,ParentProcessId,Name'],
            capture_output=True, text=True, timeout=5
        )
        terminals = []
        lines = result.stdout.strip().splitlines()
        if len(lines) < 2:
            return []

        # Collect all PIDs and their parents
        procs = []
        for line in lines[1:]:
            parts = line.split()
            if len(parts) >= 3:
                name, pid, ppid = parts[0], parts[1], parts[2]
                procs.append({'name': name, 'pid': pid, 'ppid': ppid})

        all_pids = {p['pid'] for p in procs}
        # A process is "free" (at a prompt) if no other process in this list has it as parent
        parent_pids = {p['ppid'] for p in procs}

        for i, proc in enumerate(procs):
            is_free = proc['pid'] not in parent_pids
            terminals.append({
                'id': proc['pid'],
                'name': f"{proc['name']} (PID {proc['pid']})",
                'free': is_free
            })
        return terminals
    except Exception:
        return []

def run_in_new_terminal(command, password=None):
    """Open a new cmd window minimized and run the command."""
    if password:
        # For Windows elevation, we use runas or gsudo if available
        # Try gsudo first (a popular sudo for Windows), fall back to runas
        cmd = f'gsudo cmd /c "{command}"'
        try:
            subprocess.Popen(
                ['cmd', '/c', 'start', '/min', 'gsudo', 'cmd', '/k', command],
                creationflags=subprocess.CREATE_NEW_CONSOLE | subprocess.CREATE_NO_WINDOW,
                shell=True
            )
            return
        except Exception:
            pass
        # Fallback: use PowerShell Start-Process with elevation
        ps_cmd = (
            f"Start-Process cmd -ArgumentList '/k {command}' "
            f"-Verb RunAs -WindowStyle Minimized"
        )
        subprocess.Popen(
            ['powershell', '-Command', ps_cmd],
            creationflags=subprocess.CREATE_NO_WINDOW
        )
    else:
        # Open minimized, don't steal focus
        subprocess.Popen(
            ['cmd', '/k', command],
            creationflags=subprocess.CREATE_NEW_CONSOLE,
            # SW_SHOWMINNOACTIVE = 7
            startupinfo=_minimized_startupinfo()
        )

def run_in_existing_terminal(pid, command):
    """
    Send keystrokes to an existing cmd window by PID using AutoHotkey if available,
    otherwise fall back to opening a new terminal.
    """
    # Try AutoHotkey
    ahk_path = _find_ahk()
    if ahk_path:
        ahk_script = f'''
#NoTrayIcon
SetTitleMatchMode, 2
WinActivate, ahk_pid {pid}
WinWaitActive, ahk_pid {pid},,1
Send, {command}`n
'''
        tmpfile = os.path.join(os.environ.get('TEMP', 'C:\\Temp'), 'rit_ahk.ahk')
        with open(tmpfile, 'w') as f:
            f.write(ahk_script)
        subprocess.Popen([ahk_path, tmpfile], creationflags=subprocess.CREATE_NO_WINDOW)
    else:
        # Fallback: new terminal
        run_in_new_terminal(command)

def _minimized_startupinfo():
    si = subprocess.STARTUPINFO()
    si.dwFlags = subprocess.STARTF_USESHOWWINDOW
    si.wShowWindow = 7  # SW_SHOWMINNOACTIVE
    return si

def _find_ahk():
    """Try to locate AutoHotkey executable."""
    candidates = [
        r'C:\Program Files\AutoHotkey\AutoHotkey.exe',
        r'C:\Program Files (x86)\AutoHotkey\AutoHotkey.exe',
    ]
    for c in candidates:
        if os.path.exists(c):
            return c
    return None

# ── Main ──────────────────────────────────────────────────────────────────

def main():
    msg = read_message()
    if not msg:
        send_message({'status': 'error', 'message': 'No message received'})
        return

    if msg.get('action') == 'list_terminals':
        terminals = list_terminals()
        send_message({'status': 'ok', 'terminals': terminals})
        return

    command = msg.get('command', '').strip()
    if not command:
        send_message({'status': 'error', 'message': 'No command provided'})
        return

    password = msg.get('password')  # used to signal elevation needed
    terminal_id = msg.get('terminalId')

    try:
        if terminal_id:
            run_in_existing_terminal(terminal_id, command)
        else:
            run_in_new_terminal(command, password=password)
        send_message({'status': 'executed', 'command': command})
    except Exception as e:
        send_message({'status': 'error', 'message': str(e)})

if __name__ == '__main__':
    main()