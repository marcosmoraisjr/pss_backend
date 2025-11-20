SELECT
    "id"
    --, "title"
    --, "description"
    --, "category"
    --, "image_1"
    --, "image_2"
    --, "image_3"
    --, "image_4"
    --, "image_5"
,
    "digits",
    "number_min",
    "number_max"
    --, "max_tickets_per_user"
    --, "start_date"
    --, "end_date"
,
    "status"
    --, "winner_number"
    --, "created_at"
    --, "updated_at"
    --, "created_by_id"
    --, "winner_user_id"
,
    "ticket_price",
    "total_revenue"
FROM
    "app_raffles_raffle"
LIMIT
    100;

UPDATE app_raffles_raffle r
SET
    total_revenue = COALESCE(
        (
            SELECT
                COUNT(*)
            FROM
                app_raffles_rafflenumber n
            WHERE
                n.raffle_id = r.id
                AND n.sold_to_user_id IS NOT NULL
        ) * r.ticket_price,
        0
    );


SELECT 
    r.id,
    r.title,
    r.ticket_price,
    (SELECT COUNT(*) 
     FROM app_raffles_rafflenumber n 
     WHERE n.raffle_id = r.id 
       AND n.sold_to_user_id IS NOT NULL) AS vendidos,
    (SELECT COUNT(*) 
     FROM app_raffles_rafflenumber n 
     WHERE n.raffle_id = r.id 
       AND n.sold_to_user_id IS NOT NULL) * r.ticket_price AS calculado
FROM app_raffles_raffle r;