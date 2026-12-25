"""Các hàm dùng chung cho notebook và kiểm thử.

Mỗi hàm làm một việc và không đọc biến toàn cục, để có thể kiểm thử riêng.
"""
from pathlib import Path

import numpy as np
import pandas as pd
from scipy.optimize import brentq
from scipy.stats import norm
from sklearn.cluster import KMeans
from sklearn.metrics import adjusted_rand_score
from sklearn.preprocessing import StandardScaler

SEED = 42
CHU_LUC, MUA_THUA = "Chủ lực", "Mua thưa"
VUA_MUA, LAU_KHONG_MUA = "Vừa mua, ít đơn", "Lâu không mua"
THU_TU = [CHU_LUC, MUA_THUA, VUA_MUA, LAU_KHONG_MUA]


# ---------- Dữ liệu ----------

def doc_du_lieu(duong_dan):
    """Đọc tệp Online Retail.xlsx của UCI. Mã hóa đơn và mã hàng giữ ở dạng chữ."""
    return pd.read_excel(Path(duong_dan), dtype={"InvoiceNo": str, "StockCode": str})


def lam_sach(raw):
    """Trả về (giao dịch, bảng số dòng sau từng bước).

    Dòng hủy (mã bắt đầu bằng "C") được giữ lại và đánh dấu, vì phải trừ chúng khỏi doanh thu.
    """
    buoc = [("Dữ liệu gốc", len(raw))]
    gd = raw.dropna(subset=["CustomerID"]).copy()
    buoc.append(("Có mã khách", len(gd)))
    gd["CustomerID"] = gd["CustomerID"].astype(int)
    gd["huy"] = gd["InvoiceNo"].str.startswith("C")
    gd["thanh_tien"] = gd["Quantity"] * gd["UnitPrice"]
    gd = gd[gd["huy"] | ((gd["Quantity"] > 0) & (gd["UnitPrice"] > 0))]
    buoc.append(("Bỏ dòng bán có giá bằng 0", len(gd)))
    buoc.append(("   trong đó: dòng bán", int((~gd["huy"]).sum())))
    buoc.append(("   trong đó: dòng hủy", int(gd["huy"].sum())))
    return gd, pd.DataFrame(buoc, columns=["Bước", "Số dòng"])


def tinh_rfm(gd, ngay_moc):
    """R, F, M của từng khách tính tới trước ngày mốc.

    R: số ngày theo lịch từ lần mua cuối tới ngày mốc.
    F: số hóa đơn bán khác nhau.
    M: tiền mua trừ tiền hủy (doanh thu thuần). M_gop là số chưa trừ, chỉ để đối chiếu.
    """
    ngay_moc = pd.Timestamp(ngay_moc)
    gd = gd[gd["InvoiceDate"] < ngay_moc]
    ban = gd[~gd["huy"]]
    rfm = ban.groupby("CustomerID").agg(
        lan_dau=("InvoiceDate", "min"),
        lan_cuoi=("InvoiceDate", "max"),
        F=("InvoiceNo", "nunique"),
        M_gop=("thanh_tien", "sum"),
    )
    rfm["R"] = (ngay_moc - rfm["lan_cuoi"].dt.normalize()).dt.days
    rfm["tuoi"] = (ngay_moc - rfm["lan_dau"].dt.normalize()).dt.days
    rfm["M"] = gd.groupby("CustomerID")["thanh_tien"].sum().round(2)
    return rfm[["R", "F", "M", "M_gop", "tuoi", "lan_dau", "lan_cuoi"]]


# ---------- Phân cụm ----------

def chuan_hoa(rfm, cot=("R", "F", "M")):
    """ln(x + 1) rồi đưa về trung bình 0, độ lệch chuẩn 1."""
    return StandardScaler().fit_transform(np.log1p(rfm[list(cot)].astype(float)))


def kmeans(X, k, seed=SEED, n_init=20):
    return KMeans(n_clusters=k, init="k-means++", n_init=n_init, random_state=seed).fit(X)


def dat_ten(rfm, nhan):
    """Đặt tên bốn cụm theo trung vị R, F, M, không theo số thứ tự mà K-means trả về."""
    tv = rfm.groupby(nhan)[["R", "F", "M"]].median()
    if len(tv) != 4:
        raise ValueError("Quy tắc đặt tên chỉ dùng cho bốn cụm")
    chu_luc = tv["M"].idxmax()
    con_lai = tv.drop(chu_luc)
    mua_thua = con_lai["F"].idxmax()
    con_lai = con_lai.drop(mua_thua)
    ten = {chu_luc: CHU_LUC, mua_thua: MUA_THUA,
           con_lai["R"].idxmin(): VUA_MUA, con_lai["R"].idxmax(): LAU_KHONG_MUA}
    return pd.Series(nhan, index=rfm.index).map(ten)


def phan_nhom(rfm):
    """Bốn nhóm khách. Khách có M ≤ 0 (đã hủy hết) không được phân nhóm."""
    rfm = rfm[rfm["M"] > 0].copy()
    rfm["nhom"] = dat_ten(rfm, kmeans(chuan_hoa(rfm), 4).labels_)
    return rfm


def on_dinh_bootstrap(X, k, so_lan=50, seed=0):
    """ARI giữa cụm gốc và cụm học từ mẫu lấy lại có hoàn lại (đổi khách, không chỉ đổi seed)."""
    rng = np.random.default_rng(seed)
    goc = kmeans(X, k).labels_
    ari = []
    for i in range(so_lan):
        mau = rng.integers(0, len(X), len(X))
        ari.append(adjusted_rand_score(goc, kmeans(X[mau], k, seed=i, n_init=5).predict(X)))
    return np.array(ari)


# ---------- iK-means ----------

def cum_bat_thuong(X, goc):
    """Tách một cụm bất thường: bắt đầu từ điểm xa gốc nhất, gom các điểm gần nó hơn gần gốc."""
    d_goc = np.linalg.norm(X - goc, axis=1)
    tam = X[d_goc.argmax()]
    while True:
        thuoc = np.linalg.norm(X - tam, axis=1) < d_goc
        if not thuoc.any():
            return thuoc
        tam_moi = X[thuoc].mean(axis=0)
        if np.allclose(tam, tam_moi, atol=1e-4):
            return thuoc
        tam = tam_moi


def ikmeans(X, ty_le_nho_nhat, goc_co_dinh=True):
    """iK-means: tách lần lượt cụm bất thường, bỏ cụm nhỏ, lấy tâm còn lại khởi tạo K-means.

    goc_co_dinh=True giữ gốc ở trung bình toàn bộ dữ liệu (de Amorim và Mirkin, 2012).
    goc_co_dinh=False tính lại gốc trên phần còn lại, là cách mã Đồ án 1 đã làm.
    """
    con, goc, tam = X, X.mean(axis=0), []
    while len(con):
        thuoc = cum_bat_thuong(con, goc if goc_co_dinh else con.mean(axis=0))
        het = not thuoc.any() or thuoc.all()
        cum = con if het else con[thuoc]
        if len(cum) >= ty_le_nho_nhat * len(X):
            tam.append(cum.mean(axis=0))
        if het:
            break
        con = con[~thuoc]
    return KMeans(n_clusters=len(tam), init=np.array(tam), n_init=1).fit(X)


# ---------- Kiểm chứng ----------

def kiem_chung(gd, ngay_cat, so_ngay=90):
    """Phân nhóm chỉ bằng dữ liệu trước ngày cắt, rồi ghi lại khách mua gì trong so_ngay sau đó."""
    ngay_cat = pd.Timestamp(ngay_cat)
    rfm = phan_nhom(tinh_rfm(gd, ngay_cat))
    sau = gd[(gd["InvoiceDate"] >= ngay_cat) & (gd["InvoiceDate"] < ngay_cat + pd.Timedelta(days=so_ngay))]
    rfm["mua_lai"] = rfm.index.isin(sau.loc[~sau["huy"], "CustomerID"])
    rfm["tien_sau"] = sau.groupby("CustomerID")["thanh_tien"].sum().reindex(rfm.index).fillna(0)
    return rfm


def wilson(so_ca, n, tin_cay=0.95):
    """Khoảng tin cậy Wilson cho một tỷ lệ."""
    z = norm.ppf(0.5 + tin_cay / 2)
    p = so_ca / n
    giua = (p + z**2 / (2 * n)) / (1 + z**2 / n)
    nua = z * np.sqrt(p * (1 - p) / n + z**2 / (4 * n**2)) / (1 + z**2 / n)
    return giua - nua, giua + nua


def diem_rfm(rfm):
    """Tổng điểm 1 tới 5 của R, F, M theo ngũ phân vị (cách chấm RFM truyền thống)."""
    hang = lambda s: np.ceil(s.rank(method="first") / len(s) * 5)
    return hang(-rfm["R"]) + hang(rfm["F"]) + hang(rfm["M"])


def bat_duoc(rfm, xep_theo, ty_le=0.2):
    """Phần doanh thu kỳ sau nằm trong ty_le khách đứng đầu khi xếp theo một tiêu chí."""
    n = round(len(rfm) * ty_le)
    dau = pd.Series(xep_theo, index=rfm.index).sort_values(ascending=False, kind="stable").index[:n]
    return rfm.loc[dau, "tien_sau"].sum() / rfm["tien_sau"].sum()


# ---------- Cỡ mẫu thử nghiệm ----------

def co_mau(p1, p2, alpha=0.05, luc=0.8):
    """Số khách mỗi bên để phát hiện chênh lệch p1 và p2 (hai phía, xấp xỉ chuẩn)."""
    z = norm.ppf(1 - alpha / 2) + norm.ppf(luc)
    return z**2 * (p1 * (1 - p1) + p2 * (1 - p2)) / (p1 - p2) ** 2


def chenh_nho_nhat(p, n_moi_ben, alpha=0.05, luc=0.8):
    """Mức tăng tỷ lệ nhỏ nhất mà thử nghiệm với n_moi_ben khách mỗi bên phát hiện được."""
    return brentq(lambda d: co_mau(p, p + d, alpha, luc) - n_moi_ben, 1e-4, 1 - p - 1e-4)
