-- ============================================================
--  KPI Calculations spendings
-- ============================================================

-- 1. SPENT BY YEAR

SELECT 
    d.year,
    SUM(amount) FILTER(
		WHERE money_in = False
		AND category_id LIKE '%bcl%'
	)::numeric  AS tot_spent
FROM transaction_facts t
JOIN date_dim d ON d.id = t.date_id
GROUP BY d.year
ORDER BY tot_spent 


-- 2. TOT AND MONTHLY SPENT BY CATEGORY

SELECT
	c.name AS category,
	ROUND(SUM(amount::numeric) FILTER( WHERE money_in = False),2) AS tot_spent
FROM transaction_facts 
WHERE category_id NOT LIKE '%income%'
JOIN category_dim c ON t.category_id = c.id
GROUP BY c.name
ORDER BY tot_spent 

SELECT
	t.month_payment_period AS month,
	c.name AS category,
ROUND(SUM(amount::numeric) FILTER( WHERE money_in = False),2) AS tot_spent
FROM transaction_facts t
JOIN category_dim c ON t.category_id = c.id
WHERE c.id NOT LIKE '%income%'
GROUP BY c.name,t.month_payment_period
ORDER BY t.month_payment_period



-- 3. TOT AND MONTHLY SPENT ON MONZO BY CATEGORY

SELECT 
    c.name AS category,
    SUM(amount) FILTER(
		WHERE money_in = False
		AND category_id LIKE '%monzo_cat%'
	)::numeric  AS tot_spent
FROM transaction_facts t
JOIN category_dim c ON t.category_id = c.id 
GROUP BY  c.name
ORDER BY tot_spent 

SELECT 
	t.month_payment_period AS month,
    c.name AS category,
    SUM(amount) FILTER(
		WHERE money_in = False
		AND category_id LIKE '%monzo_cat%'
	)::numeric  AS tot_spent
FROM transaction_facts t
JOIN category_dim c ON t.category_id = c.id 
GROUP BY  c.name,t.month_payment_period,
ORDER BY t.month_payment_period


-- 4. TOT AND MONTLY SPENT ON WISE BY CATEGORY

SELECT 
    c.name AS category,
    SUM(amount) FILTER(
		WHERE money_in = False
		AND category_id LIKE '%wise_cat%'
	)::numeric  AS tot_spent
FROM transaction_facts t
JOIN category_dim c ON t.category_id = c.id 
GROUP BY c.name
ORDER BY tot_spent 

SELECT 
	t.month_payment_period AS month,
    c.name AS category,
    SUM(amount) FILTER(
		WHERE money_in = False
		AND category_id LIKE '%wise_cat%'
	)::numeric  AS tot_spent
FROM transaction_facts t
JOIN category_dim c ON t.category_id = c.id 
GROUP BY c.name,t.month_payment_period
ORDER BY t.month_payment_period

    

-- 5. TOTAL SPENT ON ESSENTIALS AND EXTRAS PER MONTH

SELECT
	month_payment_period,
	SUM(amount) FILTER(
		WHERE money_in = False
		AND category_id LIKE ANY(ARRAY['%electricity%','%rent%','%tax%',
		'%food%','%water%'
		]))::numeric AS tot_spent_essentials,
	SUM(amount) FILTER(
		WHERE money_in = False
		AND category_id NOT LIKE ALL(ARRAY['%electricity%','%rent%','%tax%',
		'%food%','%water%','%bcl_cat_monzotransferout19%',
		'%bcl_cat_wisetransferout20%','%bcl_cat_s&p50013%'
		]))::numeric AS tot_spent_extras
	FROM transaction_facts
	GROUP BY month_payment_period
	ORDER BY tot_spent_essentials

-- 6. MONTHLY OVERALL SPENDINGS 

	SELECT 
	month_payment_period,
    SUM(amount) FILTER (
        WHERE money_in = False
		AND category_id LIKE '%bcl%'
		)::numeric
		- 
		SUM(amount) FILTER (
   		WHERE category_id = 'bcl_cat_s&p50013'
    )::numeric AS tot_spent
	FROM transaction_facts
	GROUP BY month_payment_period

-- TOT AND MONTHLY TOP 5 SPENDINGS BY CATEGORY

SELECT
	c.name AS category,
	ROUND(SUM(amount::numeric) FILTER( WHERE money_in = False),2) AS tot_spent
FROM transaction_facts t
JOIN category_dim c ON t.category_id = c.id 
WHERE category_id NOT LIKE '%income%'
GROUP BY c.name 
ORDER BY tot_spent LIMIT 5


SELECT
	t.month_payment_period AS month,
	c.name AS category,
	ROUND(SUM(amount::numeric) FILTER( WHERE money_in = False),2) AS tot_spent
FROM transaction_facts t
JOIN category_dim c ON t.category_id = c.id 
WHERE category_id NOT LIKE '%income%'
GROUP BY c.name,t.month_payment_period
ORDER BY tot_spent LIMIT 5


-- 6. TOT MONEY SPENT: IMPORTANT monzo and wise transactions are omitted since their balances comes from bank transfers from barclays

	SELECT 
    SUM(amount) FILTER (
        WHERE money_in = False
		AND category_id LIKE '%bcl%'
		)::numeric
		- 
		SUM(amount) FILTER (
   		WHERE category_id = 'bcl_cat_s&p50013'
    )::numeric AS tot_spent

FROM transaction_facts
