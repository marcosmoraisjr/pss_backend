import uuid
from django.contrib.auth import get_user_model
from django.contrib.auth.management.commands.createsuperuser import Command as BaseCommand
from django.core.management.base import CommandError

from app_users.models import Avatar


class Command(BaseCommand):
    help = "Cria um superusuário garantindo o CPF no perfil (Avatar)."

    def add_arguments(self, parser):
        super().add_arguments(parser)
        parser.add_argument(
            "--cpf",
            dest="cpf",
            help="CPF do superusuário (obrigatório).",
        )

    def handle(self, *args, **options):
        cpf = options.get("cpf")
        if not cpf:
            cpf = input("CPF: ").strip()
        if not cpf:
            raise CommandError("CPF é obrigatório.")

        if Avatar.objects.filter(cpf=cpf).exists():
            raise CommandError("Já existe um usuário com esse CPF.")

        # Cria o superuser normalmente
        result = super().handle(*args, **options)

        # Atualiza/assegura CPF no Avatar
        username_field = self.UserModel.USERNAME_FIELD
        username_value = options.get(username_field)

        try:
            user = self.UserModel._default_manager.get_by_natural_key(username_value)
        except self.UserModel.DoesNotExist:
            raise CommandError("Superusuário não foi encontrado após a criação.")

        avatar, _ = Avatar.objects.get_or_create(
            user=user, defaults={"cpf": uuid.uuid4().hex[:11]}
        )
        avatar.cpf = cpf
        avatar.save()

        return result
