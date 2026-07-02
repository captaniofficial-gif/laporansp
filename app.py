import streamlit as st
import pandas as pd
from io import BytesIO
import re

st.set_page_config(page_title="Laporan Shopee", layout="wide")
st.title("Laporan Shopee - Ringkasan & Profit")

uploaded = st.file_uploader(
    "Upload laporan Shopee (.xlsx/.csv)",
    type=["xlsx", "csv"]
)


def ambil_varian(nama_produk, varian):
    if pd.notna(varian) and str(varian).strip():
        return str(varian)

    teks = str(nama_produk).lower()
    hasil = re.search(r'(\d+)\s*ml', teks)

    if hasil:
        return f"{hasil.group(1)}ml"

    return "30ml"


def get_modal(varian):
    txt = str(varian).lower().replace(" ", "")

    if "15ml" in txt:
        return 15000

    if "30ml" in txt:
        return 25000

    return 25000


def konversi_uang(x):
    if pd.isna(x):
        return 0

    if isinstance(x, (int, float)):
        if x < 1000:
            return int(round(x * 1000))
        return int(round(x))

    x = str(x).strip()

    x = (
        x.replace("'", "")
        .replace("Rp", "")
        .replace(" ", "")
    )

    if x == "":
        return 0

    # 90.000
    if "." in x and "," not in x:
        bagian = x.split(".")
        if all(len(i) == 3 for i in bagian[1:]):
            return int("".join(bagian))

    # 90.000,00
    if "." in x and "," in x:
        x = x.replace(".", "")
        x = x.split(",")[0]
        return int(x)

    try:
        angka = float(x)

        if angka < 1000:
            return int(round(angka * 1000))

        return int(round(angka))

    except:
        return 0


def tambah_total(df):
    if df.empty:
        return df

    total = {}

    for col in df.columns:
        total[col] = ""

    if "No Pesanan" in df.columns:
        total["No Pesanan"] = "TOTAL"

    for col in [
        "Qty",
        "Uang Diterima",
        "Modal Satuan",
        "Total Modal",
        "Profit"
    ]:
        if col in df.columns:
            total[col] = pd.to_numeric(
                df[col],
                errors="coerce"
            ).fillna(0).sum()

    return pd.concat(
        [df, pd.DataFrame([total])],
        ignore_index=True
    )


if uploaded:

    if uploaded.name.endswith(".csv"):
        df = pd.read_csv(uploaded)
    else:
        df = pd.read_excel(uploaded)

    st.subheader("Preview Data Asli")
    st.dataframe(df.head())

    col_order = "No. Pesanan"
    col_resi = "No. Resi"
    col_tanggal = "Waktu Pesanan Dibuat"
    col_status = "Status Pesanan"
    col_produk = "Nama Produk"
    col_varian = "Nama Variasi"
    col_qty = "Jumlah"
    col_subtotal = "Subtotal Pesanan"

    col_return = "Status Pembatalan/ Pengembalian"
    col_alasan_batal = "Alasan Pembatalan"

    varian_baru = [
        ambil_varian(p, v)
        for p, v in zip(
            df[col_produk],
            df[col_varian]
        )
    ]

    ringkasan = pd.DataFrame({
        "No Pesanan": df[col_order],
        "Resi": df[col_resi],
        "Tanggal": df[col_tanggal],
        "Status": df[col_status],
        "Nama Produk": df[col_produk],
        "Varian": varian_baru,
        "Qty": df[col_qty],
        "Uang Diterima": df[col_subtotal]
    })

    if col_return in df.columns:
        ringkasan["Status Return"] = df[col_return]

    if col_alasan_batal in df.columns:
        ringkasan["Alasan Pembatalan"] = df[col_alasan_batal]

    ringkasan["Uang Diterima"] = (
        ringkasan["Uang Diterima"]
        .apply(konversi_uang)
    )

    ringkasan["Qty"] = pd.to_numeric(
        ringkasan["Qty"],
        errors="coerce"
    ).fillna(0)

    ringkasan["Modal Satuan"] = (
        ringkasan["Varian"]
        .apply(get_modal)
    )

    ringkasan["Total Modal"] = (
        ringkasan["Qty"]
        * ringkasan["Modal Satuan"]
    )

    ringkasan["Profit"] = (
        ringkasan["Uang Diterima"]
        - ringkasan["Total Modal"]
    )

    ringkasan["Uang Diterima"] = (
        ringkasan["Uang Diterima"]
        .fillna(0)
        .astype(int)
    )

    ringkasan["Total Modal"] = (
        ringkasan["Total Modal"]
        .fillna(0)
        .astype(int)
    )

    ringkasan["Profit"] = (
        ringkasan["Profit"]
        .fillna(0)
        .astype(int)
    )

    status = (
        ringkasan["Status"]
        .astype(str)
        .str.lower()
        .str.strip()
    )

    if col_return in df.columns:
        status_return = (
            df[col_return]
            .fillna("")
            .astype(str)
            .str.lower()
            .str.strip()
        )
    else:
        status_return = pd.Series(
            "",
            index=ringkasan.index
        )

    if col_alasan_batal in df.columns:
        alasan_batal = (
            df[col_alasan_batal]
            .fillna("")
            .astype(str)
            .str.lower()
            .str.strip()
        )
    else:
        alasan_batal = pd.Series(
            "",
            index=ringkasan.index
        )

    mask_return = (
        status_return.str.contains(
            "refund|pengembalian|retur|permintaan disetujui",
            na=False
        )
        |
        alasan_batal.str.contains(
            "pengiriman gagal|dibatalkan",
            na=False
        )
    )

    mask_selesai = (
        status == "selesai"
    )

    ret = ringkasan[
        mask_return
    ]

    selesai = ringkasan[
        mask_selesai & ~mask_return
    ]

    belum = ringkasan[
        ~mask_selesai & ~mask_return
    ]

    c1, c2, c3, c4 = st.columns(4)

    c1.metric(
        "Total Order",
        len(ringkasan)
    )

    c2.metric(
        "Selesai",
        len(selesai)
    )

    c3.metric(
        "Belum Selesai",
        len(belum)
    )

    c4.metric(
        "Return",
        len(ret)
    )

    st.subheader("Ringkasan")
    st.dataframe(ringkasan)

    ringkasan_export = tambah_total(ringkasan)
    selesai_export = tambah_total(selesai)
    belum_export = tambah_total(belum)
    ret_export = tambah_total(ret)

    output = BytesIO()

    with pd.ExcelWriter(
        output,
        engine="openpyxl"
    ) as writer:

        df.to_excel(
            writer,
            sheet_name="Sheet1",
            index=False
        )

        ringkasan_export.to_excel(
            writer,
            sheet_name="Ringkasan",
            index=False
        )

        selesai_export.to_excel(
            writer,
            sheet_name="Selesai",
            index=False
        )

        belum_export.to_excel(
            writer,
            sheet_name="Belum Selesai",
            index=False
        )

        ret_export.to_excel(
            writer,
            sheet_name="Return",
            index=False
        )

    st.download_button(
        "Download Hasil Excel",
        data=output.getvalue(),
        file_name="laporan_shopee_hasil.xlsx",
        mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"
    )