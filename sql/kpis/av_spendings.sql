-- ============================================================
--  KPI Calculations average spendings
-- ============================================================

-- 1. AVERAGE SPENT BY YEAR

SELECT 
    d.year,
    AVG(amount) FILTER(
		WHERE money_in = False
		AND category_id LIKE '%bcl%'
        AND category_id NOT LIKE '%bcl_cat_s&p50013%'
	)::int AS tot_spent
FROM transaction_facts t
JOIN date_dim d ON d.id = t.date_id
GROUP BY d.year
ORDER BY tot_spent 


-- 2.TOT AND MONTHLY AVERAGE SPENT BY CATEGORY

SELECT 
    c.name AS category,
    AVG(amount) FILTER(
		WHERE money_in = False
		AND category_id LIKE '%bcl%'
        AND category_id NOT LIKE '%bcl_cat_s&p50013%'
	)::int AS tot_spent
FROM transaction_facts t
JOIN category_dim c ON c.id = t.category_id
GROUP BY c.name
ORDER BY tot_spent


SELECT 
	t.month_payment_period,
    c.name AS category,
    AVG(amount) FILTER(
		WHERE money_in = False
		AND category_id LIKE '%bcl%'
        AND category_id NOT LIKE '%bcl_cat_s&p50013%'
	)::int AS tot_spent
FROM transaction_facts t
JOIN category_dim c ON c.id = t.category_id
GROUP BY c.name,t.month_payment_period
ORDER BY t.month_payment_period

-- 3. TOT AND MONTHLY AVERAGE SPENT BY WEEK

SELECT 
    d.week AS week,
    AVG(amount) FILTER(
		WHERE money_in = False
		AND category_id LIKE '%bcl%'
        AND category_id NOT LIKE '%bcl_cat_s&p50013%'
	)::int AS tot_spent
FROM transaction_facts t
JOIN date_dim d ON d.id = t.category_id
GROUP BY  d.week
ORDER BY tot_spent

SELECT 
	t.month_payment_period,
    d.week AS week,
    AVG(amount) FILTER(
		WHERE money_in = False
		AND category_id LIKE '%bcl%'
        AND category_id NOT LIKE '%bcl_cat_s&p50013%'
	)::int AS tot_spent
FROM transaction_facts t
JOIN date_dim d ON d.id = t.category_id
GROUP BY  d.week,t.month_payment_period
ORDER BY t.month_payment_period

-- 4. AVERAGE SPENT MONTHLY 

SELECT 
    month_payment_period,
    AVG(amount) FILTER(
		WHERE money_in = False
		AND category_id LIKE '%bcl%'
        AND category_id NOT LIKE '%bcl_cat_s&p50013%'
	)::int AS tot_spent
FROM transaction_facts 
GROUP BY  month_payment_period
ORDER BY tot_spent