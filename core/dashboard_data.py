# -*- coding: utf-8 -*-
import json
import os
import re
import urllib.error
import urllib.parse
import urllib.request

INSTAGRAM_URL = 'https://www.instagram.com/buity.oficial/'
INSTAGRAM_HANDLE = '@buity.oficial'


# ==============================================================================
# CENSORSHIP & LIVE LOOKUP HELPERS FOR PUBLIC SOLUTIONS SUBSITES
# ==============================================================================

def only_digits(value: str | None) -> str:
    return re.sub(r'\D', '', value or '')


def format_cnj(digits_20: str) -> str:
    return (
        f'{digits_20[:7]}-{digits_20[7:9]}.{digits_20[9:13]}.'
        f'{digits_20[13]}.{digits_20[14:16]}.{digits_20[16:20]}'
    )


def format_cnpj(digits_14: str) -> str:
    return (
        f'{digits_14[:2]}.{digits_14[2:5]}.{digits_14[5:8]}/'
        f'{digits_14[8:12]}-{digits_14[12:14]}'
    )


def mask_name(name: str | None) -> str:
    if not name:
        return 'Não informado'
    tokens = str(name).strip().split()
    if not tokens:
        return 'Não informado'
    keep_suffixes = {'LTDA', 'S/A', 'SA', 'ME', 'EPP', 'EIRELI'}
    out = []
    for idx, tok in enumerate(tokens):
        upper = tok.upper()
        if idx == 0:
            out.append(tok)
        elif idx == len(tokens) - 1 and upper in keep_suffixes:
            out.append(tok)
        elif len(tok) <= 2:
            out.append(tok[0] + '*')
        else:
            out.append(tok[0] + ('*' * min(len(tok) - 1, 6)))
    return ' '.join(out)


def mask_document(doc: str | None) -> str:
    if not doc:
        return '***'
    d = only_digits(doc)
    if len(d) == 11:
        return f'***.{d[3:6]}.***-**'
    if len(d) == 14:
        return f'{d[:2]}.***.***/{d[8:12]}-**'
    cleaned = str(doc).strip()
    if len(cleaned) <= 4:
        return '***'
    return cleaned[:2] + ('*' * (len(cleaned) - 4)) + cleaned[-2:]


def mask_email(email: str | None) -> str:
    if not email or '@' not in str(email):
        return 'Ocultado por privacidade'
    local, domain = str(email).strip().split('@', 1)
    prefix = local[:2] if len(local) >= 2 else local[:1]
    return f'{prefix}*****@{domain}'


def mask_phone(ddd: str | None, num: str | None) -> str:
    d = only_digits(ddd)
    n = only_digits(num)
    if not n:
        return '(**) ****-****'
    visible = n[:4] if len(n) >= 6 else n[:2]
    return f'({d or "**"}) {visible}-****'


def scrub_free_text(text: str | None) -> str:
    if not text:
        return ''
    s = str(text)
    # Mask CPFs e CNPJs soltos no texto de movimentação
    s = re.sub(r'\b\d{3}\.?\d{3}\.?\d{3}-?\d{2}\b', '***.***.***-**', s)
    s = re.sub(r'\b\d{2}\.?\d{3}\.?\d{3}/?\d{4}-?\d{2}\b', '**.***.***/****-**', s)
    s = re.sub(r'[\w\.-]+@[\w\.-]+\.\w+', '***@***', s)
    return s


def lookup_censored_processo(raw_number: str) -> tuple[dict | None, str | None]:
    digits = only_digits(raw_number)
    if len(digits) != 20:
        return None, 'Informe um número de processo CNJ válido com 20 dígitos (ex: 0003503-18.2026.8.05.0191).'

    cnj_formatted = format_cnj(digits)
    upstream_base = os.environ.get('BUITY_PROCESSOS_URL', 'http://217.216.86.100:1284/processos').strip()
    sep = '&' if '?' in upstream_base else '?'
    url = f'{upstream_base}{sep}{urllib.parse.urlencode({"cpfOuCnpj": cnj_formatted})}'

    req = urllib.request.Request(
        url,
        headers={'Accept': 'application/json', 'User-Agent': 'BUITY-Web/1.0'},
    )
    try:
        with urllib.request.urlopen(req, timeout=45) as resp:
            payload = json.loads(resp.read().decode('utf-8', 'replace'))
    except Exception:
        return None, 'Não foi possível consultar o tribunal neste instante. Tente novamente em alguns segundos.'

    proc_data = (payload.get('resultado') or {}).get('data') or {}
    if not proc_data or (not proc_data.get('numeroProcesso') and not proc_data.get('movements') and not proc_data.get('cases')):
        return None, 'Processo não localizado ou em segredo de justiça nas bases públicas consultadas.'

    # Caso retorne lista de cases, pega o primeiro correspondente
    if 'cases' in proc_data and isinstance(proc_data['cases'], list) and proc_data['cases']:
        proc_data = proc_data['cases'][0]

    advogados_raw = proc_data.get('advogados') or []
    advogados_masked = [
        {
            'nome': mask_name(adv.get('nome')),
            'oab': f"{adv.get('ufOab') or 'UF'} ***" if adv.get('numeroOab') or adv.get('ufOab') else 'Registro protegido (LGPD)',
        }
        for adv in advogados_raw[:6]
    ]

    linked_docs = [mask_document(d) for d in (proc_data.get('linkedDocuments') or [])[:4]]
    movements_raw = proc_data.get('movements') or []
    movements = [
        {
            'data': m.get('data') or m.get('date') or '—',
            'descricao': scrub_free_text(m.get('descricao') or m.get('content') or ''),
        }
        for m in movements_raw[:15]
    ]

    censored = {
        'numero_processo': proc_data.get('numeroProcesso') or cnj_formatted,
        'tribunal': proc_data.get('nomeTribunal') or proc_data.get('court') or 'Tribunal Estadual / Regional',
        'estado': proc_data.get('estado') or proc_data.get('court') or 'BR',
        'orgao_julgador': proc_data.get('orgaoJulgador') or 'Vara Judicial',
        'assunto': proc_data.get('assunto') or proc_data.get('tipoProcesso') or 'Matéria Cível',
        'outros_assuntos': proc_data.get('outrosAssuntos') or '',
        'distribuicao': proc_data.get('distribuicao') or ' Registrada nos autos',
        'grau': proc_data.get('grau') or proc_data.get('instance') or '1º Grau',
        'status': 'Ativo em tramitação' if proc_data.get('ativo', True) else 'Arquivado / Baixado',
        'parte_ativa': mask_name(proc_data.get('parteAtiva')),
        'parte_passiva': mask_name(proc_data.get('partePassiva')),
        'advogados': advogados_masked,
        'documentos_vinculados': linked_docs,
        'movimentacoes': movements,
        'total_movimentacoes': len(movements_raw),
    }
    return censored, None


def lookup_censored_cnpj(raw_cnpj: str) -> tuple[dict | None, str | None]:
    digits = only_digits(raw_cnpj)
    if len(digits) != 14:
        return None, 'Informe um CNPJ válido com 14 dígitos (ex: 07.575.096/0001-65).'

    api_base = os.environ.get('BUITY_CNPJ_API_URL', 'http://217.216.86.100:6173/cnpj').strip()
    token = os.environ.get('BUITY_API_TOKEN', 'buitytoken')
    sep = '&' if '?' in api_base else '?'
    url = f'{api_base}{sep}{urllib.parse.urlencode({"cnpj": digits})}'

    req = urllib.request.Request(
        url,
        headers={
            'Accept': 'application/json',
            'Authorization': f'Bearer {token}',
            'User-Agent': 'BUITY-Web/1.0',
        },
    )
    try:
        with urllib.request.urlopen(req, timeout=20) as resp:
            payload = json.loads(resp.read().decode('utf-8', 'replace'))
    except urllib.error.HTTPError as err:
        if err.code == 404:
            return None, 'CNPJ não encontrado na base cadastral.'
        return None, 'Serviço de consulta cadastral temporariamente indisponível.'
    except Exception:
        return None, 'Não foi possível conectar à base cadastral neste instante.'

    emp = payload.get('data') or {}
    if not emp or not emp.get('cnpj'):
        return None, 'CNPJ não encontrado na base cadastral.'

    cep_digits = only_digits(emp.get('cep'))
    cep_masked = f'{cep_digits[:5]}-***' if len(cep_digits) >= 5 else '*****-***'

    telefones = [
        mask_phone(t.get('ddd'), t.get('numero'))
        for t in (emp.get('telefones') or [])[:3]
    ]

    qsa = [
        {
            'nome_socio': mask_name(s.get('nome_socio')),
            'qualificacao': s.get('qualificacao_socio') or 'Sócio',
            'documento': mask_document(s.get('cnpj_cpf_socio')),
            'faixa_etaria': s.get('faixa_etaria') or 'Protegida',
            'entrada': s.get('data_entrada_sociedade') or '—',
        }
        for s in (emp.get('qsa') or [])[:8]
    ]

    cnaes = [
        {
            'codigo': c.get('codigo') or '',
            'descricao': c.get('descricao') or '',
            'principal': bool(c.get('is_principal')),
        }
        for c in (emp.get('cnaes') or [])[:10]
    ]

    censored = {
        'cnpj_formatado': format_cnpj(digits),
        'razao_social': emp.get('razao_social') or 'Razão social registrada',
        'nome_fantasia': emp.get('nome_fantasia') or 'Não registrado',
        'situacao': emp.get('situacao_cadastral') or 'Ativa',
        'data_inicio': emp.get('data_inicio_atividade') or '—',
        'natureza_juridica': emp.get('natureza_juridica') or 'Sociedade Empresária',
        'porte': emp.get('porte_empresa') or 'Regular',
        'matriz_filial': emp.get('matriz_filial') or 'Matriz',
        'capital_social': f"R$ {emp.get('capital_social')}" if emp.get('capital_social') else 'Não informado',
        'municipio_uf': f"{emp.get('municipio') or ''}/{emp.get('uf') or ''}".strip('/'),
        'endereco_censurado': f"{emp.get('logradouro') or ''}, Nº *** — {emp.get('bairro') or ''} · CEP {cep_masked}",
        'email_censurado': mask_email(emp.get('email')),
        'telefones_censurados': telefones or ['(**) ****-****'],
        'cnaes': cnaes,
        'qsa': qsa,
    }
    return censored, None


# ==============================================================================
# SOLUTIONS HUB & SHOWCASE PROJECTS
# ==============================================================================

SOLUTIONS_LIST = [
    {
        'slug': 'consulta-processual',
        'title': 'Consulta Processual Unificada',
        'kicker': 'SOLUÇÃO 01 · JURÍDICO & COMPLIANCE',
        'badge': 'Teste Agora · Dados Protegidos',
        'summary': 'Consulte andamento de processos judiciais diretamente pelo número CNJ (20 dígitos), visualize tribunal, vara, assunto e linha do tempo de movimentações com API REST pronta para integração.',
        'sample': '0003503-18.2026.8.05.0191',
        'url_name': 'core:solution_processos',
    },
    {
        'slug': 'consulta-cnpj',
        'title': 'Consulta Cadastral de CNPJ',
        'kicker': 'SOLUÇÃO 02 · DADOS EMPRESARIAIS',
        'badge': 'Base Nacional · QSA & CNAEs',
        'summary': 'Valide empresas em tempo real pelo CNPJ: razão social, situação cadastral, capital social, atividades econômicas (CNAEs) e quadro societário para onboarding e automação B2B.',
        'sample': '07.575.096/0001-65',
        'url_name': 'core:solution_cnpj',
    },
]

SHOWCASE_PROJECTS = [
    {
        'slug': 'forno-nobre-pizzaria',
        'title': 'Forno Nobre — Pizzaria & Delivery',
        'category': 'Gastronomia & Delivery',
        'category_key': 'delivery',
        'badge': 'Cardápio + Sacola ao Vivo',
        'accent': '#ff5a1f',
        'summary': 'Plataforma completa de pedidos próprios para pizzarias e restaurantes: filtro de sabores, seleção de tamanho, cálculo automático de entrega, desconto no PIX e acompanhamento do forno em tempo real.',
        'highlights': [
            'Cardápio interativo por categorias e tamanhos',
            'Sacola dinâmica com cálculo de frete e PIX 5% OFF',
            'Status do pedido em tempo real sem depender de apps terceiros',
        ],
        'tech': 'Web App Responsivo · Checkout Rápido · Painel de Pedidos',
    },
    {
        'slug': 'vitae-clinica',
        'title': 'Vitae Saúde — Clínica & Agendamento',
        'category': 'Saúde & Agendamento',
        'category_key': 'saude',
        'badge': 'Agendamento Inteligente',
        'accent': '#0d9488',
        'summary': 'Site institucional integrado a motor de marcação de consultas online: escolha de especialidade, corpo clínico, horários livres em tempo real e emissão imediata de protocolo para o paciente.',
        'highlights': [
            'Seleção interativa de especialidade, médico e horário',
            'Confirmação instantânea com protocolo digital',
            'Apresentação de convênios, estrutura e especialidades',
        ],
        'tech': 'Portal Institucional · Agenda Online · Automação de Lembretes',
    },
    {
        'slug': 'atlas-logistica',
        'title': 'Atlas Express — Rastreio & Cotação B2B',
        'category': 'Sistemas & Logística',
        'category_key': 'sistemas',
        'badge': 'Rastreador + Simulador',
        'accent': '#2563eb',
        'summary': 'Portal operacional para transportadoras e distribuidoras com consulta de código de rastreio etapa por etapa e calculadora instantânea de frete por peso e modalidade.',
        'highlights': [
            'Linha do tempo interativa de rastreamento de cargas',
            'Simulador de frete Expresso vs Econômico na hora',
            'Indicadores operacionais de frota e cobertura nacional',
        ],
        'tech': 'Sistema Web · Rastreamento em Tempo Real · Cotação Automática',
    },
]


# ==============================================================================
# BLOG ARTICLES (SEO & SITEMAP READY)
# ==============================================================================

BLOG_POSTS = [
    {
        'slug': 'como-funciona-consulta-processual-pelo-numero-cnj',
        'title': 'Consulta Processual pelo Número CNJ: Como Automatizar o Monitoramento Jurídico na Sua Empresa',
        'category': 'Automação & Jurídico',
        'date': '02 Dez 2026',
        'read_time': '5 min de leitura',
        'cover_static': 'core/blog/cover-processos.svg',
        'excerpt': 'Entenda a estrutura do padrão CNJ de 20 dígitos, como acompanhar movimentações em tempo real com conformidade LGPD e integrar consultas processuais ao seu ERP ou CRM.',
        'meta_description': 'Aprenda como consultar processos judiciais pelo número CNJ e automatizar o compliance jurídico da sua empresa com a API da BUITY.',
        'sections': [
            {
                'heading': 'Por que automatizar a consulta processual no onboarding B2B?',
                'paragraphs': [
                    'Empresas que analisam fornecedores, parceiros comerciais ou operações de crédito perdem dezenas de horas semanais consultando portais de tribunais manualmente. Com uma consulta estruturada via API, o sistema recebe o status, órgão julgador, assunto e movimentações em segundos.',
                    'Na BUITY, estruturamos nossa solução de Consulta Processual respeitando integralmente as boas práticas de segurança da informação e privacidade em ambientes públicos, liberando volumetria dedicada sob demanda para operações corporativas.',
                ],
            },
            {
                'heading': 'Entendendo a numeração única CNJ (20 dígitos)',
                'paragraphs': [
                    'Todo processo judicial brasileiro segue o formato NNNNNNN-DD.AAAA.J.TR.OOOO instituído pelo Conselho Nacional de Justiça, identificando ano de ajuizamento, segmento do Judiciário, tribunal e vara de origem.',
                    'Você pode testar gratuitamente nossa ferramenta pública em Soluções > Consulta Processual ou integrar diretamente via endpoint REST com autenticação Bearer.',
                ],
            },
        ],
        'cta_label': 'Testar Consulta Processual Agora',
        'cta_url_name': 'core:solution_processos',
    },
    {
        'slug': 'consulta-cnpj-tempo-real-onboarding-cadastro-clientes',
        'title': 'Consulta de CNPJ via API: Como Reduzir Fraudes e Acelerar o Cadastro de Clientes em Segundos',
        'category': 'Dados & Engenharia',
        'date': '29 Nov 2026',
        'read_time': '4 min de leitura',
        'cover_static': 'core/blog/cover-cnpj.svg',
        'excerpt': 'Descubra como preencher automaticamente formulários B2B, validar CNAEs fiscais, checar situação cadastral e verificar o quadro societário (QSA) sem atrito para o usuário.',
        'meta_description': 'Veja como integrar uma API de Consulta CNPJ rápida para validar razão social, CNAEs e QSA no cadastro de clientes.',
        'sections': [
            {
                'heading': 'Fim dos cadastros lentos com dezenas de campos manuais',
                'paragraphs': [
                    'Quando seu cliente digita apenas os 14 números do CNPJ, sua plataforma já pode preencher Razão Social, Município, UF, Natureza Jurídica e CNAE principal instantaneamente, aumentando a taxa de conversão do funil comercial.',
                    'Além da velocidade, a validação automática impede erros de faturamento em notas fiscais e identifica empresas baixadas ou inaptas antes da assinatura contratual.',
                ],
            },
            {
                'heading': 'Integração simples com proteção e escalabilidade',
                'paragraphs': [
                    'Nossa API entrega respostas JSON padronizadas em milissegundos. Para operações que exigem milhares de requisições por hora sem limite de taxa, nossa equipe configura acesso dedicado diretamente pelo atendimento no painel do cliente.',
                ],
            },
        ],
        'cta_label': 'Experimentar Consulta de CNPJ',
        'cta_url_name': 'core:solution_cnpj',
    },
    {
        'slug': 'por-que-ter-sistema-proprio-em-vez-de-depender-de-terceiros',
        'title': 'Sistema Próprio Sob Medida vs Plataformas Alugadas: Quando Dar o Próximo Passo?',
        'category': 'Sistemas & Negócios',
        'date': '25 Nov 2026',
        'read_time': '6 min de leitura',
        'cover_static': 'core/blog/cover-sistemas.svg',
        'excerpt': 'Taxas sobre cada venda, layouts engessados e falta de controle sobre a base de clientes custam caro. Veja como um sistema sob medida paga o próprio investimento.',
        'meta_description': 'Compare sistemas personalizados sob medida com plataformas engessadas e descubra como aumentar margem e controle operacional.',
        'sections': [
            {
                'heading': 'A armadilha das taxas percentuais sobre o faturamento',
                'paragraphs': [
                    'Em segmentos como gastronomia, saúde e logística, depender exclusivamente de marketplaces terceiros pode consumir entre 12% e 27% da receita bruta. Ter seu próprio canal digital fideliza o cliente e preserva sua margem.',
                    'Em nossa página de Projetos, você pode testar ao vivo demonstrações reais — de cardápios digitais interativos a sistemas de agendamento médico e rastreio logístico.',
                ],
            },
            {
                'heading': 'Acompanhamento transparente em cada tarefa',
                'paragraphs': [
                    'Na BUITY, todo cliente conta com atendimento em tempo real no painel e sessões exclusivas para cada tarefa contratada, acompanhando progresso e conversando diretamente com os responsáveis pela entrega.',
                ],
            },
        ],
        'cta_label': 'Ver Vitrine de Projetos Interativos',
        'cta_url_name': 'core:showcase_list',
    },
]
