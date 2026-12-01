import os
import secrets
import sys
import paramiko


VPS_HOST = os.environ.get('VPS_HOST', '217.216.86.100')
VPS_PORT = int(os.environ.get('VPS_PORT', '22'))
VPS_USER = os.environ.get('VPS_USER', 'root')
VPS_PASSWORD = os.environ.get('VPS_PASSWORD')
APP_PORT = int(os.environ.get('APP_PORT', '6172'))
DOMAIN = os.environ.get('DOMAIN', 'buityoficial.com')
REMOTE_DIR = os.environ.get('REMOTE_DIR', '/root/buity')
REPO_URL = os.environ.get('REPO_URL', 'https://github.com/BUITY-OFC/buiyt-exemplo.git')
SERVICE_NAME = os.environ.get('SERVICE_NAME', 'buity')


def run_remote(client, command, check=True):
    print(f'\n$ {command}')
    stdin, stdout, stderr = client.exec_command(command)
    exit_code = stdout.channel.recv_exit_status()
    out = stdout.read().decode('utf-8', 'replace').strip()
    err = stderr.read().decode('utf-8', 'replace').strip()
    if out:
        print(out)
    if err:
        print(err, file=sys.stderr)
    if check and exit_code != 0:
        raise RuntimeError(f'Remote command failed ({exit_code}): {command}')
    return exit_code, out, err


def main():
    if not VPS_PASSWORD:
        print('Erro: defina a variável de ambiente VPS_PASSWORD antes de executar.', file=sys.stderr)
        sys.exit(1)

    client = paramiko.SSHClient()
    client.set_missing_host_key_policy(paramiko.AutoAddPolicy())
    print(f'Conectando via SSH em {VPS_USER}@{VPS_HOST}:{VPS_PORT}...')
    client.connect(
        hostname=VPS_HOST,
        port=VPS_PORT,
        username=VPS_USER,
        password=VPS_PASSWORD,
        timeout=20,
    )

    try:
        # 1. Inspect OS and ensure Python3, venv, git are available
        run_remote(client, 'uname -a; python3 --version || true; git --version || true', check=False)
        run_remote(
            client,
            'if ! command -v git >/dev/null 2>&1 || ! python3 -m venv --help >/dev/null 2>&1; then '
            'export DEBIAN_FRONTEND=noninteractive; '
            'apt-get update -y && apt-get install -y git python3 python3-venv python3-pip curl; '
            'fi',
        )

        # 2. Clone or update repository in /root/buity
        run_remote(
            client,
            f'if [ -d "{REMOTE_DIR}/.git" ]; then '
            f'cd "{REMOTE_DIR}" && git fetch origin && git reset --hard origin/main; '
            f'else '
            f'rm -rf "{REMOTE_DIR}" && git clone "{REPO_URL}" "{REMOTE_DIR}"; '
            f'fi',
        )

        # 3. Create venv and install Django + Gunicorn + WhiteNoise
        run_remote(
            client,
            f'cd "{REMOTE_DIR}" && '
            f'python3 -m venv .venv && '
            f'.venv/bin/pip install --upgrade pip && '
            f'.venv/bin/pip install -r requirements.txt gunicorn whitenoise',
        )

        # 4. Create persistent .env file if missing
        secret_key = secrets.token_urlsafe(50)
        allowed_hosts = f'{DOMAIN},www.{DOMAIN},{VPS_HOST},127.0.0.1,localhost'
        csrf_origins = (
            f'https://{DOMAIN},http://{DOMAIN},'
            f'https://www.{DOMAIN},http://www.{DOMAIN},'
            f'http://{VPS_HOST}:{APP_PORT},http://{VPS_HOST}'
        )
        env_content = (
            f'DJANGO_SECRET_KEY={secret_key}\n'
            f'DJANGO_DEBUG=False\n'
            f'DJANGO_ALLOWED_HOSTS={allowed_hosts}\n'
            f'DJANGO_CSRF_TRUSTED_ORIGINS={csrf_origins}\n'
        )
        run_remote(
            client,
            f'if [ ! -f "{REMOTE_DIR}/.env" ]; then '
            f'cat <<\'EOF\' > "{REMOTE_DIR}/.env"\n{env_content}EOF\n'
            f'chmod 600 "{REMOTE_DIR}/.env"; '
            f'fi',
        )

        # 5. Run migrations and collectstatic
        run_remote(
            client,
            f'cd "{REMOTE_DIR}" && set -a && . ./.env && set +a && '
            f'.venv/bin/python manage.py migrate --noinput && '
            f'.venv/bin/python manage.py collectstatic --noinput',
        )

        # 6. Configure systemd service bound to 0.0.0.0:6172
        unit_content = f"""[Unit]
Description=BUITY Django Application (Gunicorn)
After=network.target

[Service]
Type=simple
User=root
WorkingDirectory={REMOTE_DIR}
EnvironmentFile={REMOTE_DIR}/.env
ExecStart={REMOTE_DIR}/.venv/bin/gunicorn --workers 3 --bind 0.0.0.0:{APP_PORT} config.wsgi:application
Restart=always
RestartSec=3

[Install]
WantedBy=multi-user.target
"""
        run_remote(
            client,
            f'cat <<\'EOF\' > /etc/systemd/system/{SERVICE_NAME}.service\n{unit_content}EOF\n'
            f'systemctl daemon-reload && '
            f'systemctl enable {SERVICE_NAME} && '
            f'systemctl restart {SERVICE_NAME}',
        )

        # 7. Open port in UFW if active
        run_remote(
            client,
            f'if command -v ufw >/dev/null 2>&1 && ufw status | grep -qi "Status: active"; then '
            f'ufw allow {APP_PORT}/tcp; '
            f'fi',
            check=False,
        )

        # 8. Configure Nginx reverse proxy for buityoficial.com -> 127.0.0.1:6172 (if Nginx is present)
        nginx_conf = f"""server {{
    listen 80;
    server_name {DOMAIN} www.{DOMAIN};

    location / {{
        proxy_pass http://127.0.0.1:{APP_PORT};
        proxy_set_header Host $host;
        proxy_set_header X-Real-IP $remote_addr;
        proxy_set_header X-Forwarded-For $proxy_add_x_forwarded_for;
        proxy_set_header X-Forwarded-Proto $scheme;
    }}
}}
"""
        run_remote(
            client,
            f'if command -v nginx >/dev/null 2>&1; then '
            f'cat <<\'EOF\' > /etc/nginx/sites-available/{DOMAIN}\n{nginx_conf}EOF\n'
            f'ln -sf /etc/nginx/sites-available/{DOMAIN} /etc/nginx/sites-enabled/{DOMAIN} && '
            f'nginx -t && systemctl reload nginx; '
            f'fi',
        )

        # 9. Verify service and HTTP responses
        run_remote(
            client,
            f'sleep 2 && systemctl is-active {SERVICE_NAME} && '
            f'curl -fsS http://127.0.0.1:{APP_PORT}/health/ && echo "" && '
            f'curl -fsS -o /dev/null -w "HTTP_INDEX=%{{http_code}}\\n" http://127.0.0.1:{APP_PORT}/ && '
            f'curl -fsS -o /dev/null -w "HTTP_STATIC=%{{http_code}}\\n" http://127.0.0.1:{APP_PORT}/static/core/styles.css && '
            f'curl -fsS -H "Host: {DOMAIN}" -o /dev/null -w "HTTP_NGINX_DOMAIN=%{{http_code}}\\n" http://127.0.0.1/',
        )
    finally:
        client.close()


if __name__ == '__main__':
    main()
