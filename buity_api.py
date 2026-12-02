#!/usr/bin/env python3
# -*- coding: utf-8 -*-

from __future__ import annotations

import json
import os
import re
import sqlite3
import threading
import time
import urllib.error
import urllib.parse
import urllib.request
from collections import defaultdict, deque
from functools import wraps
from pathlib import Path
from typing import Any

from flask import Flask, g, jsonify, request

DATABASE = Path(os.environ.get('BUITY_CNPJ_DB', '/root/cnpj/cnpj2026.sqlite'))
PROCESSOS_UPSTREAM_URL = os.environ.get(
    'BUITY_PROCESSOS_URL',
    'http://217.216.86.100:1284/processos',
)
PROCESSOS_TIMEOUT = float(os.environ.get('BUITY_PROCESSOS_TIMEOUT', '90'))
HOST = os.environ.get('BUITY_API_HOST', '0.0.0.0')
PORT = int(os.environ.get('BUITY_API_PORT', '6173'))
PUBLIC_BEARER_TOKEN = os.environ.get('BUITY_API_TOKEN', 'buitytoken')
RATE_LIMIT_MAX = int(os.environ.get('BUITY_RATE_LIMIT', '10'))
RATE_LIMIT_WINDOW = int(os.environ.get('BUITY_RATE_WINDOW', '60'))
LIMITE_RAZAO = 5000

META = {
    'empresa': 'BUITY',
    'dominio': 'buityoficial.com',
    'api': 'https://api.buityoficial.com',
}

app = Flask(__name__)
app.json.ensure_ascii = False

_rate_lock = threading.Lock()
_rate_buckets: dict[str, deque[float]] = defaultdict(deque)


def resposta(data: Any, status: int = 200, headers: dict[str, str] | None = None):
    res = jsonify({'meta': META, 'data': data})
    res.status_code = status
    if headers:
        for k, v in headers.items():
            res.headers[k] = v
    return res


def _client_ip() -> str:
    forwarded = request.headers.get('X-Forwarded-For', '')
    if forwarded:
        return forwarded.split(',')[0].strip()
    return request.headers.get('X-Real-IP') or request.remote_addr or 'unknown'


def _check_rate_limit(key: str) -> tuple[bool, int, int]:
    now = time.monotonic()
    cutoff = now - RATE_LIMIT_WINDOW
    with _rate_lock:
        bucket = _rate_buckets[key]
        while bucket and bucket[0] <= cutoff:
            bucket.popleft()

        if len(bucket) >= RATE_LIMIT_MAX:
            retry_after = max(1, int(RATE_LIMIT_WINDOW - (now - bucket[0])))
            return False, 0, retry_after

        bucket.append(now)
        remaining = max(0, RATE_LIMIT_MAX - len(bucket))
        reset = max(1, int(RATE_LIMIT_WINDOW - (now - bucket[0])))
        return True, remaining, reset


def require_bearer_and_rate_limit(fn):
    @wraps(fn)
    def wrapper(*args, **kwargs):
        auth = request.headers.get('Authorization', '').strip()
        if not auth.startswith('Bearer '):
            return resposta(
                {'erro': 'Token Bearer ausente. Use Authorization: Bearer <token>.'},
                401,
            )

        token = auth[7:].strip()
        if token != PUBLIC_BEARER_TOKEN:
            return resposta({'erro': 'Token Bearer inválido.'}, 401)

        ip = _client_ip()
        allowed, remaining, reset = _check_rate_limit(f'{ip}:{token}')
        rl_headers = {
            'X-RateLimit-Limit': str(RATE_LIMIT_MAX),
            'X-RateLimit-Remaining': str(remaining),
            'X-RateLimit-Reset': str(reset),
        }

        if not allowed:
            rl_headers['Retry-After'] = str(reset)
            return resposta(
                {
                    'erro': f'Limite excedido: máximo de {RATE_LIMIT_MAX} requisições por minuto.',
                    'retry_after_seconds': reset,
                },
                429,
                headers=rl_headers,
            )

        g.rl_headers = rl_headers
        result = fn(*args, **kwargs)
        if hasattr(result, 'headers'):
            for k, v in rl_headers.items():
                result.headers[k] = v
        return result

    return wrapper


def somente_numeros(valor: str | None) -> str:
    return re.sub(r'\D', '', valor or '')


def valor_ou_none(valor: Any) -> Any:
    if isinstance(valor, str):
        valor = valor.strip()
        return valor if valor else None
    return valor


def conectar() -> sqlite3.Connection:
    db_path = Path(os.environ.get('BUITY_CNPJ_DB', str(DATABASE)))
    if not db_path.exists():
        raise FileNotFoundError(f'Database não encontrada: {db_path}')

    conexao = sqlite3.connect(
        f'file:{db_path}?mode=ro',
        uri=True,
        timeout=60,
        check_same_thread=False,
    )
    conexao.execute('PRAGMA query_only = ON')
    conexao.row_factory = sqlite3.Row
    conexao.execute('PRAGMA busy_timeout = 300000')
    conexao.execute('PRAGMA cache_size = -262144')
    conexao.execute('PRAGMA mmap_size = 1073741824')
    conexao.execute('PRAGMA temp_store = MEMORY')
    return conexao


def linha_dict(linha: sqlite3.Row | None) -> dict[str, Any] | None:
    if linha is None:
        return None
    return {chave: valor_ou_none(linha[chave]) for chave in linha.keys()}


def empresa_completa(conexao: sqlite3.Connection, cnpj: str) -> dict[str, Any] | None:
    empresa = linha_dict(
        conexao.execute(
            'SELECT * FROM empresas WHERE cnpj = ? LIMIT 1',
            (cnpj,),
        ).fetchone()
    )
    if empresa is None:
        return None

    telefones = conexao.execute(
        """
        SELECT ordem, ddd, numero, is_fax
        FROM telefones
        WHERE cnpj = ?
        ORDER BY ordem
        """,
        (cnpj,),
    ).fetchall()

    empresa['telefones'] = [
        {
            'ordem': linha['ordem'],
            'ddd': valor_ou_none(linha['ddd']),
            'numero': valor_ou_none(linha['numero']),
            'telefone_completo': (f"{linha['ddd'] or ''}{linha['numero'] or ''}" or None),
            'is_fax': bool(linha['is_fax']),
        }
        for linha in telefones
    ]

    cnaes = conexao.execute(
        """
        SELECT ordem, codigo, descricao, is_principal
        FROM cnaes
        WHERE cnpj = ?
        ORDER BY is_principal DESC, ordem
        """,
        (cnpj,),
    ).fetchall()

    empresa['cnaes'] = [
        {
            'ordem': linha['ordem'],
            'codigo': valor_ou_none(linha['codigo']),
            'descricao': valor_ou_none(linha['descricao']),
            'is_principal': bool(linha['is_principal']),
        }
        for linha in cnaes
    ]

    qsa = conexao.execute(
        'SELECT * FROM qsa WHERE cnpj = ? ORDER BY ordem',
        (cnpj,),
    ).fetchall()

    empresa['qsa'] = [
        {chave: valor_ou_none(linha[chave]) for chave in linha.keys() if chave != 'cnpj'}
        for linha in qsa
    ]

    return empresa


def consulta_fts(nome: str) -> str:
    palavras = re.findall(r'[0-9A-Za-zÀ-ÖØ-öø-ÿ]+', nome.lower())
    return ' AND '.join(f'"{palavra}"*' for palavra in palavras)


def tabela_fts_existe(conexao: sqlite3.Connection) -> bool:
    return (
        conexao.execute(
            """
            SELECT 1
            FROM sqlite_master
            WHERE type = 'table' AND name = 'empresas_busca'
            LIMIT 1
            """
        ).fetchone()
        is not None
    )


def buscar_razao(conexao: sqlite3.Connection, nome: str) -> list[dict[str, Any]]:
    termo = consulta_fts(nome)
    if not termo:
        return []

    linhas = conexao.execute(
        """
        SELECT e.*, bm25(empresas_busca) AS relevancia
        FROM empresas_busca
        JOIN empresas AS e ON e.cnpj = empresas_busca.cnpj
        WHERE empresas_busca MATCH ?
        ORDER BY relevancia ASC, e.razao_social ASC
        LIMIT ?
        """,
        (termo, LIMITE_RAZAO),
    ).fetchall()

    return [
        {chave: valor_ou_none(linha[chave]) for chave in linha.keys() if chave != 'relevancia'}
        for linha in linhas
    ]


def consultar_processos_upstream(
    cpf_ou_cnpj: str,
    extra_params: dict[str, str] | None = None,
) -> tuple[Any, int]:
    upstream_base = os.environ.get('BUITY_PROCESSOS_URL', PROCESSOS_UPSTREAM_URL).strip()
    timeout = float(os.environ.get('BUITY_PROCESSOS_TIMEOUT', str(PROCESSOS_TIMEOUT)))

    params: dict[str, str] = {'cpfOuCnpj': cpf_ou_cnpj}
    if extra_params:
        for k, v in extra_params.items():
            if k not in ('cpfOuCnpj', 'documento', 'cpf', 'cnpj') and v is not None:
                params[k] = v

    separador = '&' if '?' in upstream_base else '?'
    url = f'{upstream_base}{separador}{urllib.parse.urlencode(params)}'
    req = urllib.request.Request(
        url,
        headers={
            'Accept': 'application/json',
            'User-Agent': 'BUITY-API/1.0',
        },
        method='GET',
    )

    try:
        with urllib.request.urlopen(req, timeout=timeout) as resp:
            status_code = resp.status
            corpo = resp.read().decode('utf-8', 'replace')
            dados = json.loads(corpo) if corpo else {}
            return dados, status_code
    except urllib.error.HTTPError as erro_http:
        corpo = erro_http.read().decode('utf-8', 'replace')
        try:
            dados = json.loads(corpo) if corpo else {'erro': str(erro_http)}
        except json.JSONDecodeError:
            dados = {'erro': corpo or str(erro_http)}
        return dados, erro_http.code
    except (TimeoutError, urllib.error.URLError) as erro_rede:
        motivo = getattr(erro_rede, 'reason', erro_rede)
        if isinstance(erro_rede, TimeoutError) or isinstance(motivo, TimeoutError):
            return {'erro': 'Tempo limite excedido ao consultar o serviço processual.'}, 504
        return {'erro': f'Serviço processual indisponível: {motivo}'}, 502


@app.get('/health')
def health():
    return resposta({'status': 'ok'})


@app.get('/')
def inicio():
    return resposta(
        {
            'autenticacao': 'Header Authorization: Bearer <token>',
            'token_publico': PUBLIC_BEARER_TOKEN,
            'rate_limit': f'{RATE_LIMIT_MAX} requisições por {RATE_LIMIT_WINDOW}s',
            'rotas': {
                'cnpj_query': '/cnpj?cnpj=07575096000165',
                'cnpj_path': '/cnpj/07575096000165',
                'razao_social': '/razao-social?nome=Jave+Construtora',
                'processos_query': '/processos?cpfOuCnpj=07575096000165',
                'processos_path': '/processos/07575096000165',
            },
        }
    )


@app.get('/cnpj')
@app.get('/cnpj/<cnpj_param>')
@require_bearer_and_rate_limit
def rota_cnpj(cnpj_param: str | None = None):
    cnpj = somente_numeros(cnpj_param or request.args.get('cnpj'))
    if len(cnpj) != 14:
        return resposta({'erro': 'Informe um CNPJ com 14 dígitos.'}, 400)

    try:
        with conectar() as conexao:
            dados = empresa_completa(conexao, cnpj)
        return resposta(dados, 200 if dados else 404)
    except Exception as erro:
        app.logger.exception('Erro na consulta por CNPJ')
        return resposta({'erro': str(erro)}, 500)


@app.get('/razao-social')
@require_bearer_and_rate_limit
def rota_razao():
    nome = request.args.get('nome', '', type=str).strip()
    if len(nome) < 2:
        return resposta({'erro': 'Informe ao menos 2 caracteres em nome.'}, 400)

    try:
        with conectar() as conexao:
            if not tabela_fts_existe(conexao):
                return resposta({'erro': 'Índice de busca (empresas_busca) não encontrado.'}, 500)
            dados = buscar_razao(conexao, nome)
        return resposta(dados)
    except Exception as erro:
        app.logger.exception('Erro na busca por razão social')
        return resposta({'erro': str(erro)}, 500)


def formatar_cnj(digitos_20: str) -> str:
    return (
        f'{digitos_20[:7]}-{digitos_20[7:9]}.{digitos_20[9:13]}.'
        f'{digitos_20[13]}.{digitos_20[14:16]}.{digitos_20[16:20]}'
    )


@app.get('/processos')
@app.get('/processos/<path:doc_param>')
@require_bearer_and_rate_limit
def rota_processos(doc_param: str | None = None):
    bruto = (
        doc_param
        or request.args.get('cpfOuCnpj')
        or request.args.get('numero')
        or request.args.get('processo')
        or request.args.get('documento')
        or request.args.get('cpf')
        or request.args.get('cnpj')
    )
    digitos = somente_numeros(bruto)
    if len(digitos) not in (11, 14, 20):
        return resposta(
            {
                'erro': (
                    'Informe um CPF (11 dígitos), CNPJ (14 dígitos) ou '
                    'número de processo CNJ (20 dígitos).'
                )
            },
            400,
        )

    parametro_upstream = formatar_cnj(digitos) if len(digitos) == 20 else digitos

    try:
        extras = {
            k: v
            for k, v in request.args.items()
            if k not in ('numero', 'processo')
        }
        dados, status_code = consultar_processos_upstream(parametro_upstream, extras)
        return resposta(dados, status_code)
    except Exception as erro:
        app.logger.exception('Erro na consulta processual')
        return resposta({'erro': str(erro)}, 500)


if __name__ == '__main__':
    app.run(host=HOST, port=PORT, debug=False, threaded=True)
