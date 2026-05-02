import os
import sys
import subprocess
import re

def kill_port(port: int):
    """
    Finds and forcefully kills any process listening on the specified port.
    Currently supports Windows via netstat and taskkill.
    """
    print(f"[*] Searching for processes running on port {port}...")

    try:
        # Run netstat to find the PID
        result = subprocess.run(
            ["netstat", "-ano"],
            capture_output=True,
            text=True,
            check=True
        )
        
        target_pid = None
        for line in result.stdout.splitlines():
            # Look for lines like: TCP    127.0.0.1:8000    0.0.0.0:0    LISTENING    12345
            if f":{port}" in line and "LISTENING" in line:
                parts = line.strip().split()
                if len(parts) >= 5:
                    target_pid = parts[-1]
                    break
                    
        if not target_pid:
            print(f"[OK] Port {port} is completely free. No zombie processes found.")
            return

        print(f"[WARNING] Found ghost process (PID: {target_pid}) clinging to port {port}.")
        print("[*] Terminating process...")

        # Run taskkill
        kill_result = subprocess.run(
            ["taskkill", "/F", "/PID", target_pid],
            capture_output=True,
            text=True
        )

        if kill_result.returncode == 0:
            print(f"[SUCCESS] Process {target_pid} has been neutralized. Port {port} is yours.")
        else:
            print(f"[FAILED] Could not kill process {target_pid}. Error:\n{kill_result.stderr}")

    except Exception as e:
        print(f"[ERROR] An unexpected error occurred: {e}")

if __name__ == "__main__":
    port_to_kill = 8000
    if len(sys.argv) > 1:
        try:
            port_to_kill = int(sys.argv[1])
        except ValueError:
            print("Usage: python kill_port.py [PORT_NUMBER]")
            sys.exit(1)
            
    kill_port(port_to_kill)
