# app_users/admin.py
import logging

from django.contrib import admin
from django.contrib.auth.admin import UserAdmin, GroupAdmin
from django.contrib.auth.models import User, Group
from django.contrib.auth.forms import UserCreationForm, UserChangeForm
from django.utils.html import format_html, escape
from django.urls import reverse 

from django import forms
from django.apps import apps
from django.core.exceptions import ValidationError
from django.db import transaction, DatabaseError, IntegrityError, connections

from .models import UserProfile, GroupProfile, Address
from .forms import AvatarInlineForm
from simple_history.admin import SimpleHistoryAdmin

logger = logging.getLogger(__name__)

# --------------------------
# UTIL / DETECÇÃO DO MODELO
# --------------------------

def _find_user_custom_model():
    """
    Retorna o modelo que representa a tabela app_user_custom.
    Dado seu models.py, isso será Avatar. Mantemos heurísticas caso mude.
    """
    try:
        return UserProfile
    except Exception:
        pass

    for m in apps.get_models():
        try:
            if getattr(m._meta, "db_table", "") == "app_user_custom":
                return m
        except Exception:
            continue

    for m in apps.get_models():
        try:
            field_names = [f.name for f in m._meta.fields]
            if "user" in field_names or "user_id" in field_names:
                return m
        except Exception:
            continue

    return None


def _find_user_field_name(Model):
    """
    Retorna o nome do campo que referencia o User no Model (ex: 'user' ou 'user_id').
    """
    if Model is None:
        return None

    for f in Model._meta.get_fields():
        try:
            if getattr(f, "related_model", None) is User:
                return f.name
        except Exception:
            continue

    try:
        field_names = [fld.name for fld in Model._meta.fields]
    except Exception:
        field_names = []

    if "user" in field_names:
        return "user"
    if "user_id" in field_names:
        return "user_id"

    for f in Model._meta.fields:
        try:
            t = f.get_internal_type()
            if t in ("IntegerField", "BigIntegerField") and "user" in f.name:
                return f.name
        except Exception:
            continue

    return None


def get_user_custom_instance(user):
    """
    Retorna a instância (Avatar) relacionada ao user, ou None.
    """
    if user is None or not getattr(user, "pk", None):
        return None

    Model = _find_user_custom_model()
    if Model is None:
        return None

    user_field = _find_user_field_name(Model)
    try:
        if user_field:
            fld = None
            try:
                fld = Model._meta.get_field(user_field)
                internal = fld.get_internal_type()
            except Exception:
                internal = None

            if internal in ("IntegerField", "BigIntegerField") or user_field.endswith("_id"):
                lookup = {user_field: user.pk}
            else:
                lookup = {user_field: user}
            return Model.objects.filter(**lookup).first()
    except Exception:
        logger.debug("get_user_custom_instance fallback", exc_info=True)

    try:
        return Model.objects.filter(user_id=user.pk).first()
    except Exception:
        return None


def _create_or_update_user_custom_now(user_pk, cpf_value):
    """
    Função a ser executada pós-commit (fora da transação atual).
    Realiza a criação/atualização do registro app_user_custom de forma segura.
    """
    try:
        Model = _find_user_custom_model()
        if Model is None:
            return

        user_field = _find_user_field_name(Model)

        # obtém a instância do usuário (fora do atomic original)
        UserModel = User
        user = UserModel.objects.get(pk=user_pk)

        if user_field:
            try:
                fld = Model._meta.get_field(user_field)
                internal = fld.get_internal_type()
            except Exception:
                internal = None

            if internal in ("IntegerField", "BigIntegerField") or user_field.endswith("_id"):
                lookup = {user_field: user.pk}
                obj, created = Model.objects.get_or_create(**lookup)
            else:
                obj, created = Model.objects.get_or_create(**{user_field: user})
        else:
            # fallback
            obj, created = Model.objects.get_or_create(user_id=user.pk)

        if hasattr(obj, "cpf"):
            obj.cpf = cpf_value
            try:
                obj.save()
            except IntegrityError:
                # Em caso de conflito aqui, logamos e abortamos; não podemos reverter a transação principal
                logger.exception("IntegrityError ao salvar cpf pós-commit para user %s cpf %s", user_pk, cpf_value)
            except Exception:
                logger.exception("Erro ao salvar campo cpf pós-commit para user %s", user_pk)
    except Exception:
        logger.exception("Erro na criação/atualização pós-commit do app_user_custom para user %s", user_pk)


def get_or_create_user_custom(user):
    """
    Retorna (instância, created) do modelo app_user_custom associado ao user.
    Usado apenas em contextos fora do atomic principal quando possível.
    """
    Model = _find_user_custom_model()
    if Model is None:
        return None, False

    user_field = _find_user_field_name(Model)
    try:
        if user_field:
            try:
                fld = Model._meta.get_field(user_field)
                internal = fld.get_internal_type()
            except Exception:
                internal = None

            if internal in ("IntegerField", "BigIntegerField") or user_field.endswith("_id"):
                lookup = {user_field: user.pk}
                obj, created = Model.objects.get_or_create(**lookup)
                return obj, created
            else:
                obj, created = Model.objects.get_or_create(**{user_field: user})
                return obj, created
    except Exception:
        logger.debug("get_or_create_user_custom fallback", exc_info=True)

    try:
        existing = Model.objects.filter(user_id=user.pk).first()
        if existing:
            return existing, False
        obj = Model.objects.create(user_id=user.pk)
        return obj, True
    except Exception:
        logger.exception("Erro em get_or_create_user_custom")
        return None, False


# --------------------------
# VALIDAÇÃO DE CPF
# --------------------------

def _only_digits(s: str) -> str:
    return "".join(ch for ch in (s or "") if ch.isdigit())


def validate_cpf_digits(cpf_raw: str) -> str:
    cpf = _only_digits(cpf_raw)
    if not cpf:
        raise ValidationError("CPF vazio.")
    if len(cpf) != 11:
        raise ValidationError("CPF deve conter 11 dígitos.")
    if cpf == cpf[0] * 11:
        raise ValidationError("CPF inválido.")

    def _calc_digit(cpf_nums, factor):
        total = 0
        for n in cpf_nums:
            total += int(n) * factor
            factor -= 1
        r = total % 11
        return '0' if r < 2 else str(11 - r)

    base = cpf[:9]
    d1 = _calc_digit(base, 10)
    d2 = _calc_digit(base + d1, 11)
    if cpf[9] != d1 or cpf[10] != d2:
        raise ValidationError("CPF inválido (dígitos verificadores não conferem).")

    return cpf


# --------------------------
# FORMS: Change + Creation
# --------------------------

class CustomUserChangeForm(UserChangeForm):
    cpf = forms.CharField(label="CPF", required=False, max_length=32, help_text="Apenas números ou formatado.")

    class Meta:
        model = User
        fields = "__all__"

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)

        user_instance = getattr(self, "instance", None)
        if user_instance and getattr(user_instance, "pk", None):
            rel = get_user_custom_instance(user_instance)
            cpf_value = None
            try:
                if rel is not None:
                    cpf_value = getattr(rel, "cpf", None)
            except Exception:
                cpf_value = None
            self.fields["cpf"].initial = cpf_value or ""

    def clean_cpf(self):
        raw = self.cleaned_data.get("cpf", None)
        if raw in (None, ""):
            return None

        normalized = validate_cpf_digits(raw)

        Model = _find_user_custom_model()
        if Model is not None and hasattr(Model, "objects") and hasattr(Model, "cpf"):
            current_rel = None
            try:
                current_rel = get_user_custom_instance(getattr(self, "instance", None))
            except Exception:
                current_rel = None
            qs = Model.objects.filter(cpf=normalized)
            if current_rel is not None and getattr(current_rel, "pk", None):
                qs = qs.exclude(pk=current_rel.pk)
            if qs.exists():
                raise ValidationError("CPF já cadastrado para outro usuário.")
        return normalized

    def clean(self):
        cleaned = super().clean()
        try:
            cpf_norm = self.clean_cpf()
            cleaned["cpf"] = cpf_norm
        except ValidationError:
            raise
        return cleaned

    def save(self, commit=True):
        user_obj = super().save(commit=commit)
        cpf_value = self.cleaned_data.get("cpf", None)

        # Agendamos a criação/atualização pós-commit para evitar queries dentro de atomic quebrado.
        try:
            user_pk = user_obj.pk
            transaction.on_commit(lambda: _create_or_update_user_custom_now(user_pk, cpf_value))
        except Exception:
            logger.exception("Falha ao agendar on_commit para salvar cpf do usuário %s", getattr(user_obj, "pk", None))

        return user_obj


class CustomUserCreationForm(UserCreationForm):
    cpf = forms.CharField(label="CPF", required=False, max_length=32, help_text="Apenas números ou formatado.")

    class Meta:
        model = User
        fields = ("username", "cpf", "email")

    def clean_cpf(self):
        raw = self.cleaned_data.get("cpf", None)
        if raw in (None, ""):
            return None

        normalized = validate_cpf_digits(raw)

        Model = _find_user_custom_model()
        if Model is not None and hasattr(Model, "objects") and hasattr(Model, "cpf"):
            if Model.objects.filter(cpf=normalized).exists():
                raise ValidationError("CPF já cadastrado para outro usuário.")
        return normalized

    def save(self, commit=True):
        # Salva o usuário normalmente
        user = super().save(commit=commit)
        cpf_value = self.cleaned_data.get("cpf", None)

        # Agendamos a criação/atualização do profile pós-commit para evitar TransactionManagementError.
        try:
            user_pk = user.pk
            transaction.on_commit(lambda: _create_or_update_user_custom_now(user_pk, cpf_value))
        except Exception:
            logger.exception("Falha ao agendar on_commit para criar cpf do usuário %s", getattr(user, "pk", None))

        return user


# --------------------------
# Group customization (unchanged)
# --------------------------

if Group in admin.site._registry:
    admin.site.unregister(Group)

class GroupProfileInline(admin.StackedInline):
    model = GroupProfile
    can_delete = False
    verbose_name = "Perfil do Grupo"
    verbose_name_plural = "Perfil do Grupo"
    fk_name = "group"
    max_num = 1
    fields = ("active", "description")
    readonly_fields = ()

class CustomGroupAdmin(GroupAdmin):
    inlines = (GroupProfileInline,)
    list_display = ('id', 'name', 'active_display', 'short_description')
    list_per_page = 20

    @admin.display(description="Ativo", boolean=True, ordering="profile__active")
    def active_display(self, obj):
        try:
            return bool(obj.profile.active)
        except Exception:
            return False

    @admin.display(description="Descrição (resumo)")
    def short_description(self, obj):
        try:
            desc = (obj.profile.description or "").strip()
        except Exception:
            desc = ""
        if not desc:
            return "-"
        if len(desc) > 80:
            return desc[:77] + "..."
        return desc

admin.site.register(Group, CustomGroupAdmin)


# --------------------------
# Avatar inline and UserAdmin
# --------------------------

class AvatarInline(admin.StackedInline):
    model = UserProfile
    can_delete = False
    verbose_name_plural = 'Avatar'
    fk_name = 'user'
    max_num = 1
    form = AvatarInlineForm
    fields = (
        ('avatar_upload', 'user_avatar'),
        'avatar_name',
        'avatar_content_type',
        #('phone_country_code', 'phone_area_code', 'phone_number'),
    )
    readonly_fields = ('user_avatar', 'avatar_name', 'avatar_content_type')

    def has_add_permission(self, request, obj=None):
        return False

    def get_formset(self, request, obj=None, **kwargs):
        if obj is not None:
            UserProfile.objects.get_or_create(user=obj)
        return super().get_formset(request, obj, **kwargs)


class AddressInlineForm(forms.ModelForm):
    phone_country_code = forms.CharField(label="Código do País", max_length=3)
    phone_area_code = forms.CharField(label="DDD", max_length=3)
    phone_number = forms.CharField(label="Número do Telefone", max_length=15)

    class Meta:
        model = Address
        fields = "__all__"

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)

        if self.instance and self.instance.user_id:
            profile, _ = UserProfile.objects.get_or_create(user_id=self.instance.user_id)
            self.fields["phone_country_code"].initial = profile.phone_country_code
            self.fields["phone_area_code"].initial = profile.phone_area_code
            self.fields["phone_number"].initial = profile.phone_number

    def save(self, commit=True):
        address = super().save(commit=commit)

        profile, _ = UserProfile.objects.get_or_create(user=address.user)
        profile.phone_country_code = self.cleaned_data["phone_country_code"]
        profile.phone_area_code = self.cleaned_data["phone_area_code"]
        profile.phone_number = self.cleaned_data["phone_number"]
        profile.save()

        return address

class AddressInline(admin.StackedInline):
    model = Address
    form = AddressInlineForm
    can_delete = True
    verbose_name = 'Endereço'
    verbose_name_plural = 'Endereço'
    fk_name = 'user'
    max_num = 1
    extra = 0

    fields = (
        ('zip_code', 'state'),
        'street',
        ('number', 'complement'),
        ('neighborhood', 'city'),
        ('phone_country_code', 'phone_area_code', 'phone_number'),
    )

class CustomUserAdmin(UserAdmin):
    form = CustomUserChangeForm
    add_form = CustomUserCreationForm
    list_per_page = 10
    inlines = (AvatarInline, AddressInline )

    list_display = (
        'avatar_list_display',
        'id',
        'username',
        'cpf_list_display',  # CPF entre usuário e email
        'email',
        'first_name',
        'last_name',
        'is_staff'
    )

    readonly_fields = UserAdmin.readonly_fields + ('id', 'avatar_preview_in_general', 'avatar_list_display')

    @admin.display(description="Avatar")
    def avatar_list_display(self, obj):
        try:
            avatar_obj = obj.avatar
        except UserProfile.DoesNotExist:
            avatar_obj, created = UserProfile.objects.get_or_create(user=obj)

        if avatar_obj and avatar_obj.avatar_bytes:
            url = reverse("app_users:users-avatar", args=[obj.id])
            return format_html(
                '<img src="{}" width="32" height="32" style="border-radius: 5px; object-fit: cover;" />',
                escape(url)
            )
        else:
            return format_html(
                '<span style="display:inline-block; width:32px; height:32px; line-height:32px; text-align:center; font-size:16px; border:1px solid #ccc; border-radius:5px; background-color:#f0f0f0;">👤</span>'
            )

    @admin.display(description="Avatar")
    def avatar_preview_in_general(self, obj):
        if obj is None:
            return ""
        try:
            avatar_obj = obj.avatar
        except UserProfile.DoesNotExist:
            avatar_obj, created = UserProfile.objects.get_or_create(user=obj)
        if avatar_obj and avatar_obj.avatar_bytes:
            url = reverse("app_users:users-avatar", args=[obj.id])
            return format_html(
                '<img src="{}" width="64" height="64" style="border-radius: 5px;" />',
                escape(url)
            )
        else:
            return format_html(
                '<span style="display:inline-block; width:64px; height:64px; line-height:64px; text-align:center; font-size:32px; border:1px solid #ccc; border-radius:5px; background-color:#f0f0f0;">👤</span>'
            )

    @admin.display(description="CPF")
    def cpf_list_display(self, obj):
        try:
            rel = get_user_custom_instance(obj)
            if rel is None:
                return "-"
            cpf = getattr(rel, "cpf", None)
            return cpf or "-"
        except Exception:
            return "-"

    def get_fieldsets(self, request, obj=None):
        if obj:
            fieldsets = (
                (None, {
                    'fields': (
                        'id',
                        'username',
                        'password',
                    ),
                }),
                ('Informações Pessoais', {
                    'fields': ('cpf', 'first_name', 'last_name', 'email')
                }),
                ('Permissões', {
                    'fields': ('is_active', 'is_staff', 'is_superuser', 'groups', 'user_permissions'),
                }),
                ('Datas Importantes', {
                    'fields': ('last_login', 'date_joined'),
                }),
            )
        else:
            fieldsets = super().get_fieldsets(request, obj)
        return fieldsets

    add_fieldsets = (
        (None, {
            'classes': ('wide',),
            'fields': ('username', 'cpf', 'password1', 'password2', 'email'),
        }),
    )

    def save_model(self, request, obj, form, change):
        """
        Salva User e agenda persistência do CPF no modelo Avatar (app_user_custom).
        Protegemos para não fazer queries caso a transação esteja quebrada.
        """
        super().save_model(request, obj, form, change)

        # se a conexão estiver marcada para rollback, não tentamos novas queries
        conn = transaction.get_connection()
        if getattr(conn, "needs_rollback", False):
            return

        cpf_value = None
        try:
            cpf_value = form.cleaned_data.get("cpf", None)
        except Exception:
            cpf_value = None

        if cpf_value in (None, ""):
            cpf_value = None

        # agenda pós-commit para criar/atualizar o registro relacionado
        try:
            user_pk = obj.pk
            transaction.on_commit(lambda: _create_or_update_user_custom_now(user_pk, cpf_value))
        except Exception:
            logger.exception("Falha ao agendar on_commit em save_model para user %s", getattr(obj, "pk", None))

    def get_formsets_with_inlines(self, request, obj=None):
        if obj is None:
            return []
        return super().get_formsets_with_inlines(request, obj)


# Registro final
if User in admin.site._registry:
    del admin.site._registry[User]

admin.site.register(User, CustomUserAdmin)
