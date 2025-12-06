from django.db import migrations

class Migration(migrations.Migration):

    dependencies = [
        ('app_users', '0008_mark_userprofile_as_removed'),
    ]

    operations = [
        # Migration vazia: confirma que o estado atual é o correto
        # e interrompe o ciclo do DeleteModel sugerido.
    ]
