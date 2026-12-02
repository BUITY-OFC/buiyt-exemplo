import os
import secrets
import sys
import paramiko


VPS_HOST = os.environ.get('VPS_HOST', '217.216.86.100')
VPS_PORT = int(os.environ.get('VPS_PORT', '22'))
VPS_USER = os.environ.get('VPS_USER', 'root')
VPS_PASSWORD = os.environ.get('VPS_PASSWORD')
APP_PORT = int(os.environ.get('APP_PORT', '6172'))
API_PORT = int(os.environ.get('API_PORT', '6173'))
DOMAIN = os.environ.get('DOMAIN', 'buityoficial.com')
API_DOMAIN = os.environ.get('API_DOMAIN', f'api.{DOMAIN}')
REMOTE_DIR = os.environ.get('REMOTE_DIR', '/root/buity')
REPO_URL = os.environ.get('REPO_URL', 'https://github.com/BUITY-OFC/buiyt-exemplo.git')
SERVICE_NAME = os.environ.get('SERVICE_NAME', 'buity')
API_SERVICE_NAME = os.environ.get('API_SERVICE_NAME', 'buity-api')
BUITY_API_TOKEN = os.environ.get('BUITY_API_TOKEN', 'buitytoken')
BUITY_CNPJ_DB = os.environ.get('BUITY_CNPJ_DB', '/root/cnpj/cnpj2026.sqlite')
BUITY_PROCESSOS_URL = os.environ.get('BUITY_PROCESSOS_URL', 'http://localhost:1284/processos')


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

        # 6. Configure systemd services: buity (6172) and buity-api (6173)
        unit_content = f"""[Unit]
Description=BUITY Django Application (Gunicorn)
After=network.target

[Service]
Type=simple
User=root
WorkingDirectory={REMOTE_DIR}
EnvironmentFile={REMOTE_DIR}/.env
Environment=BUITY_PROCESSOS_URL={BUITY_PROCESSOS_URL}
Environment=BUITY_CNPJ_API_URL=http://127.0.0.1:{API_PORT}/cnpj
Environment=BUITY_API_TOKEN={BUITY_API_TOKEN}
ExecStart={REMOTE_DIR}/.venv/bin/gunicorn --workers 3 --bind 0.0.0.0:{APP_PORT} config.wsgi:application
Restart=always
RestartSec=3

[Install]
WantedBy=multi-user.target
"""
        api_unit_content = f"""[Unit]
Description=BUITY CNPJ & Processos API (Flask/Gunicorn)
After=network.target

[Service]
Type=simple
User=root
WorkingDirectory={REMOTE_DIR}
Environment=BUITY_CNPJ_DB={BUITY_CNPJ_DB}
Environment=BUITY_PROCESSOS_URL={BUITY_PROCESSOS_URL}
Environment=BUITY_PROCESSOS_TIMEOUT=90
Environment=BUITY_API_TOKEN={BUITY_API_TOKEN}
Environment=BUITY_RATE_LIMIT=10
Environment=BUITY_RATE_WINDOW=60
ExecStart={REMOTE_DIR}/.venv/bin/gunicorn --workers 1 --threads 8 --timeout 120 --bind 0.0.0.0:{API_PORT} buity_api:app
Restart=always
RestartSec=3

[Install]
WantedBy=multi-user.target
"""
        run_remote(
            client,
            f'cat <<\'EOF\' > /etc/systemd/system/{SERVICE_NAME}.service\n{unit_content}EOF\n'
            f'cat <<\'EOF\' > /etc/systemd/system/{API_SERVICE_NAME}.service\n{api_unit_content}EOF\n'
            f'systemctl daemon-reload && '
            f'systemctl enable {SERVICE_NAME} {API_SERVICE_NAME} && '
            f'systemctl restart {SERVICE_NAME} {API_SERVICE_NAME}',
        )

        # 7. Open ports in UFW if active
        run_remote(
            client,
            f'if command -v ufw >/dev/null 2>&1 && ufw status | grep -qi "Status: active"; then '
            f'ufw allow {APP_PORT}/tcp && ufw allow {API_PORT}/tcp; '
            f'fi',
            check=False,
        )

        # 8. Configure 2 Nginx reverse proxies:
        #    Proxy 1: buityoficial.com -> Django (6172) + /api/ -> BUITY API (6173)
        #    Proxy 2: api.buityoficial.com -> BUITY API (6173)
        nginx_site_conf = f"""server {{
    listen 80;
    server_name {DOMAIN} www.{DOMAIN};

    location /api/ {{
        proxy_pass http://127.0.0.1:{API_PORT}/;
        proxy_set_header Host $host;
        proxy_set_header X-Real-IP $remote_addr;
        proxy_set_header X-Forwarded-For $proxy_add_x_forwarded_for;
        proxy_set_header X-Forwarded-Proto $scheme;
        proxy_read_timeout 120s;
    }}

    location / {{
        proxy_pass http://127.0.0.1:{APP_PORT};
        proxy_set_header Host $host;
        proxy_set_header X-Real-IP $remote_addr;
        proxy_set_header X-Forwarded-For $proxy_add_x_forwarded_for;
        proxy_set_header X-Forwarded-Proto $scheme;
    }}
}}
"""
        nginx_api_conf = f"""server {{
    listen 80;
    server_name {API_DOMAIN};

    location / {{
        proxy_pass http://127.0.0.1:{API_PORT};
        proxy_set_header Host $host;
        proxy_set_header X-Real-IP $remote_addr;
        proxy_set_header X-Forwarded-For $proxy_add_x_forwarded_for;
        proxy_set_header X-Forwarded-Proto $scheme;
        proxy_read_timeout 120s;
    }}
}}
"""
        run_remote(
            client,
            f'if command -v nginx >/dev/null 2>&1; then '
            f'cat <<\'EOF\' > /etc/nginx/sites-available/{DOMAIN}\n{nginx_site_conf}EOF\n'
            f'cat <<\'EOF\' > /etc/nginx/sites-available/{API_DOMAIN}\n{nginx_api_conf}EOF\n'
            f'ln -sf /etc/nginx/sites-available/{DOMAIN} /etc/nginx/sites-enabled/{DOMAIN} && '
            f'ln -sf /etc/nginx/sites-available/{API_DOMAIN} /etc/nginx/sites-enabled/{API_DOMAIN} && '
            f'nginx -t && systemctl reload nginx; '
            f'fi',
        )

        # 9. Verify services, proxies, Bearer auth, and rate limit
        run_remote(
            client,
            f'sleep 2 && systemctl is-active {SERVICE_NAME} {API_SERVICE_NAME} && '
            f'curl -fsS http://127.0.0.1:{APP_PORT}/health/ && echo "" && '
            f'curl -fsS http://127.0.0.1:{API_PORT}/health && echo "" && '
            f'curl -s -o /dev/null -w "API_NO_TOKEN=%{{http_code}}\\n" http://127.0.0.1:{API_PORT}/cnpj?cnpj=07575096000165 && '
            f'curl -s -H "Authorization: Bearer {BUITY_API_TOKEN}" -o /dev/null -w "API_WITH_TOKEN=%{{http_code}}\\n" http://127.0.0.1:{API_PORT}/cnpj?cnpj=07575096000165 && '
            f'curl -s -o /dev/null -w "PROCESSOS_NO_TOKEN=%{{http_code}}\\n" http://127.0.0.1:{API_PORT}/processos?cpfOuCnpj=07575096000165 && '
            f'curl -s -H "Authorization: Bearer {BUITY_API_TOKEN}" -o /dev/null -w "PROCESSOS_WITH_TOKEN=%{{http_code}}\\n" http://127.0.0.1:{API_PORT}/processos?cpfOuCnpj=07575096000165 && '
            f'curl -s -H "Host: {DOMAIN}" -H "Authorization: Bearer {BUITY_API_TOKEN}" -o /dev/null -w "PROXY_PATH_API=%{{http_code}}\\n" http://127.0.0.1/api/cnpj?cnpj=07575096000165 && '
            f'curl -s -H "Host: {API_DOMAIN}" -H "Authorization: Bearer {BUITY_API_TOKEN}" -o /dev/null -w "PROXY_SUBDOMAIN_API=%{{http_code}}\\n" http://127.0.0.1/cnpj?cnpj=07575096000165',
        )
    finally:
        client.close()


if __name__ == '__main__':
    main()
