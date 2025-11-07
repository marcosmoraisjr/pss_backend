Modelo de cadastro de item rifado com os seguintes requisitos:
obs: se precisar ajustar, tem permissão.

🧾 Campos obrigatórios e opcionais

Informações do produto:
- title: Título da rifa (ex: "Rifa de iPhone 14")
- description: Descrição detalhada do item
- category: Categoria do item (ex: Eletrônicos, Moda, Serviços)
- image_1 a image_5: Até 5 imagens do produto (1 obrigatória, 4 opcionais)

Regras da rifa:
- digits: Quantidade de dígitos por bilhete (ex: 5)
- number_min: Deve ser preenchido automaticamente como 0 (ou 00000 se for formatado)
- number_max: Deve ser preenchido automaticamente como 10^digits - 1 (ex: 99999 para 5 dígitos)
- ticket_price_cents: Preço do bilhete em centavos
- max_tickets_per_user: Limite de bilhetes por participante (opcional)

Datas e status:
- start_date: Data de início da rifa
- end_date: Data de encerramento
- status: Situação da rifa (ativa, encerrada, sorteada)

Relacionamentos e controle:
- lottery: Referência à campanha (opcional)
- created_by: Usuário criador
- created_at / updated_at: Datas de controle

Resultado do sorteio (preenchido após encerramento):
- winner_number: Número sorteado
- winner_user: Usuário vencedor

⚙️ Regras de preenchimento automático:
Quando o campo digits for preenchido:
- number_min deve ser automaticamente definido como 0
- number_max deve ser calculado como 10^digits - 1

Exemplo:
Se digits = 5, então:
- number_min = 0
- number_max = 99999
