# Thẩm định bản đầu và những gì đã sửa

Bản đầu là commit `277ccd7` ngày 24/11/2026. Chạy lại notebook của bản đó trên dữ liệu gốc cho ra đúng mọi con số đã công bố, nên lỗi nằm ở định nghĩa và cách kết luận, không nằm ở mã chạy sai. Cột cuối ghi mục của notebook hiện tại có bằng chứng.

| # | Vấn đề | Bản đầu | Bản này | Mục |
|---|---|---|---|---|
| 1 | Bỏ 63 khách trên bách phân vị 99% rồi tính tỷ trọng doanh thu trên phần còn lại | "21,1% khách chiếm 61,4% doanh thu" | 63 khách đó giữ 34,1% doanh thu gộp. Tính trên toàn bộ thì hai cụm kia chỉ chiếm 40,4%. Bản này giữ lại mọi khách | 3 |
| 2 | Bỏ dòng hủy nhưng vẫn giữ dòng mua tương ứng | M là tiền gộp | M là tiền đã trừ hủy. Tổng giảm 6,7%, hai trong mười khách lớn nhất về gần 0 | 2 |
| 3 | So iK-means K = 7 với K-means K = 4 rồi gọi là "đánh đổi" | Silhouette 0,278 và 0,333 | So ở cùng K = 7: K-means++ tốt hơn ở cả WCSS (2.493,8 và 2.516,5) lẫn silhouette (0,305 và 0,278) | 7 |
| 4 | "Tự tìm K = 7" | Một ngưỡng cố định 3% | Ngưỡng từ 10% xuống 1% cho K từ 4 tới 10. Đổi mẫu khách cho K từ 6 tới 9 | 7 |
| 5 | Điểm gốc của iK-means bị tính lại sau mỗi lần tách cụm | Khác thuật toán gốc | Có cả hai cách, mặc định theo de Amorim và Mirkin (2012) | 7 |
| 6 | Độ ổn định chỉ đo bằng cách đổi seed | ARI 0,997 | Lấy lại mẫu khách 50 lần: ARI trung vị 0,84, 93,7% khách giữ đúng nhóm | 4 |
| 7 | Tên cụm xếp theo M | "Trung Thành" có R trung bình 68 ngày và 3,3 đơn, kém "Tiềm Năng" (8 ngày, 3,7 đơn) ở cả hai | Tên theo trung vị R, F, M, kiểm tra bằng tỷ lệ mua lại | 5, 6 |
| 8 | Không kiểm tra các nhóm có ích hay không | Chỉ có chỉ số hình học | Kiểm chứng trên hai kỳ 90 ngày, so với điểm RFM và xếp theo M | 6 |
| 9 | Đề xuất chung chung | "Chăm sóc ưu tiên", "kéo khách quay lại" | Có quy mô, thứ tự ưu tiên, ngưỡng cảnh báo và cỡ mẫu thử nghiệm | 9 |
| 10 | Không nói tới phần thiếu mã khách | Chỉ ghi số dòng bị bỏ | Nêu rõ 16,5% tiền bán ra nằm ngoài phân tích | 1 |

## Cách tính con số 40,4%

Hai cụm đầu của bản cũ có tổng 3.602.023 £. Mẫu số của bản cũ là 5.870.772 £, chỉ gồm 4.275 khách được giữ. Doanh thu gộp của cả 4.338 khách là 8.911.408 £, và 3.602.023 / 8.911.408 = 40,4%.

## Những thay đổi khác

- R đếm theo ngày lịch thay vì theo khoảng tròn 24 giờ, để SQL và pandas ra cùng một số.
- Thêm `sql/`, `tests/`, `outputs/`. Bỏ hình phân tán cũ vì chú giải che mất các khách lớn và bảy màu chồng lên nhau.
- Bỏ `reports/DOI_CHIEU_BAO_CAO.md` vì tệp đó nói về một báo cáo không có trong kho.

## Đối chiếu độc lập

- `sql/01_rfm.sql` chạy trên PostgreSQL 16 và DuckDB cho 4.317 khách, khớp R, F, M của pandas ở từng khách.
- `sql/02_don_thu_hai.sql` cho 1.688 khách và 14,2%, 28,9%, 39,2% quay lại trong 30, 60, 90 ngày, đúng như notebook.
