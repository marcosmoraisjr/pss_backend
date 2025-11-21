-- Backup gerado via exec_backup_postgres.py
-- Data: 2025-11-21T10:17:55.343980


-- Tabela: app_users_user
DROP TABLE IF EXISTS "app_users_user" CASCADE;
CREATE TABLE "app_users_user" (
  "password" varchar(128) NOT NULL,
  "last_login" timestamp with time zone,
  "is_superuser" boolean NOT NULL,
  "id" uuid NOT NULL,
  "name" varchar(150) NOT NULL,
  "cpf" varchar(14) NOT NULL,
  "email" varchar(254) NOT NULL,
  "phone" varchar(20) NOT NULL,
  "is_active" boolean NOT NULL,
  "is_staff" boolean NOT NULL,
  "created_at" timestamp with time zone NOT NULL,
  "updated_at" timestamp with time zone NOT NULL
);
ALTER TABLE "app_users_user" ADD PRIMARY KEY ("id");

-- Tabela: app_users_user_groups
DROP TABLE IF EXISTS "app_users_user_groups" CASCADE;
CREATE TABLE "app_users_user_groups" (
  "id" bigint NOT NULL,
  "user_id" uuid NOT NULL,
  "group_id" integer NOT NULL
);
ALTER TABLE "app_users_user_groups" ADD PRIMARY KEY ("id");

-- Tabela: app_users_user_user_permissions
DROP TABLE IF EXISTS "app_users_user_user_permissions" CASCADE;
CREATE TABLE "app_users_user_user_permissions" (
  "id" bigint NOT NULL,
  "user_id" uuid NOT NULL,
  "permission_id" integer NOT NULL
);
ALTER TABLE "app_users_user_user_permissions" ADD PRIMARY KEY ("id");

-- Tabela: auth_group
DROP TABLE IF EXISTS "auth_group" CASCADE;
CREATE TABLE "auth_group" (
  "id" integer NOT NULL,
  "name" varchar(150) NOT NULL
);
ALTER TABLE "auth_group" ADD PRIMARY KEY ("id");

-- Tabela: auth_group_permissions
DROP TABLE IF EXISTS "auth_group_permissions" CASCADE;
CREATE TABLE "auth_group_permissions" (
  "id" bigint NOT NULL,
  "group_id" integer NOT NULL,
  "permission_id" integer NOT NULL
);
ALTER TABLE "auth_group_permissions" ADD PRIMARY KEY ("id");

-- Tabela: auth_permission
DROP TABLE IF EXISTS "auth_permission" CASCADE;
CREATE TABLE "auth_permission" (
  "id" integer NOT NULL,
  "name" varchar(255) NOT NULL,
  "content_type_id" integer NOT NULL,
  "codename" varchar(100) NOT NULL
);
ALTER TABLE "auth_permission" ADD PRIMARY KEY ("id");

-- Tabela: django_admin_log
DROP TABLE IF EXISTS "django_admin_log" CASCADE;
CREATE TABLE "django_admin_log" (
  "id" integer NOT NULL,
  "action_time" timestamp with time zone NOT NULL,
  "object_id" text,
  "object_repr" varchar(200) NOT NULL,
  "action_flag" smallint NOT NULL,
  "change_message" text NOT NULL,
  "content_type_id" integer,
  "user_id" uuid NOT NULL
);
ALTER TABLE "django_admin_log" ADD PRIMARY KEY ("id");

-- Tabela: django_content_type
DROP TABLE IF EXISTS "django_content_type" CASCADE;
CREATE TABLE "django_content_type" (
  "id" integer NOT NULL,
  "app_label" varchar(100) NOT NULL,
  "model" varchar(100) NOT NULL
);
ALTER TABLE "django_content_type" ADD PRIMARY KEY ("id");

-- Tabela: django_migrations
DROP TABLE IF EXISTS "django_migrations" CASCADE;
CREATE TABLE "django_migrations" (
  "id" bigint NOT NULL,
  "app" varchar(255) NOT NULL,
  "name" varchar(255) NOT NULL,
  "applied" timestamp with time zone NOT NULL
);
ALTER TABLE "django_migrations" ADD PRIMARY KEY ("id");

-- Tabela: django_session
DROP TABLE IF EXISTS "django_session" CASCADE;
CREATE TABLE "django_session" (
  "session_key" varchar(40) NOT NULL,
  "session_data" text NOT NULL,
  "expire_date" timestamp with time zone NOT NULL
);
ALTER TABLE "django_session" ADD PRIMARY KEY ("session_key");

-- Tabela: orders
DROP TABLE IF EXISTS "orders" CASCADE;
CREATE TABLE "orders" (
  "id" uuid NOT NULL,
  "status" varchar(20) NOT NULL,
  "payment_method" varchar(20) NOT NULL,
  "total_amount" integer NOT NULL,
  "amount_paid" integer,
  "payment_gateway" varchar(50),
  "gateway_transaction_id" varchar(255),
  "gateway_payload" jsonb,
  "card_last4" varchar(4),
  "card_brand" varchar(30),
  "card_holder_name" varchar(255),
  "installments" smallint,
  "pix_qr_code_payload" text,
  "pix_qr_code_image_url" text,
  "pix_expires_at" timestamp with time zone,
  "created_at" timestamp with time zone NOT NULL,
  "updated_at" timestamp with time zone NOT NULL,
  "paid_at" timestamp with time zone,
  "expires_at" timestamp with time zone,
  "user_id" uuid NOT NULL
);
ALTER TABLE "orders" ADD PRIMARY KEY ("id");

-- Tabela: raffle_images
DROP TABLE IF EXISTS "raffle_images" CASCADE;
CREATE TABLE "raffle_images" (
  "id" uuid NOT NULL,
  "image_url" text NOT NULL,
  "sort_order" integer NOT NULL,
  "created_at" timestamp with time zone NOT NULL,
  "raffle_id" uuid NOT NULL
);
ALTER TABLE "raffle_images" ADD PRIMARY KEY ("id");

-- Tabela: raffles
DROP TABLE IF EXISTS "raffles" CASCADE;
CREATE TABLE "raffles" (
  "id" uuid NOT NULL,
  "title" character varying NOT NULL,
  "slug" varchar(50) NOT NULL,
  "description" text,
  "ticket_price" integer NOT NULL,
  "max_tickets" integer NOT NULL,
  "max_tickets_per_user" integer,
  "draw_at" timestamp with time zone NOT NULL,
  "status" character varying NOT NULL,
  "created_at" timestamp with time zone NOT NULL,
  "updated_at" timestamp with time zone NOT NULL
);
ALTER TABLE "raffles" ADD PRIMARY KEY ("id");

-- Tabela: tickets
DROP TABLE IF EXISTS "tickets" CASCADE;
CREATE TABLE "tickets" (
  "id" uuid NOT NULL,
  "number" integer NOT NULL,
  "status" varchar(20) NOT NULL,
  "reserved_until" timestamp with time zone,
  "purchased_at" timestamp with time zone,
  "created_at" timestamp with time zone NOT NULL,
  "order_id" uuid,
  "raffle_id" uuid NOT NULL,
  "user_id" uuid NOT NULL
);
ALTER TABLE "tickets" ADD PRIMARY KEY ("id");

-- Tabela: token_blacklist_blacklistedtoken
DROP TABLE IF EXISTS "token_blacklist_blacklistedtoken" CASCADE;
CREATE TABLE "token_blacklist_blacklistedtoken" (
  "id" bigint NOT NULL,
  "blacklisted_at" timestamp with time zone NOT NULL,
  "token_id" bigint NOT NULL
);
ALTER TABLE "token_blacklist_blacklistedtoken" ADD PRIMARY KEY ("id");

-- Tabela: token_blacklist_outstandingtoken
DROP TABLE IF EXISTS "token_blacklist_outstandingtoken" CASCADE;
CREATE TABLE "token_blacklist_outstandingtoken" (
  "id" bigint NOT NULL,
  "token" text NOT NULL,
  "created_at" timestamp with time zone,
  "expires_at" timestamp with time zone NOT NULL,
  "user_id" uuid,
  "jti" varchar(255) NOT NULL
);
ALTER TABLE "token_blacklist_outstandingtoken" ADD PRIMARY KEY ("id");

-- Dados: app_users_user
pbkdf2_sha256$1000000$0aavxd2w6cYgvGZe0eFQBE$jVxl+8z3WVW1X2EvIMERD6gZTPBsYwgDyomzuaGcgSk=,2025-11-21 07:26:56.883359+00,t,9edb3f35-5524-417a-b03e-8fb7e9549622,Vinicius Andrade Moreira,05895003508,vinigta30@gmail.com,73982505661,t,t,2025-11-21 06:37:37.620808+00,2025-11-21 06:37:37.620808+00
\.

-- Dados: app_users_user_groups
\.

-- Dados: app_users_user_user_permissions
\.

-- Dados: auth_group
\.

-- Dados: auth_group_permissions
\.

-- Dados: auth_permission
1,Can add log entry,1,add_logentry
2,Can change log entry,1,change_logentry
3,Can delete log entry,1,delete_logentry
4,Can view log entry,1,view_logentry
5,Can add permission,2,add_permission
6,Can change permission,2,change_permission
7,Can delete permission,2,delete_permission
8,Can view permission,2,view_permission
9,Can add group,3,add_group
10,Can change group,3,change_group
11,Can delete group,3,delete_group
12,Can view group,3,view_group
13,Can add content type,4,add_contenttype
14,Can change content type,4,change_contenttype
15,Can delete content type,4,delete_contenttype
16,Can view content type,4,view_contenttype
17,Can add session,5,add_session
18,Can change session,5,change_session
19,Can delete session,5,delete_session
20,Can view session,5,view_session
21,Can add Blacklisted Token,6,add_blacklistedtoken
22,Can change Blacklisted Token,6,change_blacklistedtoken
23,Can delete Blacklisted Token,6,delete_blacklistedtoken
24,Can view Blacklisted Token,6,view_blacklistedtoken
25,Can add Outstanding Token,7,add_outstandingtoken
26,Can change Outstanding Token,7,change_outstandingtoken
27,Can delete Outstanding Token,7,delete_outstandingtoken
28,Can view Outstanding Token,7,view_outstandingtoken
29,Can add Rifa,8,add_raffle
30,Can change Rifa,8,change_raffle
31,Can delete Rifa,8,delete_raffle
32,Can view Rifa,8,view_raffle
33,Can add Imagem da rifa,9,add_raffleimage
34,Can change Imagem da rifa,9,change_raffleimage
35,Can delete Imagem da rifa,9,delete_raffleimage
36,Can view Imagem da rifa,9,view_raffleimage
37,Can add user,10,add_user
38,Can change user,10,change_user
39,Can delete user,10,delete_user
40,Can view user,10,view_user
41,Can add Bilhete,11,add_ticket
42,Can change Bilhete,11,change_ticket
43,Can delete Bilhete,11,delete_ticket
44,Can view Bilhete,11,view_ticket
45,Can add Pedido,12,add_order
46,Can change Pedido,12,change_order
47,Can delete Pedido,12,delete_order
48,Can view Pedido,12,view_order
\.

-- Dados: django_admin_log
1,2025-11-21 08:14:33.880778+00,324aebf6-deb3-4654-88fd-6ad53f75cbff,Raffle object (324aebf6-deb3-4654-88fd-6ad53f75cbff),1,"[{""added"": {}}]",8,9edb3f35-5524-417a-b03e-8fb7e9549622
2,2025-11-21 08:15:01.818138+00,324aebf6-deb3-4654-88fd-6ad53f75cbff,Raffle object (324aebf6-deb3-4654-88fd-6ad53f75cbff),2,"[{""changed"": {""fields"": [""Preco do bilhete (R$)""]}}]",8,9edb3f35-5524-417a-b03e-8fb7e9549622
3,2025-11-21 08:16:25.605643+00,324aebf6-deb3-4654-88fd-6ad53f75cbff,Raffle object (324aebf6-deb3-4654-88fd-6ad53f75cbff),2,"[{""changed"": {""fields"": [""Preco do bilhete (R$)"", ""Data/hora do sorteio""]}}]",8,9edb3f35-5524-417a-b03e-8fb7e9549622
4,2025-11-21 08:17:46.666322+00,324aebf6-deb3-4654-88fd-6ad53f75cbff,teste,2,"[{""changed"": {""fields"": [""Preco do bilhete (R$)""]}}]",8,9edb3f35-5524-417a-b03e-8fb7e9549622
\.

-- Dados: django_content_type
1,admin,logentry
2,auth,permission
3,auth,group
4,contenttypes,contenttype
5,sessions,session
6,token_blacklist,blacklistedtoken
7,token_blacklist,outstandingtoken
8,app_raffles,raffle
9,app_raffles,raffleimage
10,app_users,user
11,app_tickets,ticket
12,app_orders,order
\.

-- Dados: django_migrations
1,contenttypes,0001_initial,2025-11-21 06:36:55.423953+00
2,contenttypes,0002_remove_content_type_name,2025-11-21 06:36:55.676213+00
3,auth,0001_initial,2025-11-21 06:36:56.493026+00
4,auth,0002_alter_permission_name_max_length,2025-11-21 06:36:56.644892+00
5,auth,0003_alter_user_email_max_length,2025-11-21 06:36:56.745859+00
6,auth,0004_alter_user_username_opts,2025-11-21 06:36:56.897026+00
7,auth,0005_alter_user_last_login_null,2025-11-21 06:36:57.04629+00
8,auth,0006_require_contenttypes_0002,2025-11-21 06:36:57.194346+00
9,auth,0007_alter_validators_add_error_messages,2025-11-21 06:36:57.343374+00
10,auth,0008_alter_user_username_max_length,2025-11-21 06:36:57.493458+00
11,auth,0009_alter_user_last_name_max_length,2025-11-21 06:36:57.645163+00
12,auth,0010_alter_group_name_max_length,2025-11-21 06:36:57.894908+00
13,auth,0011_update_proxy_permissions,2025-11-21 06:36:57.997765+00
14,auth,0012_alter_user_first_name_max_length,2025-11-21 06:36:58.151875+00
15,app_users,0001_initial,2025-11-21 06:36:59.193021+00
16,admin,0001_initial,2025-11-21 06:36:59.801918+00
17,admin,0002_logentry_remove_auto_add,2025-11-21 06:36:59.855091+00
18,admin,0003_logentry_add_action_flag_choices,2025-11-21 06:37:00.006412+00
19,app_raffles,0001_initial,2025-11-21 06:37:00.514052+00
20,sessions,0001_initial,2025-11-21 06:37:00.817343+00
21,token_blacklist,0001_initial,2025-11-21 06:37:01.231666+00
22,token_blacklist,0002_outstandingtoken_jti_hex,2025-11-21 06:37:01.383461+00
23,token_blacklist,0003_auto_20171017_2007,2025-11-21 06:37:01.587828+00
24,token_blacklist,0004_auto_20171017_2013,2025-11-21 06:37:01.894455+00
25,token_blacklist,0005_remove_outstandingtoken_jti,2025-11-21 06:37:02.095901+00
26,token_blacklist,0006_auto_20171017_2113,2025-11-21 06:37:02.298607+00
27,token_blacklist,0007_auto_20171017_2214,2025-11-21 06:37:02.760321+00
28,token_blacklist,0008_migrate_to_bigautofield,2025-11-21 06:37:03.481921+00
29,token_blacklist,0010_fix_migrate_to_bigautofield,2025-11-21 06:37:03.594117+00
30,token_blacklist,0011_linearizes_history,2025-11-21 06:37:03.744644+00
31,token_blacklist,0012_alter_outstandingtoken_user,2025-11-21 06:37:03.899225+00
32,token_blacklist,0013_alter_blacklistedtoken_options_and_more,2025-11-21 06:37:04.059143+00
33,app_orders,0001_initial,2025-11-21 06:49:33.41956+00
34,app_tickets,0001_initial,2025-11-21 06:49:34.134862+00
\.

-- Dados: django_session
wcoo0h7i5ys2suaerdaj6q6s8m0ign8q,.eJxVjDkOwjAQRe_imljePUNJzxkiT2ZMWJRIWSrE3UmkFND-995_q7asS9-us0ztndVZoTD56mMTowtNsLk0ZLw0UCkLxoDJOXX6zah0Txn2lh9luI26G4dlupPeFX3QWV9HltflcP8O-jL3Ww1MNiW0GdhF45A92ApoIphMAWAbTcxkog9YhA1ISIU5iWBFK159voVcP70:1vMKmf:NPUzPZOaV0b_WMVHIs92ZIhToxf8GZvW6PxiLy5fums,2025-11-21 07:08:17.443384+00
t8ykd9b9yzb5kefpsc4prbwha9vdicgi,.eJxVjDkOwjAQRe_imljePUNJzxkiT2ZMWJRIWSrE3UmkFND-995_q7asS9-us0ztndVZoTD56mMTowtNsLk0ZLw0UCkLxoDJOXX6zah0Txn2lh9luI26G4dlupPeFX3QWV9HltflcP8O-jL3Ww1MNiW0GdhF45A92ApoIphMAWAbTcxkog9YhA1ISIU5iWBFK159voVcP70:1vMMTK:230obfMDtRdqGFUVgSEz4Ncyj_DyBvvFbBJopn-5MOo,2025-11-21 08:56:26.331643+00
\.

-- Dados: orders
\.

-- Dados: raffle_images
\.

-- Dados: raffles
324aebf6-deb3-4654-88fd-6ad53f75cbff,teste,teste,"",215,90000,,2025-11-21 08:14:00+00,draft,2025-11-21 08:14:33.425918+00,2025-11-21 08:17:46.615085+00
\.

-- Dados: tickets
\.

-- Dados: token_blacklist_blacklistedtoken
\.

-- Dados: token_blacklist_outstandingtoken
\.
