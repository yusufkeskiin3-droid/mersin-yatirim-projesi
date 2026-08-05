
from __future__ import annotations

from pathlib import Path
import math
import re
import unicodedata

import numpy as np
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
import streamlit as st


st.set_page_config(
    page_title="Mersin Yatırım Radar",
    page_icon="⚡",
    layout="wide",
    initial_sidebar_state="expanded",
)

ROOT = Path(__file__).resolve().parent

DEFAULT_FILE = ROOT / "data" / "SPARKSATIR_Mersin.xlsx"

# Kurumsal ve renk-körlüğü açısından daha dengeli grafik paleti.
CHART_COLORS = [
    "#173F5F",  # koyu lacivert
    "#20639B",  # kurumsal mavi
    "#2A7F7F",  # petrol yeşili
    "#4C956C",  # dengeli yeşil
    "#8064A2",  # mor
    "#B36A5E",  # toprak
    "#C28E0E",  # vurgu altını
    "#62748A",  # gri-mavi
]
px.defaults.template = "plotly_white"
px.defaults.color_discrete_sequence = CHART_COLORS
px.defaults.color_continuous_scale = ["#EAF2F8", "#8CB8D8", "#20639B", "#173F5F"]

CANONICAL_COLUMNS = [
    "sorumlu_tanim", "bildirim_no", "bildirim_turu", "no",
    "kodlama_kisa_metni", "neden_kodu", "gelis_kanali", "gidis_kanali",
    "bildiren", "degistiren", "bildirim_tarihi", "kapanma_suresi_gun",
    "hedef_tamamlama_tarihi", "referans_tarihi", "istenen_baslangic",
    "istenen_bitis", "yerlesim_yeri", "mahalle_kodu", "mahalle_adi",
    "sokak_numarasi", "sokak_adi", "sonuc_kodu", "organizasyon", "ilce",
]

REASON_MAP = {
    "VA_DİREK": "Direk ve Deplase",
    "VA_DIREK": "Direk ve Deplase",
    "VA_YENİ A": "Yeni Aydınlatma",
    "VA_YENI A": "Yeni Aydınlatma",
    "VA_HAT K": "Hat ve Kablo",
    "VA_EK TE": "Ek Tesis / Kapasite",
    "VA_ELEKT": "Elektriksel İyileştirme",
    "VA_DAĞIT": "Dağıtım Şebekesi",
    "VA_DAGIT": "Dağıtım Şebekesi",
    "VA_SAHA": "Saha İnceleme",
    "VA_GENE": "Genel Yapım",
    "VA_TEDA": "TEDAŞ Koordinasyonu",
}

INVESTMENT_MAP = {
    "Direk ve Deplase": "Direk yenileme / deplase paketi",
    "Yeni Aydınlatma": "Yeni aydınlatma tesisi",
    "Hat ve Kablo": "Hat-kablo yenileme paketi",
    "Ek Tesis / Kapasite": "Ek tesis ve kapasite artırımı",
    "Elektriksel İyileştirme": "Elektriksel bakım ve koruma iyileştirmesi",
    "Dağıtım Şebekesi": "Dağıtım şebekesi rehabilitasyonu",
    "Saha İnceleme": "Saha etüt ve keşif programı",
    "Genel Yapım": "Genel yapım ve iyileştirme paketi",
    "TEDAŞ Koordinasyonu": "TEDAŞ koordinasyon ve uygunluk çalışması",
    "Diğer": "Teknik inceleme ve proje geliştirme",
}

BASE_COSTS = {
    "Direk yenileme / deplase paketi": 2_100_000,
    "Yeni aydınlatma tesisi": 1_350_000,
    "Hat-kablo yenileme paketi": 3_400_000,
    "Ek tesis ve kapasite artırımı": 4_250_000,
    "Elektriksel bakım ve koruma iyileştirmesi": 1_800_000,
    "Dağıtım şebekesi rehabilitasyonu": 4_800_000,
    "Saha etüt ve keşif programı": 650_000,
    "Genel yapım ve iyileştirme paketi": 2_600_000,
    "TEDAŞ koordinasyon ve uygunluk çalışması": 900_000,
    "Teknik inceleme ve proje geliştirme": 750_000,
}

CRITICALITY = {
    "Direk ve Deplase": 0.88,
    "Yeni Aydınlatma": 0.62,
    "Hat ve Kablo": 0.92,
    "Ek Tesis / Kapasite": 0.95,
    "Elektriksel İyileştirme": 0.84,
    "Dağıtım Şebekesi": 0.96,
    "Saha İnceleme": 0.52,
    "Genel Yapım": 0.58,
    "TEDAŞ Koordinasyonu": 0.50,
    "Diğer": 0.45,
}

ACTION_TEXT = {
    "Direk yenileme / deplase paketi":
        "Direklerin saha kontrolü, deplase gereksiniminin doğrulanması, keşif-metraj ve uygulama planı hazırlanması.",
    "Yeni aydınlatma tesisi":
        "Aydınlatma ihtiyacının gece keşfiyle doğrulanması, armatür/direk yerleşimi ve enerji besleme planının hazırlanması.",
    "Hat-kablo yenileme paketi":
        "Hat kesiti, kablo yaşı ve arıza geçmişinin kontrol edilmesi; kritik kesimlerin etaplı yenilenmesi.",
    "Ek tesis ve kapasite artırımı":
        "Yük tahmini yapılması; ek tesis, yeni bağlantı veya kapasite artırımı alternatiflerinin teknik-ekonomik karşılaştırılması.",
    "Elektriksel bakım ve koruma iyileştirmesi":
        "Koruma koordinasyonu, bağlantı noktaları ve saha ekipmanlarının bakım/yenileme kapsamının belirlenmesi.",
    "Dağıtım şebekesi rehabilitasyonu":
        "Bölgesel şebeke performansının incelenmesi ve hat, direk, bağlantı ile koruma bileşenlerini içeren bütünleşik rehabilitasyon.",
    "Saha etüt ve keşif programı":
        "Kayıtların sahada doğrulanması, fotoğraf/koordinat toplanması ve yatırım adayına dönüşebilecek noktaların belirlenmesi.",
    "Genel yapım ve iyileştirme paketi":
        "Benzer yapım taleplerinin tek iş paketi altında birleştirilmesi ve toplu ihale/uygulama fırsatının değerlendirilmesi.",
    "TEDAŞ koordinasyon ve uygunluk çalışması":
        "Teknik uygunluk, kabul ve onay süreçleri için gerekli dokümanların hazırlanması ve koordinasyon takviminin oluşturulması.",
    "Teknik inceleme ve proje geliştirme":
        "Kayıdın teknik kapsamının netleştirilmesi ve doğru yatırım sınıfına atanması.",
}


st.markdown(
    """
<style>
/* =========================================================
   MERSİN YATIRIM RADAR — PROFESYONEL TASARIM SİSTEMİ
   ========================================================= */
:root {
    --ink: #132238;
    --navy: #173F5F;
    --blue: #20639B;
    --teal: #2A7F7F;
    --green: #4C956C;
    --gold: #C28E0E;
    --muted: #5F6F82;
    --border: #D7E0E8;
    --surface: #FFFFFF;
    --canvas: #F3F6F8;
    --soft-blue: #EAF2F8;
    --soft-teal: #E9F4F3;
    --soft-gold: #FBF5E5;
}

/* Genel tipografi */
html, body, [class*="css"], .stApp {
    font-family: "Segoe UI", "Inter", "Helvetica Neue", Arial, sans-serif;
    color: var(--ink);
}
html {
    font-size: 17px;
}
.stApp {
    background: var(--canvas);
}
.block-container {
    max-width: 1480px;
    padding-top: 1.35rem;
    padding-bottom: 3rem;
    padding-left: 2rem;
    padding-right: 2rem;
}
p, li, label, .stMarkdown {
    line-height: 1.55;
}
h1, h2, h3, h4 {
    color: var(--ink);
    letter-spacing: -0.018em;
}
h1 {font-size: 2.25rem !important; font-weight: 760 !important;}
h2 {font-size: 1.55rem !important; font-weight: 740 !important;}
h3 {font-size: 1.18rem !important; font-weight: 720 !important;}

/* Sol menü */
[data-testid="stSidebar"] {
    background: linear-gradient(180deg, #112F49 0%, #173F5F 100%);
    border-right: 1px solid rgba(255,255,255,.09);
}
[data-testid="stSidebar"] > div {
    padding-top: 1.25rem;
}
[data-testid="stSidebar"] * {
    color: #F7FAFC;
}
[data-testid="stSidebar"] h2 {
    color: #FFFFFF !important;
    font-size: 1.32rem !important;
}
[data-testid="stSidebar"] p,
[data-testid="stSidebar"] small,
[data-testid="stSidebar"] .stCaption {
    color: #D7E4EE !important;
}
[data-testid="stSidebar"] .stRadio label,
[data-testid="stSidebar"] .stMultiSelect label,
[data-testid="stSidebar"] .stFileUploader label {
    font-size: 1rem;
    font-weight: 600;
}
[data-testid="stSidebar"] [data-baseweb="radio"] {
    background: rgba(255,255,255,.04);
    border-radius: 9px;
    padding: 5px 8px;
    margin-bottom: 3px;
}
[data-testid="stSidebar"] [data-baseweb="radio"]:hover {
    background: rgba(255,255,255,.10);
}

/* Hero */
.hero {
    border-radius: 18px;
    padding: 31px 34px;
    margin-bottom: 20px;
    color: #FFFFFF;
    background:
        linear-gradient(120deg, rgba(255,255,255,.04), rgba(255,255,255,0)),
        linear-gradient(110deg, #173F5F 0%, #20639B 62%, #2A7F7F 100%);
    border: 1px solid rgba(255,255,255,.18);
    box-shadow: 0 10px 28px rgba(19,34,56,.14);
}
.hero h1 {
    margin: 0;
    color: #FFFFFF !important;
    font-size: 2.35rem !important;
    line-height: 1.14;
}
.hero p {
    margin: .65rem 0 0;
    max-width: 980px;
    color: #ECF4F8;
    font-size: 1.07rem;
    line-height: 1.55;
}

/* KPI kartları */
[data-testid="stMetric"] {
    background: var(--surface);
    border: 1px solid var(--border);
    border-top: 4px solid var(--blue);
    padding: 17px 18px 15px;
    border-radius: 13px;
    box-shadow: 0 4px 14px rgba(19,34,56,.055);
}
[data-testid="stMetricLabel"] {
    font-size: .93rem;
    font-weight: 650;
    color: var(--muted);
}
[data-testid="stMetricValue"] {
    font-size: 1.62rem;
    font-weight: 760;
    color: var(--navy);
    letter-spacing: -.02em;
}
[data-testid="stMetricDelta"] {
    font-size: .88rem;
}

/* Bölüm başlıkları ve bilgi kartları */
.section-title {
    font-weight: 760;
    color: var(--navy);
    font-size: 1.27rem;
    margin: 1.1rem 0 .45rem;
    padding-bottom: .42rem;
    border-bottom: 2px solid #DCE6ED;
}
.insight {
    padding: 15px 17px;
    background: var(--surface);
    border-radius: 11px;
    border: 1px solid var(--border);
    border-left: 5px solid var(--gold);
    box-shadow: 0 3px 12px rgba(19,34,56,.045);
    margin: 9px 0;
    font-size: .98rem;
    line-height: 1.55;
}
.project-card {
    background: var(--surface);
    border: 1px solid var(--border);
    border-top: 4px solid var(--teal);
    border-radius: 13px;
    padding: 18px 20px;
    margin: 10px 0;
    box-shadow: 0 4px 14px rgba(19,34,56,.05);
    font-size: .98rem;
    line-height: 1.62;
}
.project-card h2,
.project-card h3 {
    color: var(--navy) !important;
}
.pill {
    display: inline-block;
    background: var(--soft-teal);
    color: #17615F;
    border: 1px solid #BCDAD7;
    font-weight: 700;
    border-radius: 999px;
    padding: 5px 10px;
    margin-right: 6px;
    font-size: .83rem;
}
.warn {
    background: var(--soft-gold);
    border: 1px solid #E3C66E;
    border-left: 5px solid var(--gold);
    color: #5D4A12;
    padding: 14px 16px;
    border-radius: 11px;
    font-size: .96rem;
    line-height: 1.55;
}
.small-note {
    font-size: .91rem;
    color: var(--muted);
}

/* Form alanları */
div[data-baseweb="select"] > div,
div[data-baseweb="input"] > div,
div[data-baseweb="textarea"] > div {
    background: #FFFFFF;
    border-color: #C9D5DE;
    border-radius: 9px;
    min-height: 44px;
}
div[data-baseweb="select"] input,
div[data-baseweb="input"] input,
div[data-baseweb="textarea"] textarea {
    font-size: .98rem;
    color: var(--ink);
}
.stSlider label,
.stSelectbox label,
.stMultiSelect label,
.stTextArea label,
.stFileUploader label,
.stRadio label {
    font-weight: 650;
    color: var(--ink);
    font-size: .98rem;
}

/* Butonlar */
.stButton > button,
.stDownloadButton > button {
    min-height: 43px;
    border-radius: 9px;
    font-weight: 700;
    font-size: .96rem;
    border: 1px solid var(--blue);
    transition: all .15s ease-in-out;
}
.stButton > button[kind="primary"] {
    background: var(--blue);
    color: #FFFFFF;
}
.stButton > button:hover,
.stDownloadButton > button:hover {
    border-color: var(--navy);
    box-shadow: 0 4px 12px rgba(32,99,155,.18);
    transform: translateY(-1px);
}

/* Dataframe / tablo */
[data-testid="stDataFrame"] {
    background: #FFFFFF;
    border: 1px solid var(--border);
    border-radius: 11px;
    overflow: hidden;
}
[data-testid="stDataFrame"] * {
    font-family: "Segoe UI", "Inter", Arial, sans-serif !important;
    font-size: .94rem !important;
}
[data-testid="stDataFrame"] [role="columnheader"] {
    font-weight: 750 !important;
    color: var(--navy) !important;
}

/* Grafik kapsayıcıları */
[data-testid="stPlotlyChart"] {
    background: #FFFFFF;
    border: 1px solid var(--border);
    border-radius: 13px;
    padding: 7px 8px 2px;
    box-shadow: 0 3px 12px rgba(19,34,56,.04);
}

/* Bilgilendirme kutuları */
[data-testid="stAlert"] {
    border-radius: 10px;
    font-size: .96rem;
}

/* Sekme ve ayırıcı */
hr {
    border-color: #D7E0E8;
    margin: 1.25rem 0;
}

/* Mobil/tablet */
@media (max-width: 900px) {
    html {font-size: 16px;}
    .block-container {padding-left: 1rem; padding-right: 1rem;}
    .hero {padding: 24px 22px;}
    .hero h1 {font-size: 1.85rem !important;}
}


/* ENERJISA_SIDEBAR_FIX_START */

/* Sol menünün tüm katmanlarında koyu arka planı zorla */
section[data-testid="stSidebar"],
section[data-testid="stSidebar"] > div,
[data-testid="stSidebar"],
[data-testid="stSidebar"] > div:first-child {
    background: linear-gradient(180deg, #07182A 0%, #0B1F33 58%, #12324D 100%) !important;
    color: #F8FAFC !important;
}

section[data-testid="stSidebar"] {
    border-right: 1px solid rgba(245, 158, 11, 0.38) !important;
    box-shadow: 8px 0 24px rgba(7, 24, 42, 0.12) !important;
}

/* Başlık, açıklama, etiket ve normal metinler */
section[data-testid="stSidebar"] h1,
section[data-testid="stSidebar"] h2,
section[data-testid="stSidebar"] h3,
section[data-testid="stSidebar"] h4,
section[data-testid="stSidebar"] p,
section[data-testid="stSidebar"] label,
section[data-testid="stSidebar"] small,
section[data-testid="stSidebar"] span,
section[data-testid="stSidebar"] div[data-testid="stMarkdownContainer"],
section[data-testid="stSidebar"] [data-testid="stCaptionContainer"] {
    color: #F8FAFC !important;
}

/* Açıklama/caption metinleri */
section[data-testid="stSidebar"] [data-testid="stCaptionContainer"] p,
section[data-testid="stSidebar"] .stCaptionContainer,
section[data-testid="stSidebar"] small {
    color: #CBD5E1 !important;
}

/* Radio menü satırları */
section[data-testid="stSidebar"] [role="radiogroup"] label {
    padding: 0.48rem 0.62rem !important;
    margin: 0.12rem 0 !important;
    border-radius: 10px !important;
    transition: background-color 0.18s ease, transform 0.18s ease !important;
}

section[data-testid="stSidebar"] [role="radiogroup"] label:hover {
    background: rgba(255, 255, 255, 0.09) !important;
    transform: translateX(2px);
}

section[data-testid="stSidebar"] [role="radiogroup"] label:has(input:checked) {
    background: linear-gradient(90deg, rgba(245, 158, 11, 0.30), rgba(245, 158, 11, 0.10)) !important;
    border-left: 4px solid #F59E0B !important;
}

section[data-testid="stSidebar"] [role="radiogroup"] label:has(input:checked) p,
section[data-testid="stSidebar"] [role="radiogroup"] label:has(input:checked) span {
    color: #FFF7D6 !important;
    font-weight: 750 !important;
}

/* Radio işaretleri */
section[data-testid="stSidebar"] [data-baseweb="radio"] > div:first-child {
    border-color: #F59E0B !important;
}

section[data-testid="stSidebar"] [data-baseweb="radio"] input:checked + div {
    background-color: #F59E0B !important;
}

/* Ayraç */
section[data-testid="stSidebar"] hr {
    border-color: rgba(248, 250, 252, 0.18) !important;
}

/* Metrik kartları */
section[data-testid="stSidebar"] [data-testid="stMetric"] {
    background: rgba(255, 255, 255, 0.075) !important;
    border: 1px solid rgba(255, 255, 255, 0.14) !important;
    box-shadow: none !important;
}

section[data-testid="stSidebar"] [data-testid="stMetricLabel"] *,
section[data-testid="stSidebar"] [data-testid="stMetricValue"] {
    color: #F8FAFC !important;
}

/* Expander */
section[data-testid="stSidebar"] details,
section[data-testid="stSidebar"] [data-testid="stExpander"] {
    background: rgba(255, 255, 255, 0.055) !important;
    border-color: rgba(255, 255, 255, 0.16) !important;
    border-radius: 12px !important;
}

section[data-testid="stSidebar"] details summary,
section[data-testid="stSidebar"] details summary * {
    color: #F8FAFC !important;
}

/* Form elemanlarının kutuları açık; iç yazıları koyu tut */
section[data-testid="stSidebar"] input,
section[data-testid="stSidebar"] textarea {
    background: #FFFFFF !important;
    color: #0B1F33 !important;
    border-color: #CBD5E1 !important;
}

section[data-testid="stSidebar"] input::placeholder,
section[data-testid="stSidebar"] textarea::placeholder {
    color: #64748B !important;
}

/* Select / multiselect */
section[data-testid="stSidebar"] [data-baseweb="select"] > div,
section[data-testid="stSidebar"] [data-baseweb="input"] > div {
    background: #FFFFFF !important;
    border-color: #CBD5E1 !important;
}

section[data-testid="stSidebar"] [data-baseweb="select"] input,
section[data-testid="stSidebar"] [data-baseweb="select"] span,
section[data-testid="stSidebar"] [data-baseweb="select"] div {
    color: #0B1F33 !important;
}

/* Number input butonları */
section[data-testid="stSidebar"] [data-testid="stNumberInput"] button,
section[data-testid="stSidebar"] [data-testid="stNumberInput"] button * {
    background: #E2E8F0 !important;
    color: #0B1F33 !important;
}

/* File uploader */
section[data-testid="stSidebar"] [data-testid="stFileUploader"] {
    background: rgba(255, 255, 255, 0.055) !important;
    border-radius: 12px !important;
    padding: 0.35rem !important;
}

section[data-testid="stSidebar"] [data-testid="stFileUploader"] section {
    background: rgba(255, 255, 255, 0.06) !important;
    border-color: rgba(255, 255, 255, 0.24) !important;
}

section[data-testid="stSidebar"] [data-testid="stFileUploader"] button {
    background: #F59E0B !important;
    color: #07182A !important;
    border: none !important;
    font-weight: 750 !important;
}

section[data-testid="stSidebar"] [data-testid="stFileUploader"] button * {
    color: #07182A !important;
}

/* Slider */
section[data-testid="stSidebar"] [data-baseweb="slider"] div[role="slider"] {
    background-color: #F59E0B !important;
    border-color: #F59E0B !important;
}

/* Link ve ikonlar */
section[data-testid="stSidebar"] a,
section[data-testid="stSidebar"] svg {
    color: #F8FAFC !important;
    fill: currentColor;
}

/* Sol menüyü aç/kapat düğmesi */
[data-testid="stSidebarCollapsedControl"] {
    background: #0B1F33 !important;
    color: #F8FAFC !important;
    border: 1px solid rgba(245, 158, 11, 0.45) !important;
}

[data-testid="stSidebarCollapsedControl"] svg {
    color: #F8FAFC !important;
    fill: currentColor !important;
}

/* ENERJISA_SIDEBAR_FIX_END */

</style>
""",
    unsafe_allow_html=True,
)


def safe_text(value: object, fallback: str = "Bilinmiyor") -> str:
    if pd.isna(value) or str(value).strip() == "":
        return fallback
    if isinstance(value, (float, np.floating)) and float(value).is_integer():
        return str(int(value))
    return str(value).strip()


def normalize_text(value: object) -> str:
    text = safe_text(value, "")
    text = text.replace("i̇", "i")
    return text.upper().strip()


def parse_excel_date(series: pd.Series) -> pd.Series:
    if pd.api.types.is_datetime64_any_dtype(series):
        return pd.to_datetime(series, errors="coerce")
    numeric = pd.to_numeric(series, errors="coerce")
    serial = numeric.between(20_000, 80_000, inclusive="both")
    from_serial = pd.to_datetime(
        numeric.where(serial), unit="D", origin="1899-12-30", errors="coerce"
    )
    direct = pd.to_datetime(series.where(~serial), dayfirst=True, errors="coerce")
    return from_serial.fillna(direct)


def slug(value: object) -> str:
    text = safe_text(value, "NA")
    text = unicodedata.normalize("NFKD", text).encode("ascii", "ignore").decode("ascii")
    return re.sub(r"[^A-Za-z0-9]+", "-", text).strip("-").upper() or "NA"


@st.cache_data(show_spinner=False)
def load_data(source: object) -> pd.DataFrame:
    raw = pd.read_excel(source, sheet_name=0)
    raw.columns = [str(c).strip() for c in raw.columns]

    if set(CANONICAL_COLUMNS).issubset(raw.columns):
        df = raw[CANONICAL_COLUMNS].copy()
    elif raw.shape[1] >= 24:
        df = raw.iloc[:, :24].copy()
        df.columns = CANONICAL_COLUMNS
    else:
        raise ValueError(
            "Excel yapısı tanınmadı. Dosyanın SPARKSATIR 24 sütunlu çıktısı olması gerekir."
        )

    df = df.dropna(how="all").copy()
    df["bildirim_no"] = df["bildirim_no"].apply(safe_text)
    df = df[~df["bildirim_no"].isin(["", "Bilinmiyor", "nan"])].copy()

    for col in [
        "bildirim_tarihi", "hedef_tamamlama_tarihi", "referans_tarihi",
        "istenen_baslangic", "istenen_bitis",
    ]:
        df[col] = parse_excel_date(df[col])

    for col in [
        "sorumlu_tanim", "neden_kodu", "gelis_kanali", "gidis_kanali",
        "yerlesim_yeri", "mahalle_kodu", "mahalle_adi", "sokak_numarasi",
        "sokak_adi", "sonuc_kodu", "organizasyon", "ilce",
    ]:
        df[col] = df[col].apply(safe_text)

    # Personel bilgileri analize alınmaz.
    df = df.drop(columns=["bildiren", "degistiren"], errors="ignore")

    df["ilce"] = df["ilce"].apply(normalize_text)
    df["neden_kodu_norm"] = df["neden_kodu"].apply(normalize_text)
    df["kapanma_suresi_gun"] = (
        pd.to_numeric(df["kapanma_suresi_gun"], errors="coerce")
        .fillna(0).clip(lower=0)
    )
    df["kapanis_tarihi"] = df["bildirim_tarihi"] + pd.to_timedelta(
        df["kapanma_suresi_gun"], unit="D"
    )
    df["termin_farki_gun"] = (
        df["hedef_tamamlama_tarihi"] - df["kapanis_tarihi"]
    ).dt.days
    df["termin_durumu"] = np.where(
        df["termin_farki_gun"].fillna(0) >= 0, "Zamanında", "Gecikmiş"
    )
    df["teknik_kategori"] = (
        df["neden_kodu_norm"].map(REASON_MAP).fillna("Diğer")
    )
    df["yatirim_turu"] = (
        df["teknik_kategori"].map(INVESTMENT_MAP)
        .fillna(INVESTMENT_MAP["Diğer"])
    )
    df["kritiklik"] = df["teknik_kategori"].map(CRITICALITY).fillna(0.45)
    df["ay"] = df["bildirim_tarihi"].dt.to_period("M").dt.to_timestamp()
    df["lokasyon"] = df["ilce"] + " / " + df["mahalle_adi"]
    return df.reset_index(drop=True)


def minmax(series: pd.Series) -> pd.Series:
    s = pd.to_numeric(series, errors="coerce").fillna(0).astype(float)
    lo, hi = s.min(), s.max()
    if math.isclose(float(lo), float(hi)):
        return pd.Series(0.5, index=s.index)
    return (s - lo) / (hi - lo)


def mode_or_default(series: pd.Series, fallback: str = "Bilinmiyor") -> str:
    mode = series.dropna().astype(str).mode()
    return mode.iloc[0] if len(mode) else fallback


def build_candidates(df: pd.DataFrame) -> pd.DataFrame:
    grouped = (
        df.groupby(
            ["ilce", "mahalle_kodu", "mahalle_adi", "yatirim_turu"],
            dropna=False,
        )
        .agg(
            bildirim_sayisi=("bildirim_no", "count"),
            ort_kapanma_gunu=("kapanma_suresi_gun", "mean"),
            maks_kapanma_gunu=("kapanma_suresi_gun", "max"),
            benzersiz_sokak=("sokak_adi", lambda s: int(s[s.ne("Bilinmiyor")].nunique())),
            teknik_cesitlilik=("teknik_kategori", "nunique"),
            kritiklik=("kritiklik", "mean"),
            ilk_bildirim=("bildirim_tarihi", "min"),
            son_bildirim=("bildirim_tarihi", "max"),
            baskin_neden=("teknik_kategori", mode_or_default),
            baskin_kanal=("gelis_kanali", mode_or_default),
            zamaninda_oran=("termin_durumu", lambda s: float((s == "Zamanında").mean())),
        )
        .reset_index()
    )

    latest = df["bildirim_tarihi"].max()
    grouped["son_kayit_yasi_gun"] = (latest - grouped["son_bildirim"]).dt.days.fillna(0)
    grouped["hacim_puani"] = minmax(grouped["bildirim_sayisi"])
    grouped["sure_puani"] = minmax(grouped["ort_kapanma_gunu"])
    grouped["yayilim_puani"] = minmax(grouped["benzersiz_sokak"])
    grouped["guncellik_puani"] = 1 - minmax(grouped["son_kayit_yasi_gun"])
    grouped["oncelik_puani"] = (
        100 * (
            0.35 * grouped["hacim_puani"]
            + 0.20 * grouped["sure_puani"]
            + 0.15 * grouped["yayilim_puani"]
            + 0.10 * grouped["guncellik_puani"]
            + 0.20 * grouped["kritiklik"]
        )
    ).round(1)

    grouped["risk_seviyesi"] = pd.cut(
        grouped["oncelik_puani"],
        bins=[-1, 45, 65, 80, 101],
        labels=["Düşük", "Orta", "Yüksek", "Kritik"],
    ).astype(str)

    grouped["tahmini_maliyet_tl"] = grouped.apply(
        lambda r: round(
            BASE_COSTS.get(r["yatirim_turu"], 750_000)
            * (1 + 0.10 * max(int(r["bildirim_sayisi"]) - 1, 0))
            * (1 + 0.04 * int(r["benzersiz_sokak"])),
            -3,
        ),
        axis=1,
    )
    grouped["etki_endeksi"] = (
        grouped["bildirim_sayisi"] * (0.65 + grouped["kritiklik"])
        * (1 + 0.12 * grouped["benzersiz_sokak"])
    ).round(1)
    grouped["fayda_maliyet"] = (
        grouped["etki_endeksi"] * grouped["oncelik_puani"]
        / (grouped["tahmini_maliyet_tl"] / 1_000_000)
    ).round(2)
    grouped["proje_id"] = [
        f"MRS-{slug(i)}-{slug(m)}-{n:02d}"
        for n, (i, m) in enumerate(zip(grouped["ilce"], grouped["mahalle_adi"]), 1)
    ]
    grouped["gerekce"] = grouped.apply(
        lambda r: (
            f"{r['ilce']} / {r['mahalle_adi']} bölgesinde "
            f"{int(r['bildirim_sayisi'])} kayıt, "
            f"{int(r['benzersiz_sokak'])} farklı sokak ve "
            f"{r['ort_kapanma_gunu']:.1f} gün ortalama kapanma süresi bulundu. "
            f"Baskın ihtiyaç: {r['baskin_neden']}."
        ),
        axis=1,
    )
    return grouped.sort_values(
        ["oncelik_puani", "fayda_maliyet"], ascending=False
    ).reset_index(drop=True)


def build_district_summary(df: pd.DataFrame) -> pd.DataFrame:
    return (
        df.groupby("ilce")
        .agg(
            bildirim_sayisi=("bildirim_no", "count"),
            mahalle_sayisi=("mahalle_adi", "nunique"),
            ort_kapanma_gunu=("kapanma_suresi_gun", "mean"),
            maksimum_kapanma=("kapanma_suresi_gun", "max"),
            zamaninda_oran=("termin_durumu", lambda s: float((s == "Zamanında").mean())),
            baskin_ihtiyac=("teknik_kategori", mode_or_default),
        )
        .reset_index()
        .sort_values("bildirim_sayisi", ascending=False)
    )


def classify_text(text: str) -> tuple[str, str, str]:
    normalized = normalize_text(text)
    keyword_groups = [
        ("Hat-kablo yenileme paketi", ["KABLO", "HAT", "İLETKEN", "ILETKEN", "KOPUK"]),
        ("Direk yenileme / deplase paketi", ["DİREK", "DIREK", "DEPLASE", "YIKIL", "EĞİL"]),
        ("Yeni aydınlatma tesisi", ["AYDINLATMA", "LAMBA", "ARMATÜR", "ARMATUR", "KARANLIK"]),
        ("Ek tesis ve kapasite artırımı", ["KAPASİTE", "KAPASITE", "EK TESİS", "TRAFO", "YÜK"]),
        ("Elektriksel bakım ve koruma iyileştirmesi", ["GERİLİM", "GERILIM", "SİGORTA", "KORUMA", "ARIZA"]),
        ("Dağıtım şebekesi rehabilitasyonu", ["DAĞITIM", "DAGITIM", "ŞEBEKE", "SEBEKE", "KESİNTİ"]),
    ]
    selected = "Teknik inceleme ve proje geliştirme"
    hits = 0
    for investment, keywords in keyword_groups:
        score = sum(k in normalized for k in keywords)
        if score > hits:
            hits = score
            selected = investment

    critical_words = ["KIVILCIM", "YANGIN", "DUMAN", "KOPUK", "TEHLİKE", "TEHLIKE", "YIKILDI"]
    high_words = ["KESİNTİ", "KESINTI", "ÇALIŞMIYOR", "CALISMIYOR", "ACİL", "ACIL"]
    if any(k in normalized for k in critical_words):
        urgency = "Kritik"
    elif any(k in normalized for k in high_words):
        urgency = "Yüksek"
    elif hits:
        urgency = "Orta"
    else:
        urgency = "İnceleme gerekli"

    confidence = min(95, 48 + hits * 16)
    return selected, urgency, f"%{confidence}"


def money(value: float) -> str:
    return f"{value:,.0f} ₺".replace(",", ".")


def chart_layout(fig, height=410):
    fig.update_layout(
        height=height,
        margin=dict(l=24, r=24, t=62, b=30),
        paper_bgcolor="#FFFFFF",
        plot_bgcolor="#FFFFFF",
        font=dict(
            family="Segoe UI, Inter, Helvetica Neue, Arial, sans-serif",
            size=14,
            color="#24364B",
        ),
        title=dict(
            font=dict(size=19, color="#173F5F"),
            x=0.02,
            xanchor="left",
        ),
        legend=dict(
            font=dict(size=13, color="#36495E"),
            title_font=dict(size=13, color="#173F5F"),
            bgcolor="rgba(255,255,255,0.82)",
        ),
        colorway=CHART_COLORS,
        hoverlabel=dict(
            bgcolor="#FFFFFF",
            bordercolor="#C9D5DE",
            font=dict(
                family="Segoe UI, Inter, Arial, sans-serif",
                size=13,
                color="#132238",
            ),
        ),
    )
    fig.update_xaxes(
        showgrid=False,
        linecolor="#D7E0E8",
        tickfont=dict(size=12, color="#4F6073"),
        title_font=dict(size=13, color="#36495E"),
        automargin=True,
    )
    fig.update_yaxes(
        gridcolor="#E8EEF2",
        zerolinecolor="#D7E0E8",
        tickfont=dict(size=12, color="#4F6073"),
        title_font=dict(size=13, color="#36495E"),
        automargin=True,
    )
    return fig


st.sidebar.markdown("## ⚡ Mersin Yatırım Radar")
st.sidebar.caption("SPARKSATIR verisinden yatırım projesi üreten karar destek uygulaması")

uploaded = st.sidebar.file_uploader(
    "Yeni SPARKSATIR Excel yükle",
    type=["xlsx", "xls"],
    help="Dosya yüklerseniz gömülü Mersin verisinin yerine bu dosya kullanılır.",
)

source = uploaded if uploaded is not None else DEFAULT_FILE

try:
    records = load_data(source)
except Exception as exc:
    st.error(f"Veri okunamadı: {exc}")
    st.stop()

if records.empty:
    st.error("Excel dosyasında analiz edilebilir kayıt bulunamadı.")
    st.stop()

candidates = build_candidates(records)
district_summary = build_district_summary(records)

page = st.sidebar.radio(
    "Modül",
    [
        "🏠 Mersin Kokpit",
        "🏙️ İlçe Karşılaştırma",
        "🧭 Yatırım Adayları",
        "💰 Bütçe Planlayıcı",
        "🧠 Yeni Talep Yönlendirici",
        "🗂️ Kayıt ve Veri Kalitesi",
    ],
)

st.sidebar.markdown("---")
st.sidebar.metric("Yüklenen kayıt", f"{len(records):,}".replace(",", "."))
st.sidebar.metric("İlçe", records["ilce"].nunique())
st.sidebar.metric("Üretilen yatırım adayı", len(candidates))
st.sidebar.caption(
    f"Veri dönemi: {records['bildirim_tarihi'].min():%d.%m.%Y} – "
    f"{records['bildirim_tarihi'].max():%d.%m.%Y}"
)


def hero(title: str, subtitle: str):
    st.markdown(
        f'<div class="hero"><h1>{title}</h1><p>{subtitle}</p></div>',
        unsafe_allow_html=True,
    )


if page == "🏠 Mersin Kokpit":
    hero(
        "Mersin Yatırım Radar",
        "Mersin SPARKSATIR kayıtlarını ilçe, mahalle ve teknik ihtiyaç bazında "
        "yatırım kararına dönüştüren yönetim kokpiti.",
    )

    total = len(records)
    top_district = district_summary.iloc[0]["ilce"]
    top_need = records["teknik_kategori"].value_counts().idxmax()
    avg_close = records["kapanma_suresi_gun"].mean()
    top_candidate = candidates.iloc[0]

    k1, k2, k3, k4, k5 = st.columns(5)
    k1.metric("Toplam bildirim", f"{total}")
    k2.metric("En yoğun ilçe", top_district)
    k3.metric("Baskın teknik ihtiyaç", top_need)
    k4.metric("Ort. kapanma", f"{avg_close:.1f} gün")
    k5.metric("En yüksek proje puanı", f"{top_candidate['oncelik_puani']:.1f}/100")

    left, right = st.columns([1.35, 1])
    with left:
        monthly = (
            records.groupby(["ay", "ilce"]).size()
            .reset_index(name="bildirim_sayisi")
        )
        fig = px.line(
            monthly, x="ay", y="bildirim_sayisi", color="ilce",
            markers=True, title="Aylık bildirim akışı — ilçe bazında",
            labels={"ay": "Ay", "bildirim_sayisi": "Bildirim", "ilce": "İlçe"},
        )
        st.plotly_chart(chart_layout(fig), use_container_width=True)

    with right:
        reason_counts = (
            records["teknik_kategori"].value_counts()
            .rename_axis("teknik_kategori").reset_index(name="bildirim_sayisi")
        )
        reason_counts["kumulatif"] = (
            reason_counts["bildirim_sayisi"].cumsum()
            / reason_counts["bildirim_sayisi"].sum() * 100
        )
        fig = go.Figure()
        fig.add_bar(
            x=reason_counts["teknik_kategori"],
            y=reason_counts["bildirim_sayisi"],
            name="Bildirim",
        )
        fig.add_scatter(
            x=reason_counts["teknik_kategori"],
            y=reason_counts["kumulatif"],
            name="Kümülatif %",
            yaxis="y2",
            mode="lines+markers",
        )
        fig.update_layout(
            title="Teknik ihtiyaç Pareto analizi",
            yaxis=dict(title="Bildirim"),
            yaxis2=dict(title="Kümülatif %", overlaying="y", side="right", range=[0, 105]),
            xaxis_tickangle=-32,
            legend=dict(orientation="h", y=1.12),
        )
        st.plotly_chart(chart_layout(fig), use_container_width=True)

    st.markdown('<div class="section-title">İlçe performans kartları</div>', unsafe_allow_html=True)
    district_cols = st.columns(min(3, max(1, len(district_summary))))
    for idx, row in district_summary.reset_index(drop=True).iterrows():
        with district_cols[idx % len(district_cols)]:
            st.markdown(
                f"""
                <div class="project-card">
                    <span class="pill">{row['ilce']}</span>
                    <h3 style="margin:.55rem 0 .3rem">{int(row['bildirim_sayisi'])} bildirim</h3>
                    <div>{int(row['mahalle_sayisi'])} mahalle • {row['ort_kapanma_gunu']:.1f} gün ortalama kapanma</div>
                    <div style="margin-top:.45rem"><b>Baskın ihtiyaç:</b> {row['baskin_ihtiyac']}</div>
                </div>
                """,
                unsafe_allow_html=True,
            )

    st.markdown('<div class="section-title">Otomatik yönetici bulguları</div>', unsafe_allow_html=True)
    top_reason = records["teknik_kategori"].value_counts()
    top_two_share = top_reason.head(2).sum() / total * 100
    st.markdown(
        f'<div class="insight"><b>Yoğunlaşma:</b> İlk iki teknik ihtiyaç, tüm kayıtların '
        f'%{top_two_share:.1f}’ini oluşturuyor. Toplu iş paketi yaklaşımı değerlendirilebilir.</div>',
        unsafe_allow_html=True,
    )
    st.markdown(
        f'<div class="insight"><b>Öncelikli aday:</b> {top_candidate["ilce"]} / '
        f'{top_candidate["mahalle_adi"]} için “{top_candidate["yatirim_turu"]}” '
        f'{top_candidate["oncelik_puani"]:.1f}/100 puanla ilk sırada.</div>',
        unsafe_allow_html=True,
    )


elif page == "🏙️ İlçe Karşılaştırma":
    hero(
        "İlçe Karşılaştırma Laboratuvarı",
        "Mezitli, Yenişehir ve Excel’de yer alan diğer Mersin ilçelerini aynı ölçekte karşılaştırın.",
    )

    selected = st.multiselect(
        "Karşılaştırılacak ilçeler",
        district_summary["ilce"].tolist(),
        default=district_summary["ilce"].tolist(),
    )
    if not selected:
        st.info("En az bir ilçe seçin.")
        st.stop()

    filtered = records[records["ilce"].isin(selected)]
    summary = district_summary[district_summary["ilce"].isin(selected)]

    a, b = st.columns([1.15, 1])
    with a:
        matrix = pd.crosstab(filtered["ilce"], filtered["teknik_kategori"])
        fig = px.imshow(
            matrix,
            text_auto=True,
            aspect="auto",
            title="İlçe × teknik ihtiyaç yoğunluk matrisi",
            labels=dict(x="Teknik ihtiyaç", y="İlçe", color="Bildirim"),
        )
        st.plotly_chart(chart_layout(fig), use_container_width=True)

    with b:
        fig = px.scatter(
            summary,
            x="bildirim_sayisi",
            y="ort_kapanma_gunu",
            size="mahalle_sayisi",
            color="ilce",
            text="ilce",
            title="Hacim–süre karşılaştırması",
            labels={
                "bildirim_sayisi": "Bildirim sayısı",
                "ort_kapanma_gunu": "Ortalama kapanma (gün)",
                "mahalle_sayisi": "Mahalle sayısı",
            },
        )
        fig.update_traces(textposition="top center")
        st.plotly_chart(chart_layout(fig), use_container_width=True)

    st.markdown('<div class="section-title">İlçe bazlı ayrıntılı tablo</div>', unsafe_allow_html=True)
    show = summary.copy()
    show["zamaninda_oran"] = (show["zamaninda_oran"] * 100).round(1).astype(str) + "%"
    show["ort_kapanma_gunu"] = show["ort_kapanma_gunu"].round(1)
    show.columns = [
        "İlçe", "Bildirim", "Mahalle", "Ort. kapanma (gün)",
        "Maks. kapanma", "Zamanında oranı", "Baskın ihtiyaç",
    ]
    st.dataframe(show, use_container_width=True, hide_index=True)

    channel_matrix = pd.crosstab(filtered["gelis_kanali"], filtered["ilce"])
    fig = px.bar(
        channel_matrix.reset_index(),
        x="gelis_kanali",
        y=selected,
        barmode="group",
        title="İlçelere göre başvuru kanalı profili",
        labels={"value": "Bildirim", "gelis_kanali": "Geliş kanalı", "variable": "İlçe"},
    )
    st.plotly_chart(chart_layout(fig, 430), use_container_width=True)


elif page == "🧭 Yatırım Adayları":
    hero(
        "Mersin Yatırım Adayı Üretici",
        "Kayıtları yalnızca listelemek yerine aynı mahalle ve teknik ihtiyaçtaki bildirimleri proje paketine dönüştürür.",
    )

    f1, f2, f3 = st.columns(3)
    district_filter = f1.multiselect(
        "İlçe", sorted(candidates["ilce"].unique()),
        default=sorted(candidates["ilce"].unique()),
    )
    investment_filter = f2.multiselect(
        "Yatırım türü", sorted(candidates["yatirim_turu"].unique()),
        default=sorted(candidates["yatirim_turu"].unique()),
    )
    min_score = f3.slider("Minimum öncelik puanı", 0, 100, 45)

    view = candidates[
        candidates["ilce"].isin(district_filter)
        & candidates["yatirim_turu"].isin(investment_filter)
        & (candidates["oncelik_puani"] >= min_score)
    ].copy()

    if view.empty:
        st.warning("Filtrelere uyan yatırım adayı bulunamadı.")
        st.stop()

    fig = px.scatter(
        view,
        x="tahmini_maliyet_tl",
        y="oncelik_puani",
        size="bildirim_sayisi",
        color="yatirim_turu",
        hover_name="proje_id",
        hover_data=["ilce", "mahalle_adi", "bildirim_sayisi", "fayda_maliyet"],
        title="Yatırım adayları: maliyet–öncelik matrisi",
        labels={
            "tahmini_maliyet_tl": "Tahmini maliyet (₺)",
            "oncelik_puani": "Öncelik puanı",
            "yatirim_turu": "Yatırım türü",
        },
    )
    fig.update_xaxes(tickformat=",.0f")
    st.plotly_chart(chart_layout(fig, 470), use_container_width=True)

    table = view[
        [
            "proje_id", "ilce", "mahalle_adi", "yatirim_turu",
            "bildirim_sayisi", "benzersiz_sokak", "ort_kapanma_gunu",
            "oncelik_puani", "risk_seviyesi", "tahmini_maliyet_tl",
            "fayda_maliyet",
        ]
    ].copy()
    table["ort_kapanma_gunu"] = table["ort_kapanma_gunu"].round(1)
    table["tahmini_maliyet_tl"] = table["tahmini_maliyet_tl"].map(money)
    table.columns = [
        "Proje ID", "İlçe", "Mahalle", "Önerilen yatırım",
        "Kayıt", "Sokak", "Ort. kapanma", "Puan", "Risk",
        "Tahmini maliyet", "Fayda/maliyet",
    ]
    st.dataframe(table, use_container_width=True, hide_index=True, height=430)

    selected_id = st.selectbox("Proje dosyası oluştur", view["proje_id"].tolist())
    project = view[view["proje_id"] == selected_id].iloc[0]
    st.markdown(
        f"""
        <div class="project-card">
            <span class="pill">{project['risk_seviyesi']} öncelik</span>
            <span class="pill">{project['oncelik_puani']:.1f}/100</span>
            <h2 style="margin:.65rem 0 .3rem">{project['proje_id']} — {project['yatirim_turu']}</h2>
            <b>Lokasyon:</b> {project['ilce']} / {project['mahalle_adi']}<br>
            <b>Veriye dayalı gerekçe:</b> {project['gerekce']}<br><br>
            <b>Önerilen çalışma:</b> {ACTION_TEXT.get(project['yatirim_turu'], ACTION_TEXT['Teknik inceleme ve proje geliştirme'])}<br>
            <b>Tahmini bütçe:</b> {money(project['tahmini_maliyet_tl'])}<br>
            <b>Fayda/maliyet endeksi:</b> {project['fayda_maliyet']:.2f}
        </div>
        """,
        unsafe_allow_html=True,
    )

    st.download_button(
        "Yatırım adaylarını CSV indir",
        data=view.to_csv(index=False).encode("utf-8-sig"),
        file_name="mersin_yatirim_adaylari.csv",
        mime="text/csv",
    )


elif page == "💰 Bütçe Planlayıcı":
    hero(
        "Mersin Bütçe Portföyü",
        "Belirlediğiniz bütçeyle hangi yatırım paketlerinin seçilebileceğini otomatik hesaplar.",
    )

    total_cost = float(candidates["tahmini_maliyet_tl"].sum())
    max_budget = max(5_000_000, int(math.ceil(total_cost / 5_000_000) * 5_000_000))
    budget = st.slider(
        "Toplam kullanılabilir bütçe (₺)",
        min_value=1_000_000,
        max_value=max_budget,
        value=min(15_000_000, max_budget),
        step=500_000,
    )
    objective = st.radio(
        "Portföy seçme yaklaşımı",
        ["Fayda / maliyet dengesi", "En yüksek öncelik puanı", "İlçeler arasında denge"],
        horizontal=True,
    )

    pool = candidates.copy()
    if objective == "Fayda / maliyet dengesi":
        pool = pool.sort_values(["fayda_maliyet", "oncelik_puani"], ascending=False)
    elif objective == "En yüksek öncelik puanı":
        pool = pool.sort_values(["oncelik_puani", "fayda_maliyet"], ascending=False)
    else:
        pool = pool.sort_values(["oncelik_puani"], ascending=False)
        district_order = pool["ilce"].drop_duplicates().tolist()
        balanced_rows = []
        remaining = pool.copy()
        while not remaining.empty:
            added = False
            for district in district_order:
                item = remaining[remaining["ilce"] == district].head(1)
                if not item.empty:
                    balanced_rows.append(item.iloc[0])
                    remaining = remaining.drop(item.index)
                    added = True
            if not added:
                break
        pool = pd.DataFrame(balanced_rows)

    selected_rows = []
    spent = 0.0
    for _, row in pool.iterrows():
        cost = float(row["tahmini_maliyet_tl"])
        if spent + cost <= budget:
            selected_rows.append(row)
            spent += cost

    portfolio = pd.DataFrame(selected_rows)
    p1, p2, p3, p4 = st.columns(4)
    p1.metric("Seçilen proje", len(portfolio))
    p2.metric("Kullanılan bütçe", money(spent))
    p3.metric("Kalan bütçe", money(budget - spent))
    p4.metric(
        "Kapsanan kayıt",
        int(portfolio["bildirim_sayisi"].sum()) if not portfolio.empty else 0,
    )

    if portfolio.empty:
        st.warning("Bütçe hiçbir proje için yeterli değil.")
        st.stop()

    left, right = st.columns([1, 1.15])
    with left:
        spend = portfolio.groupby("yatirim_turu")["tahmini_maliyet_tl"].sum().reset_index()
        fig = px.pie(
            spend, names="yatirim_turu", values="tahmini_maliyet_tl",
            hole=.55, title="Bütçenin yatırım türlerine dağılımı",
        )
        st.plotly_chart(chart_layout(fig, 430), use_container_width=True)

    with right:
        fig = px.bar(
            portfolio.sort_values("oncelik_puani"),
            x="oncelik_puani", y="proje_id", orientation="h",
            color="ilce", title="Seçilen projelerin öncelik puanları",
            labels={"oncelik_puani": "Öncelik puanı", "proje_id": "Proje"},
        )
        st.plotly_chart(chart_layout(fig, 430), use_container_width=True)

    portfolio_table = portfolio[
        ["proje_id", "ilce", "mahalle_adi", "yatirim_turu",
         "oncelik_puani", "tahmini_maliyet_tl", "bildirim_sayisi"]
    ].copy()
    portfolio_table["tahmini_maliyet_tl"] = portfolio_table["tahmini_maliyet_tl"].map(money)
    portfolio_table.columns = [
        "Proje ID", "İlçe", "Mahalle", "Yatırım",
        "Puan", "Maliyet", "Kapsanan kayıt",
    ]
    st.dataframe(portfolio_table, use_container_width=True, hide_index=True)

    st.markdown(
        '<div class="warn"><b>Not:</b> Excel dosyasında gerçek yatırım maliyeti bulunmadığı '
        'için tutarlar prototip varsayımlarıdır. Kurumsal sürümde keşif/metraj ve SAP yatırım '
        'verileriyle değiştirilmelidir.</div>',
        unsafe_allow_html=True,
    )


elif page == "🧠 Yeni Talep Yönlendirici":
    hero(
        "Yeni Talep Yönlendirici",
        "Yeni gelen açıklamayı yatırım sınıfına yönlendirir ve mevcut Mersin kayıtlarıyla ilişkilendirir.",
    )

    c1, c2 = st.columns(2)
    district = c1.selectbox("İlçe", sorted(records["ilce"].unique()))
    neighborhood_options = sorted(
        records.loc[records["ilce"] == district, "mahalle_adi"].unique()
    )
    neighborhood = c2.selectbox("Mahalle", neighborhood_options)
    text = st.text_area(
        "Talep / bildirim açıklaması",
        height=150,
        placeholder="Örnek: Sokaktaki direk eğildi ve kablo yola çok yaklaştı, acil kontrol gerekiyor.",
    )

    if st.button("Talebi analiz et", type="primary"):
        if not text.strip():
            st.warning("Bir açıklama yazın.")
        else:
            investment, urgency, confidence = classify_text(text)
            local = candidates[
                (candidates["ilce"] == district)
                & (candidates["mahalle_adi"] == neighborhood)
            ]
            matching = local[local["yatirim_turu"] == investment]
            reference = matching.iloc[0] if not matching.empty else (
                local.iloc[0] if not local.empty else None
            )

            r1, r2, r3 = st.columns(3)
            r1.metric("Önerilen yatırım sınıfı", investment)
            r2.metric("Teknik aciliyet", urgency)
            r3.metric("Kural güveni", confidence)

            if reference is not None:
                st.markdown(
                    f"""
                    <div class="project-card">
                        <h3 style="margin-top:0">Mevcut kayıtlarla eşleşme</h3>
                        <b>Lokasyon:</b> {district} / {neighborhood}<br>
                        <b>Mevcut aday:</b> {reference['proje_id']}<br>
                        <b>Mahalle öncelik puanı:</b> {reference['oncelik_puani']:.1f}/100<br>
                        <b>Mevcut benzer kayıt:</b> {int(reference['bildirim_sayisi'])}<br><br>
                        <b>Önerilen aksiyon:</b> {ACTION_TEXT.get(investment, ACTION_TEXT['Teknik inceleme ve proje geliştirme'])}
                    </div>
                    """,
                    unsafe_allow_html=True,
                )
            else:
                st.info(
                    "Bu mahallede mevcut yatırım adayı bulunamadı. Yeni kayıt saha inceleme "
                    "havuzuna alınmalıdır."
                )

            st.caption(
                "Bu bölüm gerçek üretken yapay zekâ servisi değil; anahtar kelime ve mevcut "
                "veri eşleştirmesi kullanan açıklanabilir prototiptir."
            )


else:
    hero(
        "Kayıt ve Veri Kalitesi",
        "Yüklenen SPARKSATIR dosyasını filtreleyin, veri sorunlarını görün ve analiz kaydını dışa aktarın.",
    )

    q1, q2, q3 = st.columns(3)
    district_filter = q1.multiselect(
        "İlçe", sorted(records["ilce"].unique()),
        default=sorted(records["ilce"].unique()),
    )
    reason_filter = q2.multiselect(
        "Teknik kategori", sorted(records["teknik_kategori"].unique()),
        default=sorted(records["teknik_kategori"].unique()),
    )
    channel_filter = q3.multiselect(
        "Geliş kanalı", sorted(records["gelis_kanali"].unique()),
        default=sorted(records["gelis_kanali"].unique()),
    )

    filtered = records[
        records["ilce"].isin(district_filter)
        & records["teknik_kategori"].isin(reason_filter)
        & records["gelis_kanali"].isin(channel_filter)
    ].copy()

    duplicate_count = int(records["bildirim_no"].duplicated().sum())
    missing_neighborhood = int(records["mahalle_adi"].eq("Bilinmiyor").sum())
    missing_street = int(records["sokak_adi"].eq("Bilinmiyor").sum())
    invalid_dates = int(records["bildirim_tarihi"].isna().sum())

    d1, d2, d3, d4 = st.columns(4)
    d1.metric("Mükerrer bildirim no", duplicate_count)
    d2.metric("Mahalle eksik", missing_neighborhood)
    d3.metric("Sokak eksik", missing_street)
    d4.metric("Tarih okunamadı", invalid_dates)

    missing = pd.DataFrame(
        {
            "Alan": ["Mahalle", "Sokak", "Bildirim tarihi", "Hedef tarih"],
            "Eksik kayıt": [
                missing_neighborhood,
                missing_street,
                invalid_dates,
                int(records["hedef_tamamlama_tarihi"].isna().sum()),
            ],
        }
    )
    fig = px.bar(
        missing, x="Alan", y="Eksik kayıt",
        title="Veri kalitesi açıkları",
        labels={"Eksik kayıt": "Kayıt sayısı"},
    )
    st.plotly_chart(chart_layout(fig, 360), use_container_width=True)

    display_cols = [
        "bildirim_no", "bildirim_tarihi", "ilce", "mahalle_adi",
        "sokak_adi", "gelis_kanali", "neden_kodu",
        "teknik_kategori", "kapanma_suresi_gun", "termin_durumu",
    ]
    shown = filtered[display_cols].copy()
    shown.columns = [
        "Bildirim no", "Bildirim tarihi", "İlçe", "Mahalle",
        "Sokak", "Geliş kanalı", "Neden kodu",
        "Teknik kategori", "Kapanma günü", "Termin durumu",
    ]
    st.dataframe(shown, use_container_width=True, hide_index=True, height=520)

    st.download_button(
        "Filtrelenmiş kayıtları CSV indir",
        data=shown.to_csv(index=False).encode("utf-8-sig"),
        file_name="mersin_filtrelenmis_kayitlar.csv",
        mime="text/csv",
    )
