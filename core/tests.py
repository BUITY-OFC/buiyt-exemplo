import json
from unittest.mock import patch

from django.test import TestCase
from django.urls import reverse
from django.utils.html import escape

import buity_api
from .dashboard_data import BLOG_POSTS, SHOWCASE_PROJECTS
from .models import ChatMessage, ClientAccount, ClientTask


class _DummyHttpResp:
    def __init__(self, payload: dict, status: int = 200):
        self._raw = json.dumps(payload).encode('utf-8')
        self.status = status

    def read(self):
        return self._raw

    def __enter__(self):
        return self

    def __exit__(self, exc_type, exc, tb):
        return False


class CoreViewsTests(TestCase):
    def test_home_has_logo_nav_instagram_and_no_session_or_proxy(self):
        first_response = self.client.get(reverse('core:home'))
        self.assertEqual(first_response.status_code, 200)
        html = first_response.content.decode('utf-8')
        self.assertIn('eagle-buity-symbol-2026.svg', html)
        self.assertIn('https://www.instagram.com/buity.oficial/', html)
        self.assertIn(reverse('core:showcase_list'), html)
        self.assertIn(reverse('core:solutions_hub'), html)
        self.assertIn(reverse('core:blog_list'), html)
        self.assertIn('shape-divider', html)
        self.assertNotIn('proxy', html.lower())

        session = self.client.session
        self.assertIsNotNone(session.session_key)
        self.assertEqual(session['visits'], 1)
        self.assertNotIn('Sessão:', html)
        self.assertNotIn(session.session_key[:10], html)

    def test_home_recovers_from_stale_session_cookie(self):
        self.client.cookies['sessionid'] = 'stale-nonexistent-session-key'
        response = self.client.get(reverse('core:home'))
        self.assertEqual(response.status_code, 200)
        self.assertIsNotNone(self.client.session.session_key)
        self.assertNotEqual(self.client.session.session_key, 'stale-nonexistent-session-key')
        self.assertEqual(self.client.session['visits'], 1)

    def test_showcase_gallery_and_live_subsites_render(self):
        gallery_res = self.client.get(reverse('core:showcase_list'))
        self.assertEqual(gallery_res.status_code, 200)
        self.assertContains(gallery_res, 'Forno Nobre')

        for proj in SHOWCASE_PROJECTS:
            sub_res = self.client.get(reverse('core:showcase_detail', args=[proj['slug']]))
            self.assertEqual(sub_res.status_code, 200, msg=f"Failed on subsite {proj['slug']}")
            self.assertContains(sub_res, 'Subsite ao Vivo')
            self.assertContains(sub_res, escape(proj['title']))

        self.assertEqual(self.client.get(reverse('core:showcase_detail', args=['inexistente'])).status_code, 404)

    @patch('core.dashboard_data.urllib.request.urlopen')
    def test_solutions_processos_and_cnpj_subsites_censor_sensitive_data(self, mock_urlopen):
        hub_res = self.client.get(reverse('core:solutions_hub'))
        self.assertEqual(hub_res.status_code, 200)
        self.assertContains(hub_res, 'Consulta Processual Unificada')
        self.assertContains(hub_res, 'Consulta Cadastral de CNPJ')

        fake_proc = {
            'documento_consultado': '0003503-18.2026.8.05.0191',
            'resultado': {
                'data': {
                    'numeroProcesso': '0003503-18.2026.8.05.0191',
                    'nomeTribunal': 'Tribunal de Justiça do Estado da Bahia',
                    'estado': 'Bahia',
                    'orgaoJulgador': '2ª VARA DO SISTEMA DOS JUIZADOS',
                    'assunto': 'Contratos Bancários',
                    'parteAtiva': 'LINDOMAR SA DE SOUZA',
                    'partePassiva': 'MISTIC TECNOLOGIAS LTDA',
                    'advogados': [{'nome': 'VITOR DANTAS BEZERRA', 'numeroOab': '12345', 'ufOab': 'BA'}],
                    'linkedDocuments': ['53.626.720/0001-23', '027.881.005-58'],
                    'movements': [{'data': '29/10/2026', 'descricao': 'Distribuição CPF 027.881.005-58'}],
                }
            },
        }
        mock_urlopen.return_value = _DummyHttpResp(fake_proc, 200)

        proc_res = self.client.get(reverse('core:solution_processos') + '?numero=0003503-18.2026.8.05.0191')
        self.assertEqual(proc_res.status_code, 200)
        proc_html = proc_res.content.decode('utf-8')
        self.assertIn('0003503-18.2026.8.05.0191', proc_html)
        self.assertIn('DADOS SENSÍVEIS CENSURADOS', proc_html)
        self.assertNotIn('LINDOMAR SA DE SOUZA', proc_html)
        self.assertNotIn('027.881.005-58', proc_html)
        self.assertIn('Authorization: Bearer buitytoken', proc_html)

        fake_cnpj = {
            'data': {
                'cnpj': '07575096000165',
                'razao_social': 'JAVE CONSTRUCOES E INCORPORACOES LTDA',
                'situacao_cadastral': 'Ativa',
                'municipio': 'VILA VELHA',
                'uf': 'ES',
                'logradouro': 'RUA EXEMPLO',
                'bairro': 'ITAPUA',
                'cep': '29101770',
                'email': 'RICARDO@JAVECONSTRUTORA.COM.BR',
                'telefones': [{'ddd': '27', 'numero': '33491234'}],
                'cnaes': [{'codigo': '4120400', 'descricao': 'Construção de edifícios', 'is_principal': True}],
                'qsa': [{'nome_socio': 'JOSE LUIZ NUNES', 'qualificacao_socio': 'Administrador', 'cnpj_cpf_socio': '***092105**'}],
            }
        }
        mock_urlopen.return_value = _DummyHttpResp(fake_cnpj, 200)

        cnpj_res = self.client.get(reverse('core:solution_cnpj') + '?cnpj=07.575.096/0001-65')
        self.assertEqual(cnpj_res.status_code, 200)
        cnpj_html = cnpj_res.content.decode('utf-8')
        self.assertIn('JAVE CONSTRUCOES E INCORPORACOES LTDA', cnpj_html)
        self.assertNotIn('RICARDO@JAVECONSTRUTORA.COM.BR', cnpj_html)
        self.assertNotIn('33491234', cnpj_html)
        self.assertNotIn('JOSE LUIZ NUNES', cnpj_html)
        self.assertIn('Usar sem limites', cnpj_html)

    def test_unlimited_contact_requires_login_then_opens_client_chat(self):
        anon_res = self.client.get(reverse('core:contact_unlimited') + '?plano=processos')
        self.assertEqual(anon_res.status_code, 302)
        self.assertIn(reverse('core:auth'), anon_res.url)

        login_res = self.client.post(
            reverse('core:auth'),
            {
                'action': 'cadastro',
                'name': 'Carla Mendes',
                'email': 'carla@empresa.com.br',
                'company': 'Mendes Tech',
                'password': 'segura',
                'password_confirm': 'segura',
                'next': reverse('core:contact_unlimited') + '?plano=processos',
            },
        )
        self.assertRedirects(login_res, reverse('core:contact_unlimited') + '?plano=processos', fetch_redirect_response=False)

        follow_res = self.client.get(login_res.url)
        self.assertRedirects(follow_res, reverse('core:client_portal'))
        self.assertTrue(
            ChatMessage.objects.filter(
                client__email='carla@empresa.com.br',
                sender_role='client',
                content__icontains='Sem Limites',
            ).exists()
        )

    def test_realtime_chat_and_admin_task_creation_flow(self):
        # 1. Cliente entra no sistema -> cai no chat em tempo real sem aba de APIs
        self.client.post(
            reverse('core:auth'),
            {
                'action': 'cadastro',
                'name': 'Pedro Alves',
                'email': 'pedro@pizzaria.com.br',
                'company': 'Pizzaria Pedro',
                'password': '123',
                'password_confirm': '123',
            },
        )
        portal_res = self.client.get(reverse('core:client_portal'))
        self.assertEqual(portal_res.status_code, 200)
        self.assertContains(portal_res, 'Canal Direto com Atendente')
        self.assertNotContains(portal_res, 'Chave de acesso para APIs')

        # 2. Cliente envia mensagem em tempo real
        msg_res = self.client.post(
            reverse('core:client_send_message'),
            {'content': 'Quero fechar um site de pizzaria!'},
        )
        self.assertEqual(msg_res.status_code, 200)
        self.assertEqual(msg_res.json()['message']['content'], 'Quero fechar um site de pizzaria!')

        client_obj = ClientAccount.objects.get(email='pedro@pizzaria.com.br')

        # 3. Atendente vê no painel de gestão, responde e cria uma Tarefa + uma Sessão de Suporte
        inbox_res = self.client.get(reverse('core:admin_inbox') + f'?cliente={client_obj.id}')
        self.assertEqual(inbox_res.status_code, 200)
        self.assertContains(inbox_res, 'Quero fechar um site de pizzaria!')

        reply_res = self.client.post(
            reverse('core:admin_send_message'),
            {'client_id': client_obj.id, 'sender_name': 'Atendente BUITY', 'content': 'Combinado, vou abrir a tarefa agora!'},
        )
        self.assertEqual(reply_res.status_code, 200)

        create_task_res = self.client.post(
            reverse('core:admin_create_task'),
            {
                'client_id': client_obj.id,
                'kind': 'projeto',
                'title': 'Site Pizzaria Pedro',
                'agreed_value': 'R$ 3.200,00',
                'deadline': '20/12/2026',
                'description': 'Cardápio interativo e sacola PIX.',
            },
        )
        self.assertEqual(create_task_res.status_code, 302)
        task = ClientTask.objects.get(client=client_obj, title='Site Pizzaria Pedro')

        # 4. Cliente sincroniza em tempo real e vê a nova sessão da tarefa + chat exclusivo da tarefa
        sync_res = self.client.get(reverse('core:client_sync_api') + '?after_id=0')
        self.assertEqual(sync_res.status_code, 200)
        sync_json = sync_res.json()
        self.assertTrue(any(t['title'] == 'Site Pizzaria Pedro' for t in sync_json['tasks']))

        task_res = self.client.get(reverse('core:client_task_detail', args=[task.id]))
        self.assertEqual(task_res.status_code, 200)
        self.assertContains(task_res, 'Chat Exclusivo desta Sessão')
        self.assertContains(task_res, 'R$ 3.200,00')

        task_msg_res = self.client.post(
            reverse('core:client_send_message'),
            {'task_id': task.id, 'content': 'Segue a paleta de cores da pizzaria.'},
        )
        self.assertEqual(task_msg_res.status_code, 200)
        self.assertTrue(task.messages.filter(content='Segue a paleta de cores da pizzaria.').exists())

        # 5. Gestão atualiza andamento da tarefa
        up_res = self.client.post(
            reverse('core:admin_update_task', args=[task.id]),
            {'status': 'revisao', 'progress': 80, 'agreed_value': 'R$ 3.200,00', 'deadline': '20/12/2026', 'description': 'Pronto para revisão.'},
        )
        self.assertRedirects(up_res, reverse('core:admin_task_detail', args=[task.id]))
        task.refresh_from_db()
        self.assertEqual(task.progress, 80)
        self.assertEqual(task.status, 'revisao')

    def test_blog_and_sitemap_xml(self):
        blog_res = self.client.get(reverse('core:blog_list'))
        self.assertEqual(blog_res.status_code, 200)
        for post in BLOG_POSTS:
            self.assertContains(blog_res, post['cover_static'])
            detail_res = self.client.get(reverse('core:blog_detail', args=[post['slug']]))
            self.assertEqual(detail_res.status_code, 200)
            self.assertContains(detail_res, post['title'])

        sitemap_res = self.client.get(reverse('core:sitemap_xml'))
        self.assertEqual(sitemap_res.status_code, 200)
        self.assertEqual(sitemap_res['Content-Type'], 'application/xml; charset=utf-8')
        xml = sitemap_res.content.decode('utf-8')
        self.assertIn('/solucoes/consulta-processual/', xml)
        self.assertIn('/solucoes/consulta-cnpj/', xml)
        self.assertIn('/projetos/forno-nobre-pizzaria/', xml)
        self.assertIn(f"/blog/{BLOG_POSTS[0]['slug']}/", xml)

    def test_health_returns_json_ok(self):
        response = self.client.get(reverse('core:health'))
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json(), {'status': 'ok'})


class BuityApiProcessosProxyTests(TestCase):
    def setUp(self):
        buity_api._rate_buckets.clear()
        self.api_client = buity_api.app.test_client()
        self.auth_headers = {'Authorization': f'Bearer {buity_api.PUBLIC_BEARER_TOKEN}'}

    def test_root_lists_processos_routes(self):
        res = self.api_client.get('/')
        self.assertEqual(res.status_code, 200)
        rotas = res.get_json()['data']['rotas']
        self.assertIn('processos_query', rotas)
        self.assertIn('processos_path', rotas)

    def test_processos_requires_bearer_token(self):
        no_token = self.api_client.get('/processos?cpfOuCnpj=07575096000165')
        self.assertEqual(no_token.status_code, 401)

        bad_token = self.api_client.get(
            '/processos?cpfOuCnpj=07575096000165',
            headers={'Authorization': 'Bearer invalido'},
        )
        self.assertEqual(bad_token.status_code, 401)

    def test_processos_validates_cpf_cnpj_or_cnj_digits(self):
        res = self.api_client.get('/processos?cpfOuCnpj=12345', headers=self.auth_headers)
        self.assertEqual(res.status_code, 400)
        self.assertIn('erro', res.get_json()['data'])

    @patch('buity_api.urllib.request.urlopen')
    def test_processos_proxies_query_path_and_20_digit_cnj_number(self, mock_urlopen):
        fake_payload = {
            'documento_consultado': '0003503-18.2026.8.05.0191',
            'resultado': {'data': {'numeroProcesso': '0003503-18.2026.8.05.0191'}},
            'status_code': 200,
        }
        mock_urlopen.side_effect = lambda req, timeout=None: _DummyHttpResp(fake_payload, 200)

        res_cnj = self.api_client.get('/processos?cpfOuCnpj=00035031820268050191', headers=self.auth_headers)
        self.assertEqual(res_cnj.status_code, 200)
        called_cnj_url = mock_urlopen.call_args[0][0].full_url
        self.assertIn('0003503-18.2026.8.05.0191', called_cnj_url)

        res_path = self.api_client.get('/processos/12345678901', headers=self.auth_headers)
        self.assertEqual(res_path.status_code, 200)
        called_cpf_url = mock_urlopen.call_args[0][0].full_url
        self.assertIn('cpfOuCnpj=12345678901', called_cpf_url)

    @patch('buity_api.urllib.request.urlopen')
    def test_processos_enforces_same_rate_limit(self, mock_urlopen):
        mock_urlopen.side_effect = lambda req, timeout=None: _DummyHttpResp({'ok': True}, 200)

        for _ in range(buity_api.RATE_LIMIT_MAX):
            ok_res = self.api_client.get('/processos?cpfOuCnpj=07575096000165', headers=self.auth_headers)
            self.assertEqual(ok_res.status_code, 200)

        blocked_res = self.api_client.get('/processos?cpfOuCnpj=07575096000165', headers=self.auth_headers)
        self.assertEqual(blocked_res.status_code, 429)
        self.assertIn('Retry-After', blocked_res.headers)
