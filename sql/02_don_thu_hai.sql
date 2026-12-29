-- Bao nhiêu khách quay lại sau lần mua đầu, và sau bao lâu?
-- Chỉ xét khách có lần mua đầu từ 01/03 tới 10/09/2011: đã vắng mặt ít nhất ba tháng đầu
-- của dữ liệu (đỡ nhầm khách cũ thành khách mới) và còn đủ 90 ngày phía sau để quan sát.

WITH ngay_mua AS (
    SELECT DISTINCT customer_id, CAST(invoice_date AS date) AS ngay
    FROM giao_dich
    WHERE customer_id IS NOT NULL
      AND invoice_no NOT LIKE 'C%'
      AND quantity > 0 AND unit_price > 0
),
thu_tu AS (
    SELECT customer_id, ngay,
           ROW_NUMBER() OVER (PARTITION BY customer_id ORDER BY ngay) AS lan,
           LEAD(ngay)   OVER (PARTITION BY customer_id ORDER BY ngay) AS ngay_ke
    FROM ngay_mua
)
SELECT COUNT(*)                                                       AS so_khach,
       ROUND(AVG(CASE WHEN ngay_ke - ngay <= 30 THEN 1.0 ELSE 0 END), 3) AS trong_30_ngay,
       ROUND(AVG(CASE WHEN ngay_ke - ngay <= 60 THEN 1.0 ELSE 0 END), 3) AS trong_60_ngay,
       ROUND(AVG(CASE WHEN ngay_ke - ngay <= 90 THEN 1.0 ELSE 0 END), 3) AS trong_90_ngay,
       PERCENTILE_CONT(0.5) WITHIN GROUP (ORDER BY ngay_ke - ngay)    AS trung_vi_ngay_quay_lai
FROM thu_tu
WHERE lan = 1
  AND ngay >= DATE '2011-03-01' AND ngay <= DATE '2011-09-10';
