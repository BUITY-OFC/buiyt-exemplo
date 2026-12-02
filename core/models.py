from django.contrib.auth.hashers import check_password, make_password
from django.db import models


class ClientAccount(models.Model):
    name = models.CharField(max_length=140)
    email = models.EmailField(unique=True)
    password_hash = models.CharField(max_length=256)
    company = models.CharField(max_length=140, blank=True, default='')
    phone = models.CharField(max_length=40, blank=True, default='')
    created_at = models.DateTimeField(auto_now_add=True)
    last_seen = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ['-last_seen', '-created_at']

    def set_raw_password(self, raw_password: str) -> None:
        self.password_hash = make_password(raw_password)

    def check_raw_password(self, raw_password: str) -> bool:
        return check_password(raw_password, self.password_hash)

    def __str__(self) -> str:
        return f'{self.name} <{self.email}>'


class ClientTask(models.Model):
    KIND_CHOICES = [
        ('projeto', 'Projeto / Sistema'),
        ('suporte', 'Suporte Técnico'),
        ('api', 'Plano Sem Limites'),
        ('marketing', 'Marketing Digital'),
    ]
    STATUS_CHOICES = [
        ('aguardando', 'Aguardando Início'),
        ('em_andamento', 'Em Andamento'),
        ('revisao', 'Em Homologação'),
        ('concluida', 'Concluída'),
    ]

    client = models.ForeignKey(ClientAccount, on_delete=models.CASCADE, related_name='tasks')
    code = models.CharField(max_length=24, unique=True)
    kind = models.CharField(max_length=24, choices=KIND_CHOICES, default='projeto')
    title = models.CharField(max_length=180)
    description = models.TextField(blank=True, default='')
    status = models.CharField(max_length=24, choices=STATUS_CHOICES, default='em_andamento')
    progress = models.PositiveSmallIntegerField(default=15)
    agreed_value = models.CharField(max_length=60, blank=True, default='Sob acordo')
    deadline = models.CharField(max_length=60, blank=True, default='Em definição')
    seen_by_client = models.BooleanField(default=False)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ['-created_at']

    @property
    def status_label(self) -> str:
        return dict(self.STATUS_CHOICES).get(self.status, self.status)

    @property
    def kind_label(self) -> str:
        return dict(self.KIND_CHOICES).get(self.kind, self.kind)

    @property
    def badge_class(self) -> str:
        if self.status in ('em_andamento', 'concluida'):
            return 'lime'
        if self.status == 'revisao':
            return 'dark'
        return 'neutral'

    def __str__(self) -> str:
        return f'{self.code} — {self.title}'


class ChatMessage(models.Model):
    ROLE_CHOICES = [
        ('client', 'Cliente'),
        ('admin', 'Atendente BUITY'),
        ('system', 'Sistema'),
    ]

    client = models.ForeignKey(ClientAccount, on_delete=models.CASCADE, related_name='messages')
    task = models.ForeignKey(
        ClientTask,
        null=True,
        blank=True,
        on_delete=models.CASCADE,
        related_name='messages',
    )
    sender_role = models.CharField(max_length=16, choices=ROLE_CHOICES)
    sender_name = models.CharField(max_length=120)
    content = models.TextField()
    read_by_client = models.BooleanField(default=False)
    read_by_admin = models.BooleanField(default=False)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['created_at', 'id']

    def __str__(self) -> str:
        scope = self.task.code if self.task_id else 'Atendimento'
        return f'[{scope}] {self.sender_name}: {self.content[:40]}'
