-- ============================================================
--  FINANICAL TARGETS
-- ============================================================


-- 1. TARGET INCOME 

SELECT 
    SUM(amount) FILTER (
        WHERE money_in = True
        AND category_id LIKE '%bcl%'
    ) +
    SUM(amount) FILTER (
   		 WHERE category_id = 'bcl_cat_s&p50013'
    ) * 1.30 AS tot_earned

FROM transaction_facts

-- 2. TARGET EXPENSES


