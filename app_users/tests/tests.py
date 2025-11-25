# app_users/tests/tests.py
from django.test import TestCase
from django.contrib.auth import get_user_model
from django.core.files.uploadedfile import SimpleUploadedFile
from django.db import models
from django.utils import timezone

from app_users.models import Avatar

User = get_user_model()


class AvatarModelTests(TestCase):
    def setUp(self):
        self.user = User.objects.create_user(
            username='testuser',
            email='test@example.com',
            password='testpass123'
        )

    def _dummy_for_field(self, field):
        """
        Retorna um valor de teste apropriado para o tipo de campo passado.
        """
        # File / Image
        if isinstance(field, (models.ImageField, models.FileField)):
            # cria um arquivo simples (GIF header mínimo) para simular upload
            return SimpleUploadedFile(
                name=(field.name or "file") + ".png",
                content=b"GIF87a\x01\x00\x01\x00\x80\x00\x00\x00\x00\x00\xff\xff\xff!\xf9\x04\x01\n\x00\x01\x00,\x00\x00\x00\x00\x01\x00\x01\x00\x00\x02\x02D\x01\x00;",
                content_type="image/png"
            )

        if isinstance(field, models.CharField):
            max_len = getattr(field, "max_length", None)
            value = "x"
            if max_len:
                value = "x" * min(10, max_len)
            return value

        if isinstance(field, models.TextField):
            return "texto de teste"

        if isinstance(field, models.BooleanField):
            return False

        if isinstance(field, models.IntegerField):
            return 1

        if isinstance(field, models.FloatField):
            return 1.0

        if isinstance(field, models.DecimalField):
            return "1.0"

        if isinstance(field, models.DateTimeField):
            return timezone.now()

        if isinstance(field, models.DateField):
            return timezone.now().date()

        return None

    def test_create_avatar(self):
        """
        Cria (ou atualiza) uma instância de Avatar preenchendo automaticamente
        campos obrigatórios. Usa update_or_create para evitar UniqueViolation
        caso já exista um Avatar para o mesmo User (OneToOne/unique FK).
        """
        model_fields = Avatar._meta.fields
        create_kwargs = {}

        for field in model_fields:
            # ignorar AutoField / primary key
            if getattr(field, "primary_key", False):
                continue

            # Se for ForeignKey para o model User -> atribui self.user
            if getattr(field, "remote_field", None) and getattr(field.remote_field, "model", None) is User:
                create_kwargs[field.name] = self.user
                continue

            # ForeignKey para outro model obrigatório -> pedir fixture (melhor falha explícita)
            if getattr(field, "remote_field", None) and getattr(field.remote_field, "model", None) is not None:
                if not field.null and field.default is models.fields.NOT_PROVIDED:
                    self.fail(
                        f"Campo ForeignKey obrigatório '{field.name}' para model {field.remote_field.model.__name__} "
                        "encontrado no Avatar. Crie uma fixture para esse model ou ajuste o teste."
                    )
                continue

            # Se campo aceita null e não tem default, podemos pular
            if field.null and field.default is models.fields.NOT_PROVIDED:
                continue

            # Se tem default explícito, não precisamos setar
            if field.default is not models.fields.NOT_PROVIDED:
                continue

            val = self._dummy_for_field(field)
            if val is not None:
                create_kwargs[field.name] = val
                continue

            if not field.null and field.default is models.fields.NOT_PROVIDED:
                self.fail(
                    f"Não sei preencher automaticamente o campo obrigatório '{field.name}' ({field.__class__.__name__}). "
                    "Edite o teste para fornecer um valor ou crie fixtures necessárias."
                )

        # Separar lookup (campos que identificam a instância — ex.: user) e defaults
        lookup = {}
        defaults = {}

        # normalmente se há um FK/OneToOne para User, usaremos este campo como lookup
        # priorizamos qualquer campo cujo valor seja uma instância de User
        for k, v in create_kwargs.items():
            if isinstance(v, User):
                lookup[k] = v
            else:
                defaults[k] = v

        # Se não houver lookup (raro), criamos diretamente com update_or_create usando pk não fornecido:
        if lookup:
            avatar, created = Avatar.objects.update_or_create(defaults=defaults, **lookup)
        else:
            # não há campo identificador — criar normalmente
            # mas para evitar UniqueViolation em caso de constraints, primeiro usamos get to check
            # tentamos criar; se houver IntegrityError, falaremos claramente
            avatar = Avatar.objects.create(**create_kwargs)
            created = True

        # asserts genéricos
        self.assertIsNotNone(avatar.pk, "Avatar não foi salvo (pk é None).")

        # verificar se existe um campo relacionando ao User e garantir que aponta para self.user
        user_field_names = [f.name for f in model_fields if getattr(f.remote_field, "model", None) is User]
        if user_field_names:
            first_user_field = user_field_names[0]
            self.assertEqual(getattr(avatar, first_user_field), self.user)
