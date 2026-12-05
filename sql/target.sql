-- ============================================================
--  FINANICAL TARGETS
-- ============================================================


-- 1. TARGET INCOME 

SELECT 
    year,
    ROUND((25759.50 * 1.30),2) AS target_rev_increase,
	ROUND((25759.50 * 1.30),2) - 25759.50 AS  target_amount
    FROM date_dim
	WHERE year = '2026' --2027*
GROUP BY year 


-- 2. TARGET EXPENSES


SELECT 
	month_payment_period,
	SUM(amount) FILTER(
		WHERE money_in = False
		AND category_id LIKE ANY(ARRAY['%electricity%','%rent%','%tax%',
		'%food%','%water%'
		]))::numeric * 1.35  AS target_expenses
FROM transaction_facts
GROUP BY month_payment_period


-- 3. TARGET SAVED


WITH yearly_saved AS(
    SELECT
	ROUND((25759.50 * 1.30),2) AS target_income,
	ROUND(SUM(amount::numeric) FILTER(
		WHERE money_in = False
		AND category_id LIKE ANY(ARRAY['%electricity%','%rent%','%tax%',
		'%food%','%water%'
		])) * 1.35,2)  AS target_expenses
FROM transaction_facts
)
SELECT 
    ROUND(target_income - target_expenses,2) AS target_saved
FROM yearly_saved



