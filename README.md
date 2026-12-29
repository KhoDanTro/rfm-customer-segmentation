# Phân khúc khách hàng RFM, kiểm chứng bằng 90 ngày mua sau đó

Một cửa hàng quà tặng trực tuyến ở Anh muốn biết nên dồn công chăm sóc vào nhóm khách nào. Dự án chia 4.317 khách thành bốn nhóm theo hành vi mua, rồi kiểm tra xem các nhóm đó có báo trước được ai sẽ mua trong 90 ngày tiếp theo hay không.

**Kết luận:** 715 khách Chủ lực (16,6%) tạo ra 64,7% doanh thu thuần, và khoảng chín trong mười người mua lại trong 90 ngày. Giữ họ đáng tiền hơn kéo khách cũ quay lại, tính trên mỗi khách được chăm sóc thì gấp khoảng bảy lần.

## Kết quả

| Nhóm | Số khách | Lần mua cuối (trung vị) | Số hóa đơn (trung vị) | % doanh thu thuần | % mua lại trong 90 ngày, hai kỳ |
|---|---|---|---|---|---|
| Chủ lực | 715 | 9 ngày trước | 10 | 64,7 | 89 và 93 |
| Mua thưa | 1.182 | 52 ngày trước | 4 | 23,6 | 61 và 67 |
| Vừa mua, ít đơn | 878 | 20 ngày trước | 2 | 5,0 | 46 và 59 |
| Lâu không mua | 1.542 | 186 ngày trước | 1 | 6,6 | 28 và 38 |

![Tỷ lệ mua lại của bốn nhóm trong hai kỳ 90 ngày](figures/kiem_chung_90_ngay.png)

Hai kỳ kiểm chứng là 13/06 tới 10/09/2011 và 11/09 tới 09/12/2011. Mỗi lần chỉ dùng dữ liệu trước kỳ đó để phân nhóm.

## Đề xuất

1. **Chủ lực:** phân người phụ trách riêng 44 khách đầu bảng, vì họ chiếm 29,9% doanh thu thuần. Liên hệ khi một khách vắng quá 59 ngày.
2. **Vừa mua, ít đơn:** mời đơn thứ hai trong khoảng ngày 30 tới 60. Chỉ 39% khách mua lần đầu quay lại trong 90 ngày.
3. **Mua thưa và Lâu không mua:** chỉ gửi ưu đãi kèm nhóm đối chứng. Gộp hai nhóm thì đo được mức tăng từ 5,4 điểm phần trăm, nhỏ hơn thế phải chạy lâu hơn.

## Cách làm

- **Dữ liệu:** [UCI Online Retail](https://archive.ics.uci.edu/dataset/352/online+retail), 541.909 dòng, 01/12/2010 tới 09/12/2011, giấy phép CC BY 4.0.
- **Doanh thu là số đã trừ hàng hủy.** Một khách đặt đơn 168.470 £ rồi hủy sau 12 phút. Không trừ thì người này đứng thứ tư về doanh thu.
- **Không bỏ khách ngoại lai.** 63 khách trên bách phân vị 99% giữ 34% doanh thu gộp. Phép `ln(x + 1)` đủ để K-means không bị họ kéo lệch.
- **K-means với K = 4,** chọn theo silhouette, độ ổn định khi lấy lại mẫu khách 50 lần, và nhu cầu tách khách vừa mua khỏi khách đã bỏ đi.
- **Tính lại RFM bằng SQL** ([`sql/01_rfm.sql`](sql/01_rfm.sql)), khớp với pandas ở từng khách.
- **So với iK-means,** thuật toán của Đồ án 1: ở cùng số cụm nó không hơn K-means++, và số cụm nó tìm ra phụ thuộc vào ngưỡng đặt tay.

Bản đầu của dự án có vài chỗ sai. Từng chỗ, bằng chứng và cách sửa nằm trong [`docs/THAM_DINH.md`](docs/THAM_DINH.md).

## Điều chưa khẳng định được

- Silhouette 0,33 là thấp. Bốn nhóm là cách chia một dải liên tục cho dễ dùng, không phải bốn loại khách tách biệt.
- Để chọn người nhận ưu đãi, xếp theo tổng chi tiêu cũng tốt ngang phân cụm.
- 16,5% tiền bán ra không có mã khách nên nằm ngoài phân tích. Nhiều khách của cửa hàng là đơn vị bán buôn.
- Chưa có thử nghiệm nào chứng minh ưu đãi làm khách mua thêm.

## Chạy lại

```bash
pip install -r requirements.txt
# đặt tệp dữ liệu vào data/Online Retail.xlsx, xem data/README.md
pytest -q
jupyter nbconvert --to notebook --execute --inplace notebooks/01_rfm_kmeans.ipynb
```

| Đường dẫn | Nội dung |
|---|---|
| `notebooks/01_rfm_kmeans.ipynb` | Toàn bộ phân tích, đã chạy sẵn |
| `src/rfm.py` | Các hàm làm sạch, tính RFM, phân cụm, kiểm chứng |
| `sql/` | RFM và tỷ lệ có đơn thứ hai, chạy được trên PostgreSQL và DuckDB |
| `tests/` | 11 kiểm thử, trong đó có đối chiếu SQL với pandas |
| `outputs/phan_khuc_khach_hang.csv` | Nhóm của từng khách, mở được bằng Excel hoặc Power BI |
| `docs/THAM_DINH.md` | Những chỗ đã sửa so với bản đầu |

## Về việc dùng AI

Dự án bắt đầu từ Đồ án 1 của tác giả ở Đại học Bách khoa Hà Nội (K-means và iK-means trên dữ liệu RFM). Bản đầu trên GitHub, tháng 11/2026, do Claude (Anthropic) sắp xếp và viết lại từ mã đồ án. Bản này, tháng 12/2026, cũng do Claude thẩm định và viết theo yêu cầu của tác giả: mã trong `src/`, `sql/`, `tests/`, notebook và README. Số liệu được kiểm bằng cách chạy lại trên dữ liệu gốc, tính lại RFM bằng SQL rồi so từng khách, và 11 kiểm thử.

Phần của tác giả trong bản này là giám sát, kiểm tra, đánh giá kết quả và duyệt trước khi gộp vào nhánh chính. Tác giả không tự viết phần mã trong bản này.
