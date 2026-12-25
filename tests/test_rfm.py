"""Chạy: pytest -q

Phần đầu dùng dữ liệu tự đặt nên chạy được ngay. Phần cuối cần tệp gốc của UCI, thiếu tệp thì bỏ qua.
"""
import sys
from pathlib import Path

import duckdb
import numpy as np
import pandas as pd
import pytest

GOC = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(GOC / "src"))
import rfm as r  # noqa: E402

TEP = GOC / "data" / "Online Retail.xlsx"
COT = ["InvoiceNo", "StockCode", "Description", "Quantity", "InvoiceDate", "UnitPrice", "CustomerID", "Country"]


def bang(*dong):
    ds = [(so, "A", "x", sl, pd.Timestamp(ngay), gia, ma, "UK") for so, sl, ngay, gia, ma in dong]
    return pd.DataFrame(ds, columns=COT)


NHO = bang(
    ("1", 10, "2011-01-01 09:00", 2.0, 1),    # khách 1: hai hóa đơn, trả lại một phần
    ("1", 5, "2011-01-01 09:00", 1.0, 1),
    ("2", 1, "2011-01-10 23:00", 4.0, 1),
    ("C3", -2, "2011-01-11 10:00", 2.0, 1),
    ("4", 1000, "2011-01-12 09:00", 7.7, 2),  # khách 2: mua rồi hủy hết
    ("C5", -1000, "2011-01-12 09:10", 7.7, 2),
    ("C6", -1, "2011-01-05 09:00", 3.0, 3),   # khách 3: chỉ có dòng hủy
    ("7", 1, "2011-01-03 09:00", 0.0, 1),     # hàng tặng, giá 0
    ("8", 3, "2011-01-04 09:00", 5.0, None),  # không có mã khách
)


def test_lam_sach_giu_dong_huy_va_bo_gia_0():
    gd, buoc = r.lam_sach(NHO)
    assert buoc["Số dòng"].tolist() == [9, 8, 7, 4, 3]
    assert gd["huy"].sum() == 3


def test_rfm_tru_tien_huy():
    rfm = r.tinh_rfm(r.lam_sach(NHO)[0], "2011-01-13")
    assert rfm.loc[1, ["R", "F", "M", "M_gop"]].tolist() == [3, 2, 25.0, 29.0]
    assert rfm.loc[2, "M"] == 0           # hủy hết thì doanh thu thuần đúng bằng 0
    assert 3 not in rfm.index


def test_rfm_khong_nhin_du_lieu_sau_ngay_moc():
    rfm = r.tinh_rfm(r.lam_sach(NHO)[0], "2011-01-10")
    assert rfm.index.tolist() == [1]
    assert rfm.loc[1, ["R", "F", "M"]].tolist() == [9, 1, 25.0]


def test_dat_ten_khong_phu_thuoc_so_thu_tu_cum():
    rfm = pd.DataFrame({"R": [5, 50, 10, 200], "F": [12, 4, 1, 1], "M": [5000, 1300, 300, 280]}, index=list("abcd"))
    mong = [r.CHU_LUC, r.MUA_THUA, r.VUA_MUA, r.LAU_KHONG_MUA]
    for nhan in ([0, 1, 2, 3], [3, 0, 1, 2], [2, 3, 0, 1]):
        assert r.dat_ten(rfm, np.array(nhan)).tolist() == mong


def test_ikmeans_tim_dung_ba_cum_tach_ro():
    rng = np.random.default_rng(0)
    X = np.vstack([rng.normal(t, 0.2, (100, 2)) for t in ([0, 0], [8, 0], [0, 9])])
    X = X - X.mean(axis=0)
    km = r.ikmeans(X, 0.05)
    assert km.n_clusters == 3
    assert sorted(np.bincount(km.labels_)) == [100, 100, 100]


def test_wilson_va_co_mau():
    # Đối chiếu ngoài: Wilson 95% của 10/100 là (0,0552; 0,1744); 30% lên 35% cần khoảng 1.374 khách mỗi bên
    assert np.allclose(r.wilson(10, 100), (0.0552, 0.1744), atol=1e-4)
    assert round(r.co_mau(0.30, 0.35)) == 1374
    assert abs(r.co_mau(0.3, 0.3 + r.chenh_nho_nhat(0.3, 800)) - 800) < 1e-3


def test_diem_rfm_chia_deu():
    rfm = pd.DataFrame({"R": range(100), "F": range(100, 0, -1), "M": range(100, 0, -1)})
    d = r.diem_rfm(rfm)
    assert d.min() == 3 and d.max() == 15 and d.iloc[0] == 15


def chay_sql(raw, ten):
    gd = raw.rename(columns=dict(zip(COT, ["invoice_no", "stock_code", "description", "quantity",
                                           "invoice_date", "unit_price", "customer_id", "country"])))
    gd["unit_price"] = gd["unit_price"].astype(float)
    con = duckdb.connect()
    con.register("goc", gd)
    con.execute("CREATE TABLE giao_dich AS SELECT * REPLACE (CAST(unit_price AS DECIMAL(12,4)) AS unit_price) FROM goc")
    return con.execute((GOC / "sql" / ten).read_text(encoding="utf-8")).df()


def test_sql_khop_pandas_tren_du_lieu_nho():
    sql = chay_sql(NHO, "01_rfm.sql")
    # NHO không có dữ liệu tới 10/12/2011 nên chỉ so F và M; R so ở phần dữ liệu thật
    assert sql[["customer_id", "f", "m"]].values.tolist() == [[1, 2, 25.0]]


# ---------- Dữ liệu thật ----------

@pytest.fixture(scope="module")
def raw():
    if not TEP.exists():
        pytest.skip("Chưa có data/Online Retail.xlsx")
    return r.doc_du_lieu(TEP)


@pytest.fixture(scope="module")
def gd(raw):
    return r.lam_sach(raw)[0]


def test_so_dong_du_lieu_that(raw):
    assert r.lam_sach(raw)[1]["Số dòng"].tolist() == [541909, 406829, 406789, 397884, 8905]


def test_sql_khop_pandas_tung_khach(raw, gd):
    p = r.tinh_rfm(gd, "2011-12-10")
    p = p[p["M"] > 0]
    s = chay_sql(raw, "01_rfm.sql").set_index("customer_id")
    assert len(p) == len(s) == 4317
    assert (p["R"] == s["r"]).all() and (p["F"] == s["f"]).all()
    assert np.allclose(p["M"], s["m"].astype(float), atol=0.011)


def test_ty_trong_bon_nhom(gd):
    g = r.phan_nhom(r.tinh_rfm(gd, "2011-12-10"))
    assert g.groupby("nhom").size()[r.THU_TU].tolist() == [715, 1182, 878, 1542]
    ty_trong = g.groupby("nhom")["M"].sum()[r.THU_TU] / g["M"].sum()
    assert np.allclose(ty_trong, [0.6475, 0.2361, 0.0505, 0.0660], atol=5e-4)
