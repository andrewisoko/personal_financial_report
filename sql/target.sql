-- ============================================================
--  FINANICAL TARGETS
-- ============================================================


-- 1. TARGET INCOME 

SELECT 
    year,
    ROUND((27476.80 * 1.30),2) AS target_increase,
	ROUND((27476.80 * 1.30),2) - 27476.80 AS  target_rev_increase
    FROM date_dim
	WHERE year = '2026' --2027*
GROUP BY year 


-- 2. TARGET EXPENSES

WITH yearly_saved AS(
    SELECT
	SUM(amount) FILTER(
		WHERE money_in = False
		AND category_id LIKE ANY(ARRAY['%electricity%','%rent%','%tax%',
		'%food%','%water%'
		]))::numeric AS tot_spent_essentials,
	SUM(amount) FILTER(
		WHERE money_in = False
		AND category_id LIKE ANY(ARRAY['%electricity%','%rent%','%tax%',
		'%food%','%water%'
		]))::numeric * 0.70  AS target_saved
FROM transaction_facts
)
SELECT 
    ROUND(target_saved,2) AS target_saved,
    ROUND((tot_spent_essentials - target_saved),2) AS saved_amount
FROM yearly_saved



