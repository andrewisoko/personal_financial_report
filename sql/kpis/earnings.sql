-- ============================================================
--  KPI Calculations earnings
-- ============================================================


-- 1. EARNED BY YEAR

SELECT 
    d.year,
    SUM(amount) FILTER(
		WHERE money_in = True
		AND category_id LIKE '%bcl%'
	)::numeric + SUM(amount) FILTER( WHERE category_id LIKE '%bcl_cat_s&p50013%')::numeric AS tot_earned
FROM transaction_facts t
JOIN date_dim d ON d.id = t.date_id
GROUP BY d.year
ORDER BY tot_earned 


-- 2.TOT AND MONTHLY EARNED BY CATEGORY

SELECT 
    c.name AS category,
    SUM(amount) FILTER(
		WHERE money_in = True
		AND category_id LIKE '%bcl%'
	)::numeric + SUM(amount) FILTER( WHERE category_id LIKE '%bcl_cat_s&p50013%')::numeric AS tot_earned
FROM transaction_facts t
JOIN category_dim c ON t.category_id = c.id
GROUP BY c.name
ORDER BY tot_earned DESC

SELECT 
	t.month_payment_period AS month,
    c.name AS category
    SUM(amount) FILTER(
		WHERE money_in = True
		AND category_id LIKE '%bcl%'
	)::numeric + SUM(amount) FILTER( WHERE category_id LIKE '%bcl_cat_s&p50013%')::numeric AS tot_earned
FROM transaction_facts t
JOIN category_dim c ON t.category_id = c.id
GROUP BY c.name,t.month_payment_period
ORDER BY t.month_payment_period 


-- 3. TOT MONTHLY TOP UPS MONZO BY CATEGORY

SELECT 
    c.name AS category
    SUM(amount) FILTER(
		WHERE money_in = True
		AND category_id LIKE '%monzo_cat%')::numeric AS tot_earned
FROM transaction_facts t
JOIN category_dim c ON t.category_id = c.id 
GROUP BY c.name
ORDER BY tot_earned DESC

SELECT 
	t.month_payment_period AS month,
    c.name AS category
    SUM(amount) FILTER(
		WHERE money_in = True
		AND category_id LIKE '%monzo_cat%')::numeric AS tot_earned
FROM transaction_facts t
JOIN category_dim c ON t.category_id = c.id
GROUP BY c.name,t.month_payment_period
ORDER BY t.month_payment_period 


-- 4. TOT AND  MONTHLY TOP UPS WISE BY CATEGORY 

SELECT 
    c.name AS category,
    SUM(amount) FILTER(
		WHERE money_in = True
		AND category_id LIKE '%wise_cat%')::numeric AS tot_earned
FROM transaction_facts t
JOIN category_dim c ON t.category_id = c.id
GROUP BY c.name
ORDER BY tot_earned DESC


SELECT 
	t.month_payment_period AS month,
    c.name AS category,
    SUM(amount) FILTER(
		WHERE money_in = True
		AND category_id LIKE '%wise_cat%')::numeric AS tot_earned
FROM transaction_facts t
JOIN category_dim c ON t.category_id = c.id
GROUP BY c.name,t.month_payment_period
ORDER BY t.month_payment_period 


-- 5. MONTHLY EARNINGS

SELECT 
    month_payment_period,
    SUM(amount) FILTER(
		WHERE money_in = True
		AND category_id LIKE '%bcl%'
	)::numeric + SUM(amount) FILTER( WHERE category_id LIKE '%bcl_cat_s&p50013%')::numeric AS tot_earned
FROM transaction_facts 
GROUP BY month_payment_period
ORDER BY tot_earned DESC


-- 6. EARNINGS BY QUARTER

SELECT 
    d.quarter,
    SUM(amount) FILTER(
		WHERE money_in = True
		AND category_id LIKE '%bcl%'
	)::numeric + SUM(amount) FILTER( WHERE category_id LIKE '%bcl_cat_s&p50013%')::numeric AS tot_earned
FROM transaction_facts t
JOIN date_dim d ON d.id = t.date_id
GROUP BY d.quarter
ORDER BY tot_earned 

-- 7. TOT MONEY EARNED: IMPORTANT removed all top ups from barclays

SELECT 
    SUM(amount) FILTER (
        WHERE money_in = True
        AND category_id LIKE '%bcl%'
    ) +
    SUM(amount) FILTER (
   		 WHERE category_id = 'bcl_cat_s&p50013'
    ) AS tot_earned

FROM transaction_facts
