import subprocess
from pathlib import Path

# 1. Read TAILSCALE IP from .env (or fallback to `tailscale ip -4`)
tailscale_ip = None
env_path = Path(".env")

if env_path.exists():
    for line in env_path.read_text().splitlines():
        if line.startswith("TAILSCALE="):
            tailscale_ip = line.split("=", 1)[1].strip().strip('"').strip("'")
            break

if not tailscale_ip:
    tailscale_ip = subprocess.check_output(
        ["tailscale", "ip", "-4"], text=True
    ).strip()

# 2. Define the NGINX configuration template
nginx_config = f"""stream {{
    # OpenVPN UDP Proxy (Port 1194)
    server {{
        listen {tailscale_ip}:1194 udp;
        proxy_pass 127.0.0.1:1194;
        proxy_responses 1;
        proxy_timeout 60s;
    }}

    # SSH (Dropbear) TCP Proxy (Port 22)
    server {{
        listen {tailscale_ip}:22;
        proxy_pass 127.0.0.1:22;
        proxy_connect_timeout 5s;
        proxy_timeout 1h;
    }}
}}
"""

# 3. Write the config file and test syntax
conf_path = Path("/etc/nginx/streams-enabled/tailscale-app.conf")
conf_path.parent.mkdir(parents=True, exist_ok=True)
conf_path.write_text(nginx_config)

subprocess.run(["nginx", "-t"], check=True)

# 4. Reload NGINX if running, otherwise start via init.d
pid_file = Path("/run/nginx.pid")
nginx_running = (
    pid_file.exists()
    and (pid := pid_file.read_text().strip()).isdigit()
    and Path(f"/proc/{pid}").exists()
)

if nginx_running:
    subprocess.run(["/etc/init.d/nginx", "reload"], check=True)
    print(f"Reloaded NGINX: listening on {tailscale_ip}")
else:
    subprocess.run(["/etc/init.d/nginx", "start"], check=True)
    print(f"Started NGINX: listening on {tailscale_ip}")

# 5. Start OpenVPN if not already running
ovpn_running = subprocess.run(["pgrep", "-x", "openvpn"], capture_output=True).returncode == 0
if not ovpn_running:
    res = subprocess.run([
        "openvpn",
        "--config", "/etc/openvpn/server/server.conf",
        "--daemon",
        "--log", "/var/log/openvpn.log"
    ])
    if res.returncode != 0:
        log_path = Path("/var/log/openvpn.log")
        print("OpenVPN failed to start. Log output:")
        if log_path.exists():
            print(log_path.read_text())
        raise SystemExit(res.returncode)
    print("Started OpenVPN daemon")
else:
    print("OpenVPN is already running")

# 6. Start Dropbear SSH if not already running
dropbear_running = subprocess.run(["pgrep", "-x", "dropbear"], capture_output=True).returncode == 0
if not dropbear_running:
    subprocess.run(["/etc/init.d/dropbear", "start"], check=True)
    print("Started Dropbear SSH")
else:
    print("Dropbear SSH is already running")
