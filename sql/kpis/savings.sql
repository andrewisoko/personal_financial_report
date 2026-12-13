-- ============================================================
--  KPI Calculations savings
-- ============================================================


-- 1. SAVED BY YEAR: IMPORTANT invested money are recored as money out but it's not money spent.

WITH balances AS(
	SELECT 
	d.year AS year
    SUM(amount) FILTER (
        WHERE money_in = True
        AND category_id LIKE '%bcl%'
    )::int AS tot_income,

	  SUM(amount) FILTER (
        WHERE money_in = False
		AND category_id LIKE '%bcl%'
		)::int AS tot_expenses,

    SUM(amount) FILTER (
   		 WHERE category_id = 'bcl_cat_s&p50013'
    )::int AS invested

FROM transaction_facts t
JOIN date_dim d ON d.id = t.date_id
)
SELECT 
	year,
	(tot_income + invested) - (tot_expenses - invested) AS tot_saved
 FROM balances


 -- 2. TOT AND MONTHLY SAVED BY CATEGORY 

 
WITH balances AS(
	SELECT 
	c.name AS category,
    SUM(amount) FILTER (
        WHERE money_in = True
        AND category_id LIKE '%bcl%'
    )::int AS tot_income,

	  SUM(amount) FILTER (
        WHERE money_in = False
		AND category_id LIKE '%bcl%'
		)::int AS tot_expenses,

    SUM(amount) FILTER (
   		 WHERE category_id = 'bcl_cat_s&p50013'
    )::int AS invested

FROM transaction_facts t
JOIN category_dim c ON c.id = t.category_id
)
SELECT 
	category,
	(tot_income + invested) - (tot_expenses - invested) AS tot_saved
 FROM balances
 GROUP BY category
 ORDER BY tot_saved


WITH balances AS(
	SELECT 
	t.month_payment_period AS month
	c.name AS category,
    SUM(amount) FILTER (
        WHERE money_in = True
        AND category_id LIKE '%bcl%'
    )::int AS tot_income,

	  SUM(amount) FILTER (
        WHERE money_in = False
		AND category_id LIKE '%bcl%'
		)::int AS tot_expenses,

    SUM(amount) FILTER (
   		 WHERE category_id = 'bcl_cat_s&p50013'
    )::int AS invested

FROM transaction_facts t
JOIN category_dim c ON c.id = t.category_id
)
SELECT 
	month,
	category,
	(tot_income + invested) - (tot_expenses - invested) AS tot_saved
 FROM balances
 GROUP BY category,month
ORDER BY category


	
-- 3. TOT MONEY SAVED


WITH balances AS(
	SELECT 
    SUM(amount) FILTER (
        WHERE money_in = True
        AND category_id LIKE '%bcl%'
    )::int AS tot_income,

	  SUM(amount) FILTER (
        WHERE money_in = False
		AND category_id LIKE '%bcl%'
		)::int AS tot_expenses,

    SUM(amount) FILTER (
   		 WHERE category_id = 'bcl_cat_s&p50013'
    )::int AS invested

FROM transaction_facts
)
SELECT (tot_income + invested) - (tot_expenses - invested) AS tot_saved FROM balances

 
-- 4. TOT SAVED MONTHLY 


WITH balances AS(
	SELECT 
	month_payment_period AS month
    SUM(amount) FILTER (
        WHERE money_in = True
        AND category_id LIKE '%bcl%'
    )::int AS tot_income,

	  SUM(amount) FILTER (
        WHERE money_in = False
		AND category_id LIKE '%bcl%'
		)::int AS tot_expenses,

    SUM(amount) FILTER (
   		 WHERE category_id = 'bcl_cat_s&p50013'
	   )::int AS invested
FROM transaction_facts 
)
SELECT 
	month
	(tot_income + invested) - (tot_expenses - invested) AS tot_saved
 FROM balances
 GROUP BY month
 ORDER BY tot_saved

