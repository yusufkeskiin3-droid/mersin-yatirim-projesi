
from __future__ import annotations

from pathlib import Path
import shutil
import sys

CONST_START = "# PROJE_KROKISI_SABITLERI_START"
CONST_END = "# PROJE_KROKISI_SABITLERI_END"
FUNC_START = "# PROJE_KROKISI_FONKSIYONLARI_START"
FUNC_END = "# PROJE_KROKISI_FONKSIYONLARI_END"
PAGE_START = "# PROJE_KROKISI_SAYFASI_START"
PAGE_END = "# PROJE_KROKISI_SAYFASI_END"

CONSTANTS = '# PROJE_KROKISI_SABITLERI_START\nDISTRICT_CENTERS = {\n    "AKDENİZ": (36.8000, 34.6330),\n    "MEZİTLİ": (36.7600, 34.5400),\n    "YENİŞEHİR": (36.7900, 34.5900),\n    "TOROSLAR": (36.8700, 34.5900),\n    "ERDEMLİ": (36.6050, 34.3100),\n    "TARSUS": (36.9200, 34.8950),\n    "SİLİFKE": (36.3770, 33.9340),\n    "ANAMUR": (36.0750, 32.8360),\n    "BOZYAZI": (36.1040, 32.9730),\n    "AYDINCIK": (36.1430, 33.3200),\n    "GÜLNAR": (36.3400, 33.4000),\n    "MUT": (36.6450, 33.4380),\n    "ÇAMLIYAYLA": (37.1700, 34.6060),\n}\n\nSKETCH_POINT_PREFIX = {\n    "Direk yenileme / deplase paketi": "D",\n    "Yeni aydınlatma tesisi": "A",\n    "Hat-kablo yenileme paketi": "H",\n    "Ek tesis ve kapasite artırımı": "T",\n    "Elektriksel bakım ve koruma iyileştirmesi": "K",\n    "Dağıtım şebekesi rehabilitasyonu": "Ş",\n    "Saha etüt ve keşif programı": "E",\n    "Genel yapım ve iyileştirme paketi": "Y",\n    "TEDAŞ koordinasyon ve uygunluk çalışması": "U",\n    "Teknik inceleme ve proje geliştirme": "N",\n}\n# PROJE_KROKISI_SABITLERI_END'
FUNCTIONS = '# PROJE_KROKISI_FONKSIYONLARI_START\ndef representative_project_location(district: str, neighborhood: str) -> tuple[float, float]:\n    # İlçe merkezinden deterministik ve küçük bir mahalle ofseti üretir.\n    base_lat, base_lon = DISTRICT_CENTERS.get(\n        normalize_text(district),\n        (36.8000, 34.5900),\n    )\n    token = f"{normalize_text(district)}|{normalize_text(neighborhood)}"\n    seed = sum((idx + 1) * ord(char) for idx, char in enumerate(token))\n    lat_offset = ((seed % 19) - 9) * 0.00115\n    lon_offset = (((seed // 19) % 19) - 9) * 0.00135\n    return base_lat + lat_offset, base_lon + lon_offset\n\n\ndef build_project_sketch(project: pd.Series, detail_level: int = 2) -> tuple[go.Figure, pd.DataFrame]:\n    # Seçili yatırım adayı için temsili proje bölgesi krokisi oluşturur.\n    district = safe_text(project.get("ilce"))\n    neighborhood = safe_text(project.get("mahalle_adi"))\n    investment_type = safe_text(project.get("yatirim_turu"))\n    project_id = safe_text(project.get("proje_id"))\n\n    center_lat, center_lon = representative_project_location(district, neighborhood)\n    token = f"{project_id}|{investment_type}"\n    seed = sum((idx + 3) * ord(char) for idx, char in enumerate(token))\n\n    angle_sign = -1 if seed % 2 else 1\n    lat_step = 0.00105 + (seed % 4) * 0.00010\n    lon_step = angle_sign * (0.00120 + ((seed // 7) % 4) * 0.00012)\n    point_count = {1: 4, 2: 5, 3: 7}.get(int(detail_level), 5)\n\n    route_lats = []\n    route_lons = []\n    for idx in range(point_count):\n        centered = idx - (point_count - 1) / 2\n        curve = ((idx % 2) - 0.5) * 0.00045\n        route_lats.append(center_lat + centered * lat_step + curve)\n        route_lons.append(center_lon + centered * lon_step - curve * angle_sign)\n\n    boundary_scale = 0.0030 + 0.00045 * int(detail_level)\n    boundary_lats = [\n        center_lat - boundary_scale,\n        center_lat - boundary_scale * 0.58,\n        center_lat + boundary_scale * 0.68,\n        center_lat + boundary_scale,\n        center_lat + boundary_scale * 0.20,\n        center_lat - boundary_scale,\n    ]\n    boundary_lons = [\n        center_lon - boundary_scale * 1.05,\n        center_lon + boundary_scale,\n        center_lon + boundary_scale * 1.12,\n        center_lon - boundary_scale * 0.12,\n        center_lon - boundary_scale * 1.18,\n        center_lon - boundary_scale * 1.05,\n    ]\n\n    prefix = SKETCH_POINT_PREFIX.get(investment_type, "N")\n    point_labels = [f"{prefix}{idx + 1}" for idx in range(point_count)]\n\n    fig = go.Figure()\n    fig.add_trace(\n        go.Scattermapbox(\n            lat=boundary_lats,\n            lon=boundary_lons,\n            mode="lines",\n            fill="toself",\n            fillcolor="rgba(245, 158, 11, 0.20)",\n            line=dict(color="#F59E0B", width=3),\n            name="Temsili proje sınırı",\n            hovertemplate="Temsili proje çalışma alanı<extra></extra>",\n        )\n    )\n    fig.add_trace(\n        go.Scattermapbox(\n            lat=route_lats,\n            lon=route_lons,\n            mode="lines+markers+text",\n            text=point_labels,\n            textposition="top center",\n            marker=dict(size=13, color="#0E7490"),\n            line=dict(color="#0B1F33", width=5),\n            name="Uygulama güzergâhı",\n            customdata=point_labels,\n            hovertemplate="<b>%{customdata}</b><br>Planlanan uygulama noktası<extra></extra>",\n        )\n    )\n    fig.add_trace(\n        go.Scattermapbox(\n            lat=[center_lat],\n            lon=[center_lon],\n            mode="markers+text",\n            text=["Proje merkezi"],\n            textposition="bottom center",\n            marker=dict(size=22, color="#F59E0B"),\n            name="Proje merkezi",\n            hovertemplate=(\n                f"<b>{project_id}</b><br>{district} / {neighborhood}"\n                "<br>Temsili proje merkezi<extra></extra>"\n            ),\n        )\n    )\n    fig.update_layout(\n        mapbox=dict(\n            style="open-street-map",\n            center=dict(lat=center_lat, lon=center_lon),\n            zoom=14.2,\n        ),\n        height=630,\n        margin=dict(l=0, r=0, t=15, b=0),\n        legend=dict(\n            orientation="h",\n            yanchor="bottom",\n            y=1.01,\n            xanchor="left",\n            x=0,\n            bgcolor="rgba(255,255,255,0.86)",\n        ),\n        paper_bgcolor="rgba(0,0,0,0)",\n        font=dict(family="Arial", color="#0B1F33"),\n    )\n\n    sketch_table = pd.DataFrame(\n        {\n            "Nokta": point_labels,\n            "İşlev": ["Planlanan uygulama noktası"] * point_count,\n            "Enlem (temsili)": [round(v, 6) for v in route_lats],\n            "Boylam (temsili)": [round(v, 6) for v in route_lons],\n        }\n    )\n    return fig, sketch_table\n\n\ndef project_sketch_summary(project: pd.Series) -> list[str]:\n    investment_type = safe_text(project.get("yatirim_turu"))\n    common = [\n        "Proje sınırı, seçili mahalle çevresinde temsili olarak çizilir.",\n        "Güzergâh ve uygulama noktaları proje türüne göre işaretlenir.",\n        "Gerçek uygulamadan önce saha keşfi ve GIS doğrulaması gerekir.",\n    ]\n    specific = {\n        "Direk yenileme / deplase paketi":\n            "Noktalar yenilenecek veya deplase edilecek direkleri temsil eder.",\n        "Yeni aydınlatma tesisi":\n            "Noktalar önerilen aydınlatma direği ve armatür konumlarını temsil eder.",\n        "Hat-kablo yenileme paketi":\n            "Çizgi, yenilenmesi önerilen hat veya kablo güzergâhını temsil eder.",\n        "Ek tesis ve kapasite artırımı":\n            "Noktalar trafo, bağlantı veya kapasite artırımı için olası tesis alanlarını temsil eder.",\n        "Elektriksel bakım ve koruma iyileştirmesi":\n            "Noktalar koruma ve bakım kontrolü yapılacak şebeke düğümlerini temsil eder.",\n        "Dağıtım şebekesi rehabilitasyonu":\n            "Çizim, bütünleşik şebeke rehabilitasyonu için çalışma koridorunu temsil eder.",\n        "Saha etüt ve keşif programı":\n            "Noktalar saha ekibinin ziyaret ederek veri toplayacağı kontrol duraklarını temsil eder.",\n    }\n    return [specific.get(investment_type, "Noktalar proje kapsamında incelenecek alanları temsil eder.")] + common\n# PROJE_KROKISI_FONKSIYONLARI_END'
PAGE_CODE = '# PROJE_KROKISI_SAYFASI_START\nelif page == "🗺️ Proje Bölgesi Krokisi":\n    hero(\n        "Proje Bölgesi Krokisi",\n        "Seçilen yatırım adayının temsili çalışma alanını, güzergâhını ve uygulama noktalarını harita üzerinde gösterir.",\n    )\n\n    st.markdown(\n        \'<div class="warn"><b>Önemli:</b> Excel verisinde gerçek GIS koordinatı bulunmadığı için \'\n        \'bu ekran mahalle ve ilçe bilgisine göre üretilen temsili bir krokidir. \'\n        \'Nihai proje çizimi değildir.</div>\',\n        unsafe_allow_html=True,\n    )\n\n    selector_col, detail_col = st.columns([2.2, 1])\n    project_options = candidates["proje_id"].astype(str).tolist()\n    selected_project_id = selector_col.selectbox(\n        "Krokisi gösterilecek proje",\n        project_options,\n        help="Yatırım Adayları modülünde üretilen projelerden birini seçin.",\n    )\n    detail_level = detail_col.select_slider(\n        "Kroki detay seviyesi",\n        options=[1, 2, 3],\n        value=2,\n        format_func=lambda value: {\n            1: "Sade",\n            2: "Standart",\n            3: "Detaylı",\n        }[value],\n    )\n\n    project = candidates[candidates["proje_id"].astype(str) == selected_project_id].iloc[0]\n    sketch_fig, sketch_table = build_project_sketch(project, detail_level)\n\n    m1, m2, m3, m4 = st.columns(4)\n    m1.metric("Proje", safe_text(project["proje_id"]))\n    m2.metric("Öncelik puanı", f"{float(project[\'oncelik_puani\']):.1f}/100")\n    m3.metric("Bildirim", int(project["bildirim_sayisi"]))\n    m4.metric("Tahmini maliyet", money(float(project["tahmini_maliyet_tl"])))\n\n    map_col, info_col = st.columns([2.15, 1])\n    with map_col:\n        st.plotly_chart(sketch_fig, use_container_width=True)\n\n    with info_col:\n        card_html = (\n            \'<div class="project-card">\'\n            f\'<span class="pill">{safe_text(project["risk_seviyesi"])} öncelik</span>\'\n            f\'<h3 style="margin:.65rem 0 .35rem">{safe_text(project["ilce"])} / {safe_text(project["mahalle_adi"])}</h3>\'\n            f\'<div><b>Yatırım türü:</b><br>{safe_text(project["yatirim_turu"])}</div>\'\n            f\'<div style="margin-top:.55rem"><b>Proje gerekçesi:</b><br>{safe_text(project["gerekce"])}</div>\'\n            \'<div style="margin-top:.55rem"><b>Önerilen çalışma:</b><br>\'\n            f\'{ACTION_TEXT.get(safe_text(project["yatirim_turu"]), ACTION_TEXT["Teknik inceleme ve proje geliştirme"])}\'\n            \'</div></div>\'\n        )\n        st.markdown(card_html, unsafe_allow_html=True)\n\n        st.markdown(\'<div class="section-title">Kroki nasıl okunur?</div>\', unsafe_allow_html=True)\n        for item in project_sketch_summary(project):\n            st.markdown(\n                f\'<div class="insight">{item}</div>\',\n                unsafe_allow_html=True,\n            )\n\n    st.markdown(\'<div class="section-title">Temsili uygulama noktaları</div>\', unsafe_allow_html=True)\n    st.dataframe(sketch_table, use_container_width=True, hide_index=True)\n\n    html_export = sketch_fig.to_html(\n        full_html=True,\n        include_plotlyjs="cdn",\n        config={"displaylogo": False, "responsive": True},\n    )\n    st.download_button(\n        "🗺️ Krokili haritayı HTML indir",\n        data=html_export.encode("utf-8"),\n        file_name=f"{slug(selected_project_id)}_proje_krokisi.html",\n        mime="text/html",\n    )\n    st.caption(\n        "Harita altlığı internet bağlantısı gerektirir. Kurumsal sürümde bu alan gerçek GIS koordinatları, "\n        "parsel/sokak katmanları ve saha keşif verileriyle beslenmelidir."\n    )\n# PROJE_KROKISI_SAYFASI_END'
README_SECTION = '## 7. Proje Bölgesi Krokisi\n\n- Yatırım adaylarından bir proje seçilir.\n- İlçe ve mahalle bilgisine göre temsili proje merkezi üretilir.\n- Proje sınırı, uygulama güzergâhı ve çalışma noktaları harita üzerinde gösterilir.\n- Kroki etkileşimli HTML olarak dışa aktarılabilir.\n\n> SPARKSATIR dosyasında gerçek koordinat olmadığı için bu modül temsili çizim üretir.\n> Kurumsal kullanımda GIS, saha keşfi ve gerçek proje koordinatlarıyla değiştirilmelidir.'


def remove_marked_block(text: str, start_marker: str, end_marker: str) -> str:
    start = text.find(start_marker)
    end = text.find(end_marker)
    if start != -1 and end != -1 and end > start:
        end += len(end_marker)
        return text[:start] + text[end:]
    return text


def locate_app_file() -> Path:
    if len(sys.argv) > 1:
        supplied = Path(sys.argv[1]).expanduser().resolve()
        if not supplied.exists():
            raise FileNotFoundError(f"Belirtilen dosya bulunamadı: {supplied}")
        return supplied

    cwd = Path.cwd()
    for name in ("app.py", "streamlit_app.py"):
        candidate = cwd / name
        if candidate.exists():
            return candidate

    candidates = []
    for name in ("app.py", "streamlit_app.py"):
        candidates.extend(cwd.rglob(name))
    candidates = [
        p for p in candidates
        if ".venv" not in p.parts and "venv" not in p.parts
    ]

    if len(candidates) == 1:
        return candidates[0]
    if not candidates:
        raise FileNotFoundError(
            "app.py veya streamlit_app.py bulunamadı. Güncelleme dosyalarını web sitesi klasörüne taşıyın."
        )

    choices = "\n".join(f"  - {p}" for p in candidates)
    raise RuntimeError(
        "Birden fazla uygulama dosyası bulundu. Hedef dosyayı komutta belirtin:\n"
        "python Proje_Krokisi_Modulu_Ekle.py app.py\n\n"
        f"Bulunan dosyalar:\n{choices}"
    )


def patch_app(app_path: Path) -> Path:
    text = app_path.read_text(encoding="utf-8")

    for start, end in (
        (CONST_START, CONST_END),
        (FUNC_START, FUNC_END),
        (PAGE_START, PAGE_END),
    ):
        text = remove_marked_block(text, start, end)

    constants_anchor = '\nst.markdown(\n    """\n<style>'
    if constants_anchor not in text:
        constants_anchor = "\nst.markdown(\n"
    if constants_anchor not in text:
        raise RuntimeError("Sabitlerin ekleneceği st.markdown bölümü bulunamadı.")
    text = text.replace(
        constants_anchor,
        "\n" + CONSTANTS.strip() + "\n\n" + constants_anchor.lstrip("\n"),
        1,
    )

    functions_anchor = '\nst.sidebar.markdown("## ⚡ Mersin Yatırım Radar")'
    if functions_anchor not in text:
        raise RuntimeError(
            'Beklenen sidebar başlangıcı bulunamadı: st.sidebar.markdown("## ⚡ Mersin Yatırım Radar")'
        )
    text = text.replace(
        functions_anchor,
        "\n\n" + FUNCTIONS.strip() + "\n\n" + functions_anchor.lstrip("\n"),
        1,
    )

    menu_anchor = '        "🧭 Yatırım Adayları",\n'
    menu_item = '        "🗺️ Proje Bölgesi Krokisi",\n'
    if menu_item not in text:
        if menu_anchor not in text:
            raise RuntimeError("Yatırım Adayları menü satırı bulunamadı.")
        text = text.replace(menu_anchor, menu_anchor + menu_item, 1)

    page_anchor = '\nelif page == "💰 Bütçe Planlayıcı":'
    if page_anchor not in text:
        raise RuntimeError("Bütçe Planlayıcı sayfa başlangıcı bulunamadı.")
    text = text.replace(
        page_anchor,
        "\n\n" + PAGE_CODE.strip() + "\n\n" + page_anchor.lstrip("\n"),
        1,
    )

    backup = app_path.with_name(f"{app_path.stem}_proje_krokisi_oncesi_yedek{app_path.suffix}")
    if not backup.exists():
        shutil.copy2(app_path, backup)

    compile(text, str(app_path), "exec")
    app_path.write_text(text, encoding="utf-8")
    return backup


def patch_readme(app_path: Path) -> None:
    readme = app_path.parent / "README.md"
    if not readme.exists():
        return
    text = readme.read_text(encoding="utf-8")
    if "## 7. Proje Bölgesi Krokisi" not in text:
        text = text.rstrip() + "\n\n" + README_SECTION.strip() + "\n"
        readme.write_text(text, encoding="utf-8")


def main() -> None:
    try:
        app_path = locate_app_file()
        backup = patch_app(app_path)
        patch_readme(app_path)
    except Exception as exc:
        print("\nHATA:", exc)
        input("\nKapatmak için Enter'a basın...")
        raise SystemExit(1)

    print("\nProje Bölgesi Krokisi modülü başarıyla eklendi.")
    print(f"Güncellenen dosya : {app_path}")
    print(f"Yedek dosya       : {backup}")
    print("\nUygulamayı yeniden başlatın:")
    print(f'python -m streamlit run "{app_path}"')
    input("\nKapatmak için Enter'a basın...")


if __name__ == "__main__":
    main()
