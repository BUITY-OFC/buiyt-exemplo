NAV_GROUPS = [
    {
        'label': 'Operação',
        'items': [
            {'slug': 'visao-geral', 'title': 'Visão geral', 'code': '01'},
            {'slug': 'pedidos', 'title': 'Pedidos', 'code': '02'},
            {'slug': 'estatisticas', 'title': 'Estatísticas', 'code': '03'},
            {'slug': 'pesquisa', 'title': 'Pesquisa', 'code': '04'},
        ],
    },
    {
        'label': 'Relacionamento',
        'items': [
            {'slug': 'clientes', 'title': 'Clientes', 'code': '05'},
            {'slug': 'contas-clientes', 'title': 'Contas de Clientes', 'code': '06'},
            {'slug': 'projetos', 'title': 'Projetos', 'code': '07'},
            {'slug': 'contratos', 'title': 'Contratos', 'code': '08'},
        ],
    },
    {
        'label': 'Gestão',
        'items': [
            {'slug': 'financeiro', 'title': 'Financeiro', 'code': '09'},
            {'slug': 'agenda', 'title': 'Agenda interna', 'code': '10'},
            {'slug': 'comunicacoes', 'title': 'Comunicações', 'code': '11'},
            {'slug': 'equipe', 'title': 'Equipe', 'code': '12'},
            {'slug': 'configuracoes', 'title': 'Configurações', 'code': '13'},
        ],
    },
]

SECTION_META = {
    'visao-geral': {
        'title': 'Visão geral',
        'subtitle': 'Resumo operacional da BUITY em sistemas, marketing digital e entregas.',
    },
    'pedidos': {
        'title': 'Pedidos',
        'subtitle': 'Solicitações de clientes, orçamentos aprovados e fila de execução.',
    },
    'estatisticas': {
        'title': 'Estatísticas',
        'subtitle': 'Indicadores de entrega, faturamento e distribuição por frente de atuação.',
    },
    'pesquisa': {
        'title': 'Pesquisa',
        'subtitle': 'Busca unificada em pedidos, clientes, projetos e contratos.',
    },
    'clientes': {
        'title': 'Clientes',
        'subtitle': 'Base ativa de empresas e projetos atendidos pela BUITY.',
    },
    'contas-clientes': {
        'title': 'Contas de Clientes',
        'subtitle': 'Credenciais, perfis de acesso e status da Área do Cliente.',
    },
    'projetos': {
        'title': 'Projetos',
        'subtitle': 'Acompanhamento de entregas de software, plataformas e marketing.',
    },
    'contratos': {
        'title': 'Contratos',
        'subtitle': 'Instrumentos vigentes, renovações e aderência às políticas da BUITY.',
    },
    'financeiro': {
        'title': 'Financeiro',
        'subtitle': 'Fluxo de recebimentos, faturas e controle operacional.',
    },
    'agenda': {
        'title': 'Agenda interna',
        'subtitle': 'Marcos de entrega, reuniões de alinhamento e janelas de deploy.',
    },
    'comunicacoes': {
        'title': 'Comunicações',
        'subtitle': 'Mensagens de clientes, avisos internos e chamados recentes.',
    },
    'equipe': {
        'title': 'Equipe',
        'subtitle': 'Especialistas alocados em engenharia, design e marketing digital.',
    },
    'configuracoes': {
        'title': 'Configurações',
        'subtitle': 'Parâmetros gerais do painel, domínio e governança da BUITY.',
    },
}

ORDERS = [
    {
        'id': 'PED-1042',
        'client': 'Atlas Logística',
        'service': 'Sistema de Gestão de Entregas',
        'area': 'Sistemas e Softwares',
        'deadline': '18/12/2026',
        'value': 'R$ 14.800,00',
        'status': 'Em andamento',
        'badge': 'lime',
    },
    {
        'id': 'PED-1041',
        'client': 'Vértice Arquitetura',
        'service': 'Identidade Visual + Gestão de Redes',
        'area': 'Marketing Digital',
        'deadline': '12/12/2026',
        'value': 'R$ 4.200,00',
        'status': 'Em revisão',
        'badge': 'neutral',
    },
    {
        'id': 'PED-1040',
        'client': 'Norte Saúde',
        'service': 'Automação de Agendamentos',
        'area': 'Sistemas e Softwares',
        'deadline': '22/12/2026',
        'value': 'R$ 9.500,00',
        'status': 'Aprovado',
        'badge': 'lime',
    },
    {
        'id': 'PED-1039',
        'client': 'Kroma Commerce',
        'service': 'Plataforma Web B2B',
        'area': 'Sistemas e Softwares',
        'deadline': '05/12/2026',
        'value': 'R$ 19.200,00',
        'status': 'Concluído',
        'badge': 'dark',
    },
    {
        'id': 'PED-1038',
        'client': 'Studio Lume',
        'service': 'Planejamento de Presença Digital',
        'area': 'Marketing Digital',
        'deadline': '15/12/2026',
        'value': 'R$ 3.600,00',
        'status': 'Aguardando briefing',
        'badge': 'neutral',
    },
]

CLIENTS = [
    {
        'name': 'Atlas Logística',
        'contact': 'Marcos Ribeiro',
        'email': 'marcos@atlaslog.com.br',
        'segment': 'Logística',
        'projects': 2,
        'status': 'Ativo',
    },
    {
        'name': 'Vértice Arquitetura',
        'contact': 'Camila Duarte',
        'email': 'camila@verticearq.com.br',
        'segment': 'Arquitetura',
        'projects': 1,
        'status': 'Ativo',
    },
    {
        'name': 'Norte Saúde',
        'contact': 'Dr. Felipe Moura',
        'email': 'felipe@nortesaude.com.br',
        'segment': 'Saúde',
        'projects': 2,
        'status': 'Ativo',
    },
    {
        'name': 'Kroma Commerce',
        'contact': 'Renata Costa',
        'email': 'renata@kromacommerce.com.br',
        'segment': 'Varejo B2B',
        'projects': 1,
        'status': 'Ativo',
    },
    {
        'name': 'Studio Lume',
        'contact': 'Thiago Azevedo',
        'email': 'thiago@studiolume.com.br',
        'segment': 'Design',
        'projects': 1,
        'status': 'Onboarding',
    },
]

CLIENT_ACCOUNTS = [
    {
        'account': 'Atlas Logística',
        'email': 'marcos@atlaslog.com.br',
        'role': 'Administrador',
        'last_access': 'Hoje, 17:40',
        'status': 'Ativa',
    },
    {
        'account': 'Vértice Arquitetura',
        'email': 'camila@verticearq.com.br',
        'role': 'Cliente',
        'last_access': 'Hoje, 14:15',
        'status': 'Ativa',
    },
    {
        'account': 'Norte Saúde',
        'email': 'felipe@nortesaude.com.br',
        'role': 'Administrador',
        'last_access': 'Ontem, 19:02',
        'status': 'Ativa',
    },
    {
        'account': 'Studio Lume',
        'email': 'thiago@studiolume.com.br',
        'role': 'Cliente',
        'last_access': 'Pendente',
        'status': 'Convite enviado',
    },
]

PROJECTS = [
    {
        'code': 'PRJ-201',
        'name': 'Portal Operacional Atlas',
        'client': 'Atlas Logística',
        'area': 'Sistemas e Softwares',
        'lead': 'Lucas Almeida',
        'stage': 'Integrações e API',
        'progress': 72,
        'due': '18/12/2026',
    },
    {
        'code': 'PRJ-202',
        'name': 'Rebranding + Social Vértice',
        'client': 'Vértice Arquitetura',
        'area': 'Marketing Digital',
        'lead': 'Beatriz Nogueira',
        'stage': 'Aprovação de artes',
        'progress': 85,
        'due': '12/12/2026',
    },
    {
        'code': 'PRJ-203',
        'name': 'Fluxo Automático Norte Saúde',
        'client': 'Norte Saúde',
        'area': 'Sistemas e Softwares',
        'lead': 'Rafael Tavares',
        'stage': 'Testes internos',
        'progress': 58,
        'due': '22/12/2026',
    },
    {
        'code': 'PRJ-204',
        'name': 'Presença Digital Studio Lume',
        'client': 'Studio Lume',
        'area': 'Marketing Digital',
        'lead': 'Beatriz Nogueira',
        'stage': 'Planejamento estratégico',
        'progress': 30,
        'due': '15/12/2026',
    },
]

CONTRACTS = [
    {
        'number': 'CTR-2026-019',
        'client': 'Atlas Logística',
        'scope': 'Desenvolvimento de Sistema Sob Medida',
        'term': '01/11/2026 — 01/05/2027',
        'value': 'R$ 14.800,00',
        'status': 'Vigente',
    },
    {
        'number': 'CTR-2026-018',
        'client': 'Vértice Arquitetura',
        'scope': 'Gestão de Redes e Identidade Visual',
        'term': '10/10/2026 — 10/04/2027',
        'value': 'R$ 4.200,00 / mês',
        'status': 'Vigente',
    },
    {
        'number': 'CTR-2026-017',
        'client': 'Norte Saúde',
        'scope': 'Automação de Processos Clínicos',
        'term': '15/11/2026 — 15/02/2027',
        'value': 'R$ 9.500,00',
        'status': 'Vigente',
    },
    {
        'number': 'CTR-2026-016',
        'client': 'Studio Lume',
        'scope': 'Planejamento de Presença Digital',
        'term': '01/12/2026 — 01/03/2027',
        'value': 'R$ 3.600,00',
        'status': 'Aguardando assinatura',
    },
]

FINANCE_ENTRIES = [
    {
        'ref': 'FAT-8841',
        'client': 'Atlas Logística',
        'due': '05/12/2026',
        'method': 'PIX',
        'amount': 'R$ 7.400,00',
        'status': 'Pago',
    },
    {
        'ref': 'FAT-8842',
        'client': 'Vértice Arquitetura',
        'due': '10/12/2026',
        'method': 'Boleto',
        'amount': 'R$ 4.200,00',
        'status': 'A receber',
    },
    {
        'ref': 'FAT-8843',
        'client': 'Norte Saúde',
        'due': '12/12/2026',
        'method': 'Transferência',
        'amount': 'R$ 4.750,00',
        'status': 'A receber',
    },
    {
        'ref': 'FAT-8839',
        'client': 'Kroma Commerce',
        'due': '28/11/2026',
        'method': 'PIX',
        'amount': 'R$ 19.200,00',
        'status': 'Pago',
    },
]

AGENDA_ITEMS = [
    {
        'date': '02/12 · 10:00',
        'title': 'Revisão de sprint — Portal Operacional Atlas',
        'owner': 'Lucas Almeida',
        'type': 'Engenharia',
    },
    {
        'date': '02/12 · 15:30',
        'title': 'Apresentação de identidade visual — Vértice',
        'owner': 'Beatriz Nogueira',
        'type': 'Marketing',
    },
    {
        'date': '03/12 · 11:00',
        'title': 'Homologação de automação — Norte Saúde',
        'owner': 'Rafael Tavares',
        'type': 'QA / Deploy',
    },
    {
        'date': '04/12 · 16:00',
        'title': 'Kickoff de presença digital — Studio Lume',
        'owner': 'Índio (Diretoria)',
        'type': 'Comercial',
    },
]

COMMUNICATIONS = [
    {
        'subject': 'Aprovação do layout da tela de pedidos',
        'sender': 'Marcos Ribeiro (Atlas Logística)',
        'channel': 'Área do Cliente',
        'time': 'Hoje, 16:50',
        'status': 'Não lida',
    },
    {
        'subject': 'Envio de briefings de dezembro',
        'sender': 'Camila Duarte (Vértice Arquitetura)',
        'channel': 'E-mail',
        'time': 'Hoje, 13:20',
        'status': 'Lida',
    },
    {
        'subject': 'Janela de deploy programada — buityoficial.com',
        'sender': 'Infraestrutura BUITY',
        'channel': 'Interno',
        'time': 'Hoje, 09:00',
        'status': 'Lida',
    },
    {
        'subject': 'Dúvida sobre política de entrega de sprint',
        'sender': 'Thiago Azevedo (Studio Lume)',
        'channel': 'Área do Cliente',
        'time': 'Ontem, 18:10',
        'status': 'Respondida',
    },
]

TEAM_MEMBERS = [
    {
        'name': 'Índio',
        'role': 'CEO & Direção Geral',
        'area': 'Gestão',
        'projects': 4,
        'status': 'Online',
    },
    {
        'name': 'Lucas Almeida',
        'role': 'Engenheiro de Software Sênior',
        'area': 'Sistemas e Softwares',
        'projects': 2,
        'status': 'Em projeto',
    },
    {
        'name': 'Rafael Tavares',
        'role': 'Especialista em Automação e Backend',
        'area': 'Sistemas e Softwares',
        'projects': 2,
        'status': 'Em projeto',
    },
    {
        'name': 'Beatriz Nogueira',
        'role': 'Estrategista de Marketing e Design',
        'area': 'Marketing Digital',
        'projects': 3,
        'status': 'Online',
    },
]

STATS_BREAKDOWN = [
    {'label': 'Desenvolvimento de Sistemas e Softwares', 'share': 68, 'revenue': 'R$ 43.500,00'},
    {'label': 'Marketing Digital e Identidade Visual', 'share': 32, 'revenue': 'R$ 20.400,00'},
]


def search_records(query):
    term = (query or '').strip().lower()
    if not term:
        return {'orders': [], 'clients': [], 'projects': [], 'contracts': [], 'total': 0}

    orders = [
        o for o in ORDERS
        if term in o['id'].lower() or term in o['client'].lower() or term in o['service'].lower() or term in o['area'].lower()
    ]
    clients = [
        c for c in CLIENTS
        if term in c['name'].lower() or term in c['contact'].lower() or term in c['segment'].lower()
    ]
    projects = [
        p for p in PROJECTS
        if term in p['code'].lower() or term in p['name'].lower() or term in p['client'].lower() or term in p['lead'].lower()
    ]
    contracts = [
        c for c in CONTRACTS
        if term in c['number'].lower() or term in c['client'].lower() or term in c['scope'].lower()
    ]
    return {
        'orders': orders,
        'clients': clients,
        'projects': projects,
        'contracts': contracts,
        'total': len(orders) + len(clients) + len(projects) + len(contracts),
    }
