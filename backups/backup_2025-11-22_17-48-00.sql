-- Backup gerado via exec_backup_postgres.py (corrigido)
-- Data: 2025-11-22T17:48:00.568644

SET session_replication_role = 'replica';


-- Tabela: public.app_orders
DROP TABLE IF EXISTS "public"."app_orders" CASCADE;
CREATE TABLE "public"."app_orders" (
  "id" uuid NOT NULL,
  "status" character varying(20) NOT NULL,
  "payment_method" character varying(20) NOT NULL,
  "total_amount" integer NOT NULL,
  "amount_paid" integer,
  "payment_gateway" character varying(50),
  "gateway_transaction_id" character varying(255),
  "gateway_payload" jsonb,
  "card_last4" character varying(4),
  "card_brand" character varying(30),
  "card_holder_name" character varying(255),
  "installments" smallint,
  "pix_qr_code_payload" text,
  "pix_qr_code_image_url" text,
  "pix_expires_at" timestamp with time zone,
  "created_at" timestamp with time zone NOT NULL,
  "updated_at" timestamp with time zone NOT NULL,
  "paid_at" timestamp with time zone,
  "expires_at" timestamp with time zone,
  "user_id" integer NOT NULL
);
ALTER TABLE "public"."app_orders" ADD PRIMARY KEY ("id");

-- Tabela: public.app_raffle_images
DROP TABLE IF EXISTS "public"."app_raffle_images" CASCADE;
CREATE TABLE "public"."app_raffle_images" (
  "id" uuid NOT NULL,
  "image_url" character varying(100) NOT NULL,
  "sort_order" integer NOT NULL,
  "created_at" timestamp with time zone NOT NULL,
  "raffle_id" uuid NOT NULL
);
ALTER TABLE "public"."app_raffle_images" ADD PRIMARY KEY ("id");

-- Tabela: public.app_raffles
DROP TABLE IF EXISTS "public"."app_raffles" CASCADE;
CREATE TABLE "public"."app_raffles" (
  "id" uuid NOT NULL,
  "title" character varying NOT NULL,
  "slug" character varying(50) NOT NULL,
  "description" text,
  "ticket_price" integer NOT NULL,
  "max_tickets" integer NOT NULL,
  "max_tickets_per_user" integer,
  "draw_at" timestamp with time zone NOT NULL,
  "status" character varying NOT NULL,
  "created_at" timestamp with time zone NOT NULL,
  "updated_at" timestamp with time zone NOT NULL
);
ALTER TABLE "public"."app_raffles" ADD PRIMARY KEY ("id");

-- Tabela: public.app_raffles_raffle
DROP TABLE IF EXISTS "public"."app_raffles_raffle" CASCADE;
CREATE TABLE "public"."app_raffles_raffle" (
  "id" bigint NOT NULL,
  "title" character varying(150) NOT NULL,
  "description" text NOT NULL,
  "category" character varying(20) NOT NULL,
  "image_1" character varying(100),
  "image_2" character varying(100),
  "image_3" character varying(100),
  "image_4" character varying(100),
  "image_5" character varying(100),
  "digits" smallint,
  "number_min" integer NOT NULL,
  "number_max" integer NOT NULL,
  "ticket_price" numeric NOT NULL,
  "max_tickets_per_user" integer,
  "total_revenue" numeric NOT NULL,
  "start_date" timestamp with time zone,
  "end_date" timestamp with time zone,
  "status" character varying(10) NOT NULL,
  "winner_number" integer,
  "created_at" timestamp with time zone NOT NULL,
  "updated_at" timestamp with time zone NOT NULL,
  "created_by_id" integer NOT NULL,
  "winner_user_id" integer
);
ALTER TABLE "public"."app_raffles_raffle" ADD PRIMARY KEY ("id");

-- Tabela: public.app_raffles_rafflenumber
DROP TABLE IF EXISTS "public"."app_raffles_rafflenumber" CASCADE;
CREATE TABLE "public"."app_raffles_rafflenumber" (
  "id" bigint NOT NULL,
  "number_value" integer NOT NULL,
  "reserved_until" timestamp with time zone,
  "raffle_id" bigint NOT NULL,
  "sold_to_user_id" integer
);
ALTER TABLE "public"."app_raffles_rafflenumber" ADD PRIMARY KEY ("id");

-- Tabela: public.app_raffles_rafflesellerlink
DROP TABLE IF EXISTS "public"."app_raffles_rafflesellerlink" CASCADE;
CREATE TABLE "public"."app_raffles_rafflesellerlink" (
  "id" bigint NOT NULL,
  "code" character varying(24) NOT NULL,
  "commission_percent" numeric,
  "is_active" boolean NOT NULL,
  "expires_at" timestamp with time zone,
  "attributed_orders" integer NOT NULL,
  "created_at" timestamp with time zone NOT NULL,
  "updated_at" timestamp with time zone NOT NULL,
  "raffle_id" bigint NOT NULL,
  "seller_user_id" integer
);
ALTER TABLE "public"."app_raffles_rafflesellerlink" ADD PRIMARY KEY ("id");

-- Tabela: public.app_tickets
DROP TABLE IF EXISTS "public"."app_tickets" CASCADE;
CREATE TABLE "public"."app_tickets" (
  "id" uuid NOT NULL,
  "number" integer NOT NULL,
  "status" character varying(20) NOT NULL,
  "reserved_until" timestamp with time zone,
  "purchased_at" timestamp with time zone,
  "created_at" timestamp with time zone NOT NULL,
  "order_id" uuid,
  "raffle_id" uuid NOT NULL,
  "user_id" integer NOT NULL
);
ALTER TABLE "public"."app_tickets" ADD PRIMARY KEY ("id");

-- Tabela: public.app_users_account
DROP TABLE IF EXISTS "public"."app_users_account" CASCADE;
CREATE TABLE "public"."app_users_account" (
  "id" bigint NOT NULL,
  "name" character varying(150) NOT NULL,
  "cpf" character varying(14) NOT NULL,
  "phone" character varying(20) NOT NULL,
  "created_at" timestamp with time zone NOT NULL,
  "updated_at" timestamp with time zone NOT NULL,
  "user_id" integer NOT NULL,
  "avatar" character varying(100)
);
ALTER TABLE "public"."app_users_account" ADD PRIMARY KEY ("id");

-- Tabela: public.app_users_avatar
DROP TABLE IF EXISTS "public"."app_users_avatar" CASCADE;
CREATE TABLE "public"."app_users_avatar" (
  "id" bigint NOT NULL,
  "avatar_name" character varying(255) NOT NULL,
  "avatar_content_type" character varying(100) NOT NULL,
  "avatar_bytes" bytea,
  "user_id" integer NOT NULL
);
ALTER TABLE "public"."app_users_avatar" ADD PRIMARY KEY ("id");

-- Tabela: public.auth_group
DROP TABLE IF EXISTS "public"."auth_group" CASCADE;
CREATE TABLE "public"."auth_group" (
  "id" integer NOT NULL,
  "name" character varying(150) NOT NULL
);
ALTER TABLE "public"."auth_group" ADD PRIMARY KEY ("id");

-- Tabela: public.auth_group_permissions
DROP TABLE IF EXISTS "public"."auth_group_permissions" CASCADE;
CREATE TABLE "public"."auth_group_permissions" (
  "id" bigint NOT NULL,
  "group_id" integer NOT NULL,
  "permission_id" integer NOT NULL
);
ALTER TABLE "public"."auth_group_permissions" ADD PRIMARY KEY ("id");

-- Tabela: public.auth_permission
DROP TABLE IF EXISTS "public"."auth_permission" CASCADE;
CREATE TABLE "public"."auth_permission" (
  "id" integer NOT NULL,
  "name" character varying(255) NOT NULL,
  "content_type_id" integer NOT NULL,
  "codename" character varying(100) NOT NULL
);
ALTER TABLE "public"."auth_permission" ADD PRIMARY KEY ("id");

-- Tabela: public.auth_user
DROP TABLE IF EXISTS "public"."auth_user" CASCADE;
CREATE TABLE "public"."auth_user" (
  "id" integer NOT NULL,
  "password" character varying(128) NOT NULL,
  "last_login" timestamp with time zone,
  "is_superuser" boolean NOT NULL,
  "username" character varying(150) NOT NULL,
  "first_name" character varying(150) NOT NULL,
  "last_name" character varying(150) NOT NULL,
  "email" character varying(254) NOT NULL,
  "is_staff" boolean NOT NULL,
  "is_active" boolean NOT NULL,
  "date_joined" timestamp with time zone NOT NULL
);
ALTER TABLE "public"."auth_user" ADD PRIMARY KEY ("id");

-- Tabela: public.auth_user_groups
DROP TABLE IF EXISTS "public"."auth_user_groups" CASCADE;
CREATE TABLE "public"."auth_user_groups" (
  "id" bigint NOT NULL,
  "user_id" integer NOT NULL,
  "group_id" integer NOT NULL
);
ALTER TABLE "public"."auth_user_groups" ADD PRIMARY KEY ("id");

-- Tabela: public.auth_user_user_permissions
DROP TABLE IF EXISTS "public"."auth_user_user_permissions" CASCADE;
CREATE TABLE "public"."auth_user_user_permissions" (
  "id" bigint NOT NULL,
  "user_id" integer NOT NULL,
  "permission_id" integer NOT NULL
);
ALTER TABLE "public"."auth_user_user_permissions" ADD PRIMARY KEY ("id");

-- Tabela: public.django_admin_log
DROP TABLE IF EXISTS "public"."django_admin_log" CASCADE;
CREATE TABLE "public"."django_admin_log" (
  "id" integer NOT NULL,
  "action_time" timestamp with time zone NOT NULL,
  "object_id" text,
  "object_repr" character varying(200) NOT NULL,
  "action_flag" smallint NOT NULL,
  "change_message" text NOT NULL,
  "content_type_id" integer,
  "user_id" integer NOT NULL
);
ALTER TABLE "public"."django_admin_log" ADD PRIMARY KEY ("id");

-- Tabela: public.django_content_type
DROP TABLE IF EXISTS "public"."django_content_type" CASCADE;
CREATE TABLE "public"."django_content_type" (
  "id" integer NOT NULL,
  "app_label" character varying(100) NOT NULL,
  "model" character varying(100) NOT NULL
);
ALTER TABLE "public"."django_content_type" ADD PRIMARY KEY ("id");

-- Tabela: public.django_migrations
DROP TABLE IF EXISTS "public"."django_migrations" CASCADE;
CREATE TABLE "public"."django_migrations" (
  "id" bigint NOT NULL,
  "app" character varying(255) NOT NULL,
  "name" character varying(255) NOT NULL,
  "applied" timestamp with time zone NOT NULL
);
ALTER TABLE "public"."django_migrations" ADD PRIMARY KEY ("id");

-- Tabela: public.django_session
DROP TABLE IF EXISTS "public"."django_session" CASCADE;
CREATE TABLE "public"."django_session" (
  "session_key" character varying(40) NOT NULL,
  "session_data" text NOT NULL,
  "expire_date" timestamp with time zone NOT NULL
);
ALTER TABLE "public"."django_session" ADD PRIMARY KEY ("session_key");

-- Tabela: public.token_blacklist_blacklistedtoken
DROP TABLE IF EXISTS "public"."token_blacklist_blacklistedtoken" CASCADE;
CREATE TABLE "public"."token_blacklist_blacklistedtoken" (
  "id" bigint NOT NULL,
  "blacklisted_at" timestamp with time zone NOT NULL,
  "token_id" bigint NOT NULL
);
ALTER TABLE "public"."token_blacklist_blacklistedtoken" ADD PRIMARY KEY ("id");

-- Tabela: public.token_blacklist_outstandingtoken
DROP TABLE IF EXISTS "public"."token_blacklist_outstandingtoken" CASCADE;
CREATE TABLE "public"."token_blacklist_outstandingtoken" (
  "id" bigint NOT NULL,
  "token" text NOT NULL,
  "created_at" timestamp with time zone,
  "expires_at" timestamp with time zone NOT NULL,
  "user_id" integer,
  "jti" character varying(255) NOT NULL
);
ALTER TABLE "public"."token_blacklist_outstandingtoken" ADD PRIMARY KEY ("id");

-- Dados: public.app_orders
COPY "public"."app_orders" ("id", "status", "payment_method", "total_amount", "amount_paid", "payment_gateway", "gateway_transaction_id", "gateway_payload", "card_last4", "card_brand", "card_holder_name", "installments", "pix_qr_code_payload", "pix_qr_code_image_url", "pix_expires_at", "created_at", "updated_at", "paid_at", "expires_at", "user_id") FROM stdin WITH CSV;
\.

-- Dados: public.app_raffle_images
COPY "public"."app_raffle_images" ("id", "image_url", "sort_order", "created_at", "raffle_id") FROM stdin WITH CSV;
\.

-- Dados: public.app_raffles
COPY "public"."app_raffles" ("id", "title", "slug", "description", "ticket_price", "max_tickets", "max_tickets_per_user", "draw_at", "status", "created_at", "updated_at") FROM stdin WITH CSV;
\.

-- Dados: public.app_raffles_raffle
COPY "public"."app_raffles_raffle" ("id", "title", "description", "category", "image_1", "image_2", "image_3", "image_4", "image_5", "digits", "number_min", "number_max", "ticket_price", "max_tickets_per_user", "total_revenue", "start_date", "end_date", "status", "winner_number", "created_at", "updated_at", "created_by_id", "winner_user_id") FROM stdin WITH CSV;
\.

-- Dados: public.app_raffles_rafflenumber
COPY "public"."app_raffles_rafflenumber" ("id", "number_value", "reserved_until", "raffle_id", "sold_to_user_id") FROM stdin WITH CSV;
\.

-- Dados: public.app_raffles_rafflesellerlink
COPY "public"."app_raffles_rafflesellerlink" ("id", "code", "commission_percent", "is_active", "expires_at", "attributed_orders", "created_at", "updated_at", "raffle_id", "seller_user_id") FROM stdin WITH CSV;
\.

-- Dados: public.app_tickets
COPY "public"."app_tickets" ("id", "number", "status", "reserved_until", "purchased_at", "created_at", "order_id", "raffle_id", "user_id") FROM stdin WITH CSV;
\.

-- Dados: public.app_users_account
COPY "public"."app_users_account" ("id", "name", "cpf", "phone", "created_at", "updated_at", "user_id", "avatar") FROM stdin WITH CSV;
\.

-- Dados: public.app_users_avatar
COPY "public"."app_users_avatar" ("id", "avatar_name", "avatar_content_type", "avatar_bytes", "user_id") FROM stdin WITH CSV;
\.

-- Dados: public.auth_group
COPY "public"."auth_group" ("id", "name") FROM stdin WITH CSV;
\.

-- Dados: public.auth_group_permissions
COPY "public"."auth_group_permissions" ("id", "group_id", "permission_id") FROM stdin WITH CSV;
\.

-- Dados: public.auth_permission
COPY "public"."auth_permission" ("id", "name", "content_type_id", "codename") FROM stdin WITH CSV;
\.

-- Dados: public.auth_user
COPY "public"."auth_user" ("id", "password", "last_login", "is_superuser", "username", "first_name", "last_name", "email", "is_staff", "is_active", "date_joined") FROM stdin WITH CSV;
\.

-- Dados: public.auth_user_groups
COPY "public"."auth_user_groups" ("id", "user_id", "group_id") FROM stdin WITH CSV;
\.

-- Dados: public.auth_user_user_permissions
COPY "public"."auth_user_user_permissions" ("id", "user_id", "permission_id") FROM stdin WITH CSV;
\.

-- Dados: public.django_admin_log
COPY "public"."django_admin_log" ("id", "action_time", "object_id", "object_repr", "action_flag", "change_message", "content_type_id", "user_id") FROM stdin WITH CSV;
\.

-- Dados: public.django_content_type
COPY "public"."django_content_type" ("id", "app_label", "model") FROM stdin WITH CSV;
\.

-- Dados: public.django_migrations
COPY "public"."django_migrations" ("id", "app", "name", "applied") FROM stdin WITH CSV;
\.

-- Dados: public.django_session
COPY "public"."django_session" ("session_key", "session_data", "expire_date") FROM stdin WITH CSV;
\.

-- Dados: public.token_blacklist_blacklistedtoken
COPY "public"."token_blacklist_blacklistedtoken" ("id", "blacklisted_at", "token_id") FROM stdin WITH CSV;
\.

-- Dados: public.token_blacklist_outstandingtoken
COPY "public"."token_blacklist_outstandingtoken" ("id", "token", "created_at", "expires_at", "user_id", "jti") FROM stdin WITH CSV;
\.
-- NOTE: Falha ao detectar serials: tuple index out of range

-- Indexes
CREATE UNIQUE INDEX app_orders_pkey ON public.app_orders USING btree (id);
CREATE UNIQUE INDEX app_raffle_images_pkey ON public.app_raffle_images USING btree (id);
CREATE UNIQUE INDEX app_raffles_pkey ON public.app_raffles USING btree (id);
CREATE UNIQUE INDEX app_raffles_raffle_pkey ON public.app_raffles_raffle USING btree (id);
CREATE UNIQUE INDEX app_raffles_rafflenumber_pkey ON public.app_raffles_rafflenumber USING btree (id);
CREATE UNIQUE INDEX app_raffles_rafflesellerlink_pkey ON public.app_raffles_rafflesellerlink USING btree (id);
CREATE UNIQUE INDEX app_tickets_pkey ON public.app_tickets USING btree (id);
CREATE UNIQUE INDEX app_users_account_pkey ON public.app_users_account USING btree (id);
CREATE UNIQUE INDEX app_users_avatar_pkey ON public.app_users_avatar USING btree (id);
CREATE UNIQUE INDEX auth_group_pkey ON public.auth_group USING btree (id);
CREATE UNIQUE INDEX auth_group_permissions_pkey ON public.auth_group_permissions USING btree (id);
CREATE UNIQUE INDEX auth_permission_pkey ON public.auth_permission USING btree (id);
CREATE UNIQUE INDEX auth_user_pkey ON public.auth_user USING btree (id);
CREATE UNIQUE INDEX auth_user_groups_pkey ON public.auth_user_groups USING btree (id);
CREATE UNIQUE INDEX auth_user_user_permissions_pkey ON public.auth_user_user_permissions USING btree (id);
CREATE UNIQUE INDEX django_admin_log_pkey ON public.django_admin_log USING btree (id);
CREATE UNIQUE INDEX django_content_type_pkey ON public.django_content_type USING btree (id);
CREATE UNIQUE INDEX django_migrations_pkey ON public.django_migrations USING btree (id);
CREATE UNIQUE INDEX django_session_pkey ON public.django_session USING btree (session_key);
CREATE UNIQUE INDEX token_blacklist_blacklistedtoken_pkey ON public.token_blacklist_blacklistedtoken USING btree (id);
CREATE UNIQUE INDEX token_blacklist_outstandingtoken_pkey ON public.token_blacklist_outstandingtoken USING btree (id);

-- Owners (tabelas)
ALTER TABLE "public"."app_orders" OWNER TO pss_user;
ALTER TABLE "public"."app_raffle_images" OWNER TO pss_user;
ALTER TABLE "public"."app_raffles" OWNER TO pss_user;
ALTER TABLE "public"."app_raffles_raffle" OWNER TO pss_user;
ALTER TABLE "public"."app_raffles_rafflenumber" OWNER TO pss_user;
ALTER TABLE "public"."app_raffles_rafflesellerlink" OWNER TO pss_user;
ALTER TABLE "public"."app_tickets" OWNER TO pss_user;
ALTER TABLE "public"."app_users_account" OWNER TO pss_user;
ALTER TABLE "public"."app_users_avatar" OWNER TO pss_user;
ALTER TABLE "public"."auth_group" OWNER TO pss_user;
ALTER TABLE "public"."auth_group_permissions" OWNER TO pss_user;
ALTER TABLE "public"."auth_permission" OWNER TO pss_user;
ALTER TABLE "public"."auth_user" OWNER TO pss_user;
ALTER TABLE "public"."auth_user_groups" OWNER TO pss_user;
ALTER TABLE "public"."auth_user_user_permissions" OWNER TO pss_user;
ALTER TABLE "public"."django_admin_log" OWNER TO pss_user;
ALTER TABLE "public"."django_content_type" OWNER TO pss_user;
ALTER TABLE "public"."django_migrations" OWNER TO pss_user;
ALTER TABLE "public"."django_session" OWNER TO pss_user;
ALTER TABLE "public"."token_blacklist_blacklistedtoken" OWNER TO pss_user;
ALTER TABLE "public"."token_blacklist_outstandingtoken" OWNER TO pss_user;

SET session_replication_role = 'origin';
