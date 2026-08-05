from __future__ import annotations

from pathlib import Path
import shutil
import sys


START_MARKER = "/* ENERJISA_SIDEBAR_FIX_START */"
END_MARKER = "/* ENERJISA_SIDEBAR_FIX_END */"

SIDEBAR_CSS = r"""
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
"""


def locate_app_file() -> Path:
    if len(sys.argv) > 1:
        supplied = Path(sys.argv[1]).expanduser().resolve()
        if not supplied.exists():
            raise FileNotFoundError(f"Belirtilen dosya bulunamadı: {supplied}")
        return supplied

    cwd = Path.cwd()
    direct_candidates = [cwd / "app.py", cwd / "streamlit_app.py"]
    for candidate in direct_candidates:
        if candidate.exists():
            return candidate

    recursive = []
    for name in ("app.py", "streamlit_app.py"):
        recursive.extend(cwd.rglob(name))

    recursive = [
        p for p in recursive
        if ".venv" not in p.parts and "venv" not in p.parts
    ]

    if len(recursive) == 1:
        return recursive[0]

    if not recursive:
        raise FileNotFoundError(
            "app.py veya streamlit_app.py bulunamadı. "
            "Bu dosyayı web sitesi proje klasörünün içine koyup yeniden çalıştırın."
        )

    choices = "\n".join(f"  - {p}" for p in recursive)
    raise RuntimeError(
        "Birden fazla uygulama dosyası bulundu. Komut satırında hedefi belirtin:\n"
        "python Enerjisa_SPARK_Sol_Menu_Duzeltme.py app.py\n\n"
        f"Bulunan dosyalar:\n{choices}"
    )


def remove_previous_fix(text: str) -> str:
    start = text.find(START_MARKER)
    end = text.find(END_MARKER)
    if start != -1 and end != -1 and end > start:
        end += len(END_MARKER)
        return text[:start] + text[end:]
    return text


def apply_fix(app_path: Path) -> Path:
    original = app_path.read_text(encoding="utf-8")
    updated = remove_previous_fix(original)

    old_rules = """[data-testid="stSidebar"] {background:#0B1F33;}
[data-testid="stSidebar"] * {color:#F8FAFC;}
[data-testid="stSidebar"] .stRadio label {font-size:.98rem;}"""

    if old_rules in updated:
        updated = updated.replace(old_rules, SIDEBAR_CSS.strip(), 1)
    else:
        style_close = updated.find("</style>")
        if style_close == -1:
            raise RuntimeError(
                "app.py içinde </style> etiketi bulunamadı. "
                "CSS bloğunun bulunduğu sürümü kullanın veya dosya yolunu kontrol edin."
            )
        updated = updated[:style_close] + "\n" + SIDEBAR_CSS + "\n" + updated[style_close:]

    backup = app_path.with_name(f"{app_path.stem}_sol_menu_oncesi_yedek{app_path.suffix}")
    if not backup.exists():
        shutil.copy2(app_path, backup)

    app_path.write_text(updated, encoding="utf-8")
    return backup


def main() -> None:
    try:
        app_path = locate_app_file()
        backup = apply_fix(app_path)
    except Exception as exc:
        print("\nHATA:", exc)
        input("\nKapatmak için Enter'a basın...")
        raise SystemExit(1)

    print("\nSol menü görünümü başarıyla güncellendi.")
    print(f"Güncellenen dosya : {app_path}")
    print(f"Yedek dosya       : {backup}")
    print("\nUygulamayı yeniden başlatın:")
    print(f"python -m streamlit run \"{app_path}\"")
    input("\nKapatmak için Enter'a basın...")


if __name__ == "__main__":
    main()
