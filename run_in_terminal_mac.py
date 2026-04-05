#!/usr/bin/env python3
"""
Native messaging host for Select → Run in Terminal (macOS).
"""

import sys
import struct
import json
import subprocess
import re

# ── Protocol ──────────────────────────────────────────────────────────────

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

def esc(s):
    return s.replace('\\', '\\\\').replace('"', '\\"')

def run_applescript(script):
    result = subprocess.run(
        ['osascript', '-e', script],
        capture_output=True, text=True, timeout=8
    )
    return result.stdout.strip(), result.returncode

# ── Get cwd from tty ───────────────────────────────────────────────────────

def get_cwd_for_tty(tty):
    """Given /dev/ttys009, return the cwd of the shell process on that tty."""
    try:
        # Find PID of shell on this tty via lsof
        result = subprocess.run(
            ['lsof', tty],
            capture_output=True, text=True, timeout=5
        )
        pid = None
        for line in result.stdout.splitlines():
            parts = line.split()
            # Look for zsh/bash/fish/sh process
            if len(parts) >= 2 and parts[0] in ('zsh', 'bash', 'fish', 'sh', 'dash'):
                pid = parts[1]
                break

        if not pid:
            return None

        # Get cwd of that PID
        result2 = subprocess.run(
            ['lsof', '-a', '-p', pid, '-d', 'cwd', '-Fn'],
            capture_output=True, text=True, timeout=5
        )
        for line in result2.stdout.splitlines():
            if line.startswith('n'):
                return line[1:]  # strip leading 'n'
    except Exception:
        pass
    return None

def shorten_path(path):
    """Replace /Users/username with ~ for display."""
    if not path:
        return None
    home_pattern = re.compile(r'^/Users/[^/]+')
    return home_pattern.sub('~', path)

# ── List terminals ─────────────────────────────────────────────────────────

def list_terminals():
    script = '''
tell application "Terminal"
    set output to ""
    repeat with w in windows
        set winID to id of w
        set tabCount to count of tabs of w
        repeat with t from 1 to tabCount
            try
                set theTab to tab t of w
                set isBusy to busy of theTab
                set ttyPath to tty of theTab
                if isBusy then
                    set freeStr to "false"
                else
                    set freeStr to "true"
                end if
                set output to output & winID & ":" & t & "|" & ttyPath & "|" & freeStr & linefeed
            end try
        end repeat
    end repeat
    return output
end tell
'''
    out, _ = run_applescript(script)
    terminals = []
    for line in out.splitlines():
        line = line.strip()
        if not line:
            continue
        parts = line.split('|')
        if len(parts) != 3:
            continue
        tid, tty, free_str = parts
        is_free = free_str.strip() == 'true'

        # Get cwd for display name
        cwd = get_cwd_for_tty(tty.strip())
        display = shorten_path(cwd) or tty.strip()

        terminals.append({
            'id': tid.strip(),
            'name': display,
            'free': is_free
        })
    return terminals

# ── Run command ────────────────────────────────────────────────────────────

def run_in_new_terminal(command):
    script = f'''
tell application "Terminal"
    do script "{esc(command)}"
end tell
'''
    run_applescript(script)

def run_in_tab(win_id, tab_index, command):
    script = f'''
tell application "Terminal"
    repeat with w in windows
        if id of w = {win_id} then
            try
                do script "{esc(command)}" in tab {tab_index} of w
            end try
            return
        end if
    end repeat
end tell
'''
    run_applescript(script)

def build_sudo_command(command, password):
    cmd = command.strip()
    if cmd.lower().startswith('sudo '):
        cmd_body = cmd[5:]
    else:
        cmd_body = cmd
    return f'echo "{esc(password)}" | sudo -S {cmd_body}'

# ── Main ───────────────────────────────────────────────────────────────────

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

    password = msg.get('password')
    terminal_id = msg.get('terminalId')

    if password:
        command = build_sudo_command(command, password)

    try:
        if terminal_id and ':' in str(terminal_id):
            win_id, tab_index = terminal_id.split(':', 1)
            run_in_tab(int(win_id), int(tab_index), command)
        else:
            run_in_new_terminal(command)
        send_message({'status': 'executed', 'command': command})
    except Exception as e:
        send_message({'status': 'error', 'message': str(e)})

if __name__ == '__main__':
    main()