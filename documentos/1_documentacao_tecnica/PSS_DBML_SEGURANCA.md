# PSS — DML de Segurança (Django Core)
> Estruturas do `django.contrib`: autenticação, permissões, admin, sessões e sites.  
> Compatível com **dbdiagram.io** (sintaxe DBML).

```dbml
//// =========================================
//// Django Core (auth, contenttypes, admin, sessions, sites)
//// Versão compatível com dbdiagram.io
//// =========================================

//// Função da tabela: Armazena usuários do Django (autenticação, staff/admin, datas de criação/login).
Table auth_user {
  id int [pk, note: 'PK autoincrement']
  password varchar(128)
  last_login timestamptz [null]
  is_superuser bool
  username varchar(150) [unique]
  first_name varchar(150)
  last_name varchar(150)
  email varchar(254)
  is_staff bool
  is_active bool
  date_joined timestamptz
}

//// Função da tabela: Define grupos (funções/roles) para permissões agregadas no Django.
Table auth_group {
  id int [pk]
  name varchar(150) [unique]
}

//// Função da tabela: Mapeia cada Model do Django (app_label+model) para o sistema de permissões.
Table django_content_type {
  id int [pk]
  app_label varchar(100)
  model varchar(100)

  indexes {
    (app_label, model) [unique]
  }
}

//// Função da tabela: Guarda permissões por content_type (add/change/delete/view + custom), com codename único por content type.
Table auth_permission {
  id int [pk]
  name varchar(255)
  content_type_id int [ref: > django_content_type.id]
  codename varchar(100)

  indexes {
    (content_type_id, codename) [unique]
  }
}

//// Função da tabela: Relação N:N entre usuários e grupos (cada linha adiciona um usuário a um grupo).
Table auth_user_groups {
  id int [pk]
  user_id int [ref: > auth_user.id]
  group_id int [ref: > auth_group.id]

  indexes {
    (user_id, group_id) [unique]
  }
}

//// Função da tabela: Relação N:N entre usuários e permissões (permissões diretas ao usuário).
Table auth_user_user_permissions {
  id int [pk]
  user_id int [ref: > auth_user.id]
  permission_id int [ref: > auth_permission.id]

  indexes {
    (user_id, permission_id) [unique]
  }
}

//// Função da tabela: Relação N:N entre grupos e permissões (permissões agregadas por grupo).
Table auth_group_permissions {
  id int [pk]
  group_id int [ref: > auth_group.id]
  permission_id int [ref: > auth_permission.id]

  indexes {
    (group_id, permission_id) [unique]
  }
}

//// Função da tabela: Log do admin do Django (auditoria de ações no admin).
Table django_admin_log {
  id int [pk]
  action_time timestamptz
  object_id text [null]
  object_repr varchar(200)
  action_flag smallint // 1=ADD, 2=CHANGE, 3=DELETE
  change_message text
  content_type_id int [ref: > django_content_type.id, null]
  user_id int [ref: > auth_user.id]
}

//// Função da tabela: Armazena sessões autenticadas dos usuários (server-side sessions).
Table django_session {
  session_key varchar(40) [pk]
  session_data text
  expire_date timestamptz

  indexes {
    (expire_date)
  }
}

//// Função da tabela: Sites/domínios (se usar django.contrib.sites) para multi-site.
Table django_site {
  id int [pk]
  domain varchar(100)
  name varchar(50)
}
```
## Observação final
Este documento **poderá exigir ajustes** ao longo do desenvolvimento para **refletir fielmente as necessidades reais e evoluções do domínio e do produto**.