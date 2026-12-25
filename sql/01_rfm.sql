-- RFM và điểm ngũ phân vị của từng khách, tính lại độc lập với pandas.
-- Đã chạy trên PostgreSQL 16 và DuckDB. Bảng giao_dich lấy nguyên tám cột của tệp UCI:
--   invoice_no text, stock_code text, description text, quantity integer,
--   invoice_date timestamp, unit_price numeric, customer_id integer, country text

WITH dong AS (
    SELECT customer_id,
           invoice_no,
           invoice_date,
           quantity * unit_price     AS thanh_tien,
           invoice_no LIKE 'C%'      AS huy
    FROM giao_dich
    WHERE customer_id IS NOT NULL
      AND (invoice_no LIKE 'C%' OR (quantity > 0 AND unit_price > 0))
),
rfm AS (
    SELECT customer_id,
           DATE '2011-12-10' - MAX(CASE WHEN NOT huy THEN CAST(invoice_date AS date) END) AS r,
           COUNT(DISTINCT CASE WHEN NOT huy THEN invoice_no END)                          AS f,
           ROUND(CAST(SUM(thanh_tien) AS numeric), 2)                                     AS m
    FROM dong
    GROUP BY customer_id
)
SELECT customer_id, r, f, m,
       NTILE(5) OVER (ORDER BY r DESC, customer_id) AS diem_r,
       NTILE(5) OVER (ORDER BY f, customer_id)      AS diem_f,
       NTILE(5) OVER (ORDER BY m, customer_id)      AS diem_m
FROM rfm
WHERE f > 0      -- khách chỉ có dòng hủy thì không có lần mua nào trong kỳ
  AND m > 0      -- khách đã hủy hết
ORDER BY customer_id;
