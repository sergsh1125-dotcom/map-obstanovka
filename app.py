import json
import uuid
from datetime import datetime

import pandas as pd
import streamlit as st
import streamlit.components.v1 as components


st.set_page_config(page_title="Платформа ХБРЯ", layout="wide")


# ============================================================
# СТИЛІ STREAMLIT
# ============================================================

st.markdown(
    """
<style>
#MainMenu, footer, header {
    visibility: hidden;
}

.main .block-container {
    max-width: 100% !important;
    padding-top: 0.5rem !important;
    padding-bottom: 0rem !important;
    padding-left: 1rem !important;
    padding-right: 1rem !important;
}

.custom-header {
    margin-top: -15px !important;
    margin-bottom: 10px !important;
    font-size: 26px;
    font-weight: bold;
    color: white;
}

.coord-box {
    background-color: #1e1e1e;
    color: #00ff00;
    padding: 8px 12px;
    border-radius: 5px;
    font-family: monospace;
    font-weight: bold;
    margin-bottom: 10px;
    border: 1px solid #333;
}

.info-text {
    font-size: 13px;
    color: #aaa;
    margin-bottom: 10px;
}

@media print {
    header, footer, #MainMenu, [data-testid="stSidebar"] {
        display: none !important;
    }

    .main .block-container {
        padding: 0 !important;
        margin: 0 !important;
    }
}
</style>
""",
    unsafe_allow_html=True,
)


# ============================================================
# ЗАГОЛОВОК
# ============================================================

st.markdown(
    "<div class='custom-header'>КАРТА ФАКТИЧНОЇ РХБ ОБСТАНОВКИ</div>",
    unsafe_allow_html=True,
)


# ============================================================
# КОЛОНКИ
# ============================================================

col_map, col_gui = st.columns([3, 1])


# ============================================================
# GITHUB SVG
# ============================================================

GITHUB_USER = "sergsh1125-dotcom"
GITHUB_REPO = "map-obstanovka"
GITHUB_BRANCH = "main"

GITHUB_BASE_URL = (
    f"https://raw.githubusercontent.com/"
    f"{GITHUB_USER}/{GITHUB_REPO}/{GITHUB_BRANCH}/assets/svg"
)


def get_gh_svg_url(filename):
    return f"{GITHUB_BASE_URL}/{filename}"


SRC_BIOLOGICAL_HAZARD_SITE = get_gh_svg_url("biological_hazard_site.svg")
SRC_CBRN_CONTAMINATION_AREA = get_gh_svg_url("cbrn_contamination_area.svg")
SRC_CBRN_POST = get_gh_svg_url("cbrn_post.svg")
SRC_CBRN_RECON_AREA = get_gh_svg_url("cbrn_recon_area.svg")
SRC_CHEMICAL_HAZARD_SITE = get_gh_svg_url("chemical_hazard_site.svg")
SRC_DECON_AREA_SPECIAL = get_gh_svg_url("decon_area_special.svg")
SRC_DECON_POINT_SPECIAL = get_gh_svg_url("decon_point_special.svg")
SRC_DETECT_BIOLOGICAL = get_gh_svg_url("detect_biological.svg")
SRC_DETECT_CHEMICAL = get_gh_svg_url("detect_chemical.svg")
SRC_DETECT_RADIATION = get_gh_svg_url("detect_radiation.svg")
SRC_NUCLEAR_BLAST = get_gh_svg_url("nuclear_blast.svg")
SRC_RADIOACTIVE_SITE = get_gh_svg_url("radioactive_site.svg")


# ============================================================
# SESSION STATE
# ============================================================

if "rkhb_points" not in st.session_state:
    st.session_state.rkhb_points = []

# Стабільні ID потрібні, щоб видалення маркера на карті видаляло саме
# відповідний запис, незалежно від зміни порядку точок у списку.
for _point in st.session_state.rkhb_points:
    if isinstance(_point, dict) and not _point.get("id"):
        _point["id"] = uuid.uuid4().hex

if "map_objects" not in st.session_state:
    st.session_state.map_objects = []

if "captured_lat" not in st.session_state:
    st.session_state.captured_lat = 50.45000

if "captured_lng" not in st.session_state:
    st.session_state.captured_lng = 30.52000

if "lat_input" not in st.session_state:
    st.session_state.lat_input = round(float(st.session_state.captured_lat), 5)

if "lng_input" not in st.session_state:
    st.session_state.lng_input = round(float(st.session_state.captured_lng), 5)

if "last_click_nonce" not in st.session_state:
    st.session_state.last_click_nonce = ""

# Після кліку по карті координати карти мають пріоритет над старими
# значеннями number_input. Ручне редагування після кліку перемикає режим.
if "coords_from_map" not in st.session_state:
    st.session_state.coords_from_map = True

def _manual_coords_changed():
    st.session_state.coords_from_map = False

# Версія ключів полів координат: новий клік створює нові віджети,
# щоб Streamlit не відновлював попередні значення number_input.
if "coord_widget_version" not in st.session_state:
    st.session_state.coord_widget_version = 0

# Значення, якими були ініціалізовані поточні поля координат.
# Дозволяє відрізнити новий клік по карті від ручного редагування координат.
if "coord_seed_lat" not in st.session_state:
    st.session_state.coord_seed_lat = float(st.session_state.captured_lat)
if "coord_seed_lng" not in st.session_state:
    st.session_state.coord_seed_lng = float(st.session_state.captured_lng)

if "map_center" not in st.session_state:
    st.session_state.map_center = [48.3, 31.1]

if "map_zoom" not in st.session_state:
    st.session_state.map_zoom = 6


# ============================================================
# ВІДНОВЛЕННЯ СТАНУ КАРТИ ТА МАСШТАБУ
# ============================================================

if "map_state" in st.query_params:
    try:
        raw_map_state = st.query_params["map_state"]
        parsed_map_state = json.loads(raw_map_state) if raw_map_state else []
        if isinstance(parsed_map_state, list):
            st.session_state.map_objects = parsed_map_state
    except (json.JSONDecodeError, TypeError, ValueError):
        pass

if all(k in st.query_params for k in ("view_lat", "view_lng", "view_zoom")):
    try:
        v_lat = float(st.query_params["view_lat"])
        v_lng = float(st.query_params["view_lng"])
        v_zoom = int(float(st.query_params["view_zoom"]))
        if -90 <= v_lat <= 90 and -180 <= v_lng <= 180 and 1 <= v_zoom <= 19:
            st.session_state.map_center = [v_lat, v_lng]
            st.session_state.map_zoom = v_zoom
    except (ValueError, TypeError):
        pass


# ============================================================
# ПОВНЕ ОЧИЩЕННЯ
# ============================================================

if "clear_all" in st.query_params:
    st.session_state.rkhb_points = []
    st.session_state.map_objects = []
    st.session_state.captured_lat = 50.45000
    st.session_state.captured_lng = 30.52000
    st.session_state.lat_input = 50.45000
    st.session_state.lng_input = 30.52000
    st.session_state.coord_widget_version += 1
    st.session_state[f"lat_input_{st.session_state.coord_widget_version}"] = 50.45000
    st.session_state[f"lng_input_{st.session_state.coord_widget_version}"] = 30.52000
    st.session_state.coord_seed_lat = 50.45000
    st.session_state.coord_seed_lng = 30.52000
    st.session_state.last_click_nonce = ""
    st.session_state.coords_from_map = True
    st.session_state.map_center = [48.3, 31.1]
    st.session_state.map_zoom = 6
    st.query_params.clear()
    st.rerun()


# ============================================================
# ВИДАЛЕННЯ ТОЧКИ РОЗВІДКИ
# ============================================================

if "delete_point_id" in st.query_params or "delete_point_idx" in st.query_params:
    try:
        point_id_to_del = st.query_params.get("delete_point_id", "")
        if point_id_to_del:
            st.session_state.rkhb_points = [
                p for p in st.session_state.rkhb_points
                if str(p.get("id", "")) != str(point_id_to_del)
            ]
            del st.query_params["delete_point_id"]
        elif "delete_point_idx" in st.query_params:
            # Сумісність зі старими посиланнями видалення за індексом.
            idx_to_del = int(st.query_params["delete_point_idx"])
            if 0 <= idx_to_del < len(st.session_state.rkhb_points):
                st.session_state.rkhb_points.pop(idx_to_del)
            del st.query_params["delete_point_idx"]
        st.rerun()
    except (ValueError, TypeError):
        pass


# ============================================================
# КООРДИНАТИ КЛІКУ ПО КАРТІ (ДО 5 ЗНАКІВ + CLICK_NONCE)
# ============================================================

if "click_lat" in st.query_params and "click_lng" in st.query_params:
    try:
        new_lat = round(float(st.query_params["click_lat"]), 5)
        new_lng = round(float(st.query_params["click_lng"]), 5)
        click_nonce = str(st.query_params.get("click_nonce", "")).strip()

        del st.query_params["click_lat"]
        del st.query_params["click_lng"]
        if "click_nonce" in st.query_params:
            del st.query_params["click_nonce"]

        coords_changed = (
            abs(new_lat - st.session_state.captured_lat) > 1e-6
            or abs(new_lng - st.session_state.captured_lng) > 1e-6
        )
        nonce_changed = bool(click_nonce) and click_nonce != st.session_state.last_click_nonce

        if coords_changed or nonce_changed:
            st.session_state.captured_lat = new_lat
            st.session_state.captured_lng = new_lng
            st.session_state.lat_input = new_lat
            st.session_state.lng_input = new_lng
            # Нові ключі гарантують, що Streamlit не підставить значення
            # попереднього number_input після кліку по карті.
            st.session_state.coord_widget_version += 1
            _coord_v = st.session_state.coord_widget_version
            st.session_state[f"lat_input_{_coord_v}"] = new_lat
            st.session_state[f"lng_input_{_coord_v}"] = new_lng
            st.session_state.coord_seed_lat = new_lat
            st.session_state.coord_seed_lng = new_lng
            st.session_state.coords_from_map = True
            if click_nonce:
                st.session_state.last_click_nonce = click_nonce
            st.rerun()
    except (ValueError, TypeError):
        pass


# ============================================================
# ПРАВА ПАНЕЛЬ
# ============================================================

with col_gui:

    st.subheader("ПАНЕЛЬ УПРАВЛІННЯ")

    st.markdown(
        """
        <div class='info-text'>
        ℹ️ Для нанесення точки РХБ забруднення вручну
        клікніть у визначеній точці на карті та введіть показники.
        </div>
        """,
        unsafe_allow_html=True,
    )

    st.markdown(
        f"""
        <div id='pythonCoordBox' class='coord-box'>
        📍 {st.session_state.captured_lat:.5f} ,
        {st.session_state.captured_lng:.5f}
        </div>
        """,
        unsafe_allow_html=True,
    )

    with st.expander("➕ Параметри точки вимірювання", expanded=True):

        m_type = st.radio(
            "Тип забруднення:",
            ["Радіоактивне", "Хімічне"],
            key="point_type_radio",
        )

        _coord_v = st.session_state.coord_widget_version
        _lat_key = f"lat_input_{_coord_v}"
        _lng_key = f"lng_input_{_coord_v}"
        if _lat_key not in st.session_state:
            st.session_state[_lat_key] = float(st.session_state.captured_lat)
        if _lng_key not in st.session_state:
            st.session_state[_lng_key] = float(st.session_state.captured_lng)
        st.session_state.coord_seed_lat = float(st.session_state.captured_lat)
        st.session_state.coord_seed_lng = float(st.session_state.captured_lng)

        m_lat = st.number_input(
            "Широта (Lat)",
            format="%.5f",
            key=_lat_key,
            on_change=_manual_coords_changed,
        )

        m_lon = st.number_input(
            "Довгота (Lon)",
            format="%.5f",
            key=_lng_key,
            on_change=_manual_coords_changed,
        )

        if m_type == "Радіоактивне":
            r_val = st.number_input("Потужність дози", value=0.15, step=0.01, key="rad_val")
            r_uni = st.selectbox("Одиниця виміру", ["мкЗв/год", "мЗв/год"], key="rad_unit")
            lbl = f"{r_val} {r_uni}"
            ico = SRC_DETECT_RADIATION
        else:
            c_sub = st.text_input("Речовина", value="Іприт", key="chem_sub")
            c_val = st.number_input("Концентрація", value=0.10, step=0.01, key="chem_val")
            c_uni = st.selectbox("Одиниця виміру", ["мг/м³", "ppm"], key="chem_unit")
            lbl = f"{c_sub} - {c_val} {c_uni}"
            ico = SRC_DETECT_CHEMICAL

        m_date = datetime.now().strftime("%d.%m.%Y")
        st.caption(f"📅 Дата фіксації (авто): {m_date}")

        if st.button("Нанести точку на карту", type="primary", key="add_point_btn"):
            # Пріоритет джерела координат визначається подією, а не
            # порівнянням чисел зі старими значеннями віджетів.
            # Після кліку використовуємо координати кліку; якщо оператор
            # після цього вручну змінив будь-яке поле — використовуємо поля.
            if st.session_state.coords_from_map:
                new_lat = round(float(st.session_state.captured_lat), 5)
                new_lng = round(float(st.session_state.captured_lng), 5)
            else:
                new_lat = round(float(st.session_state.get(_lat_key, m_lat)), 5)
                new_lng = round(float(st.session_state.get(_lng_key, m_lon)), 5)

            st.session_state.rkhb_points.append(
                {
                    "id": uuid.uuid4().hex,
                    "lat": new_lat,
                    "lng": new_lng,
                    "label": lbl,
                    "date": m_date,
                    "icon": ico,
                }
            )
            st.session_state.captured_lat = new_lat
            st.session_state.captured_lng = new_lng
            st.session_state.coord_seed_lat = new_lat
            st.session_state.coord_seed_lng = new_lng
            st.session_state.coords_from_map = True
            st.session_state.coord_widget_version += 1
            _next_v = st.session_state.coord_widget_version
            st.session_state[f"lat_input_{_next_v}"] = new_lat
            st.session_state[f"lng_input_{_next_v}"] = new_lng
            st.rerun()

    st.divider()

    # ========================================================
    # CSV
    # ========================================================

    st.write("📊 **Імпорт бази даних розвідки**")

    file = st.file_uploader(
        "Виберіть CSV файл:",
        type=["csv"],
        label_visibility="collapsed",
    )

    if file:
        try:
            df_csv = pd.read_csv(file)
            st.dataframe(df_csv.head(3), use_container_width=True)

            if st.button("📥 Додати точки на карту з таблиці", key="import_csv_btn"):
                df_csv.columns = [col.strip().lower() for col in df_csv.columns]

                lat_col = "lat" if "lat" in df_csv.columns else None
                lng_col = "lon" if "lon" in df_csv.columns else ("lng" if "lng" in df_csv.columns else None)
                val_col = "value" if "value" in df_csv.columns else None
                uni_col = "unit" if "unit" in df_csv.columns else None
                tim_col = "time" if "time" in df_csv.columns else None
                typ_col = "type" if "type" in df_csv.columns else None
                sub_col = "substance" if "substance" in df_csv.columns else None

                if lat_col and lng_col:
                    for _, row in df_csv.iterrows():
                        val_raw = str(row[val_col]).strip() if (val_col and pd.notna(row[val_col])) else ""
                        uni_raw = str(row[uni_col]).strip() if (uni_col and pd.notna(row[uni_col])) else ""
                        sub_raw = str(row[sub_col]).strip() if (sub_col and pd.notna(row[sub_col])) else ""
                        type_str = str(row[typ_col]).strip().lower() if (typ_col and pd.notna(row[typ_col])) else ""

                        label_text = f"{sub_raw.capitalize()} - {val_raw} {uni_raw}" if sub_raw else f"{val_raw} {uni_raw}".strip()
                        if not label_text:
                            label_text = "Точка розвідки"

                        date_text = str(row[tim_col]).strip() if (tim_col and pd.notna(row[tim_col])) else datetime.now().strftime("%d.%m.%Y")

                        if "хім" in type_str or "chemical" in type_str or "мг/" in uni_raw or "ppm" in uni_raw:
                            icon_url = SRC_DETECT_CHEMICAL
                        elif "біо" in type_str or "biological" in type_str:
                            icon_url = SRC_DETECT_BIOLOGICAL
                        else:
                            icon_url = SRC_DETECT_RADIATION

                        st.session_state.rkhb_points.append(
                            {
                                "id": uuid.uuid4().hex,
                                "lat": round(float(row[lat_col]), 5),
                                "lng": round(float(row[lng_col]), 5),
                                "label": label_text,
                                "date": date_text,
                                "icon": icon_url,
                            }
                        )

                    st.rerun()

        except Exception as e:
            st.error(f"Помилка: {str(e)}")

    # ========================================================
    # ТАБЛИЦЯ ТОЧОК (З НОМЕРОМ ТА ДАТОЮ)
    # ========================================================

    if st.session_state.rkhb_points:
        pts_only = [p for p in st.session_state.rkhb_points if "lat" in p]
        if pts_only:
            df_view = pd.DataFrame(pts_only).copy()
            df_view.insert(0, "№", range(1, len(df_view) + 1))
            df_view["lat"] = df_view["lat"].map(lambda x: f"{float(x):.5f}")
            df_view["lng"] = df_view["lng"].map(lambda x: f"{float(x):.5f}")
            df_export = df_view[["№", "date", "label", "lat", "lng"]].copy()
            st.dataframe(
                df_export,
                use_container_width=True,
                height=140,
            )
            st.download_button(
                "⬇️ Завантажити актуальну таблицю CSV",
                data=df_export.to_csv(index=False).encode("utf-8-sig"),
                file_name="rkhb_measurement_points.csv",
                mime="text/csv",
                key="download_current_points_csv",
            )


# ============================================================
# JSON ДАНІ
# ============================================================

points_json = json.dumps(st.session_state.rkhb_points, ensure_ascii=False)
map_objects_json = json.dumps(st.session_state.map_objects, ensure_ascii=False)
map_view_json = json.dumps(
    {
        "center": st.session_state.map_center,
        "zoom": st.session_state.map_zoom,
    }
)


# ============================================================
# HTML / JAVASCRIPT КАРТИ
# ============================================================

html_map_template = """<!DOCTYPE html>
<html>
<head>
<meta charset="UTF-8">
<title>Map Module CBRN</title>
<link rel="stylesheet" href="https://unpkg.com/leaflet@1.9.4/dist/leaflet.css"/>
<link rel="stylesheet" href="https://unpkg.com/@geoman-io/leaflet-geoman-free@2.14.0/dist/leaflet-geoman.css"/>
<script src="https://unpkg.com/leaflet@1.9.4/dist/leaflet.js"></script>
<script src="https://unpkg.com/@geoman-io/leaflet-geoman-free@2.14.0/dist/leaflet-geoman.min.js"></script>
<style>
html, body {
    margin: 0; padding: 0; height: 100%;
    font-family: Arial, sans-serif; background: #fff; overflow: hidden;
}
#mapContainer {
    width: 100%; height: 550px; position: relative;
    border: 1px solid #ccc; border-radius: 8px; overflow: hidden;
}
#map { width: 100%; height: 100%; }
#bottomControlsPanel {
    margin-top: 6px; background: #f9f9f9; padding: 8px 10px;
    border-radius: 8px; border: 1px solid #ddd;
    box-shadow: 0 2px 5px rgba(0,0,0,0.1); box-sizing: border-box;
}
.controls-row { display: flex; gap: 8px; align-items: center; margin-bottom: 6px; flex-wrap: wrap; }
.controls-row:last-child { margin-bottom: 0; }
.controls-row select, .controls-row input {
    padding: 5px 8px; background: #fff; color: #000;
    border: 1px solid #ccc; border-radius: 4px; font-size: 13px;
}
.controls-row label { font-size: 13px; font-weight: bold; color: #333; }
.panel-btn {
    padding: 5px 10px; background: #e0e0e0; color: #000;
    border: 1px solid #adadad; border-radius: 4px; font-weight: bold;
    cursor: pointer; font-size: 13px; display: inline-flex; align-items: center; gap: 5px;
}
.panel-btn:hover { background: #d4d4d4; }
.btn-stop { background: #ffebee !important; color: #c62828 !important; border-color: #ef9a9a !important; }
.btn-clear-all { background: #b71c1c !important; color: #ffffff !important; border-color: #880e4f !important; }
.btn-autoroute { background: #FFD600 !important; color: #000 !important; border-color: #cca300 !important; }
#windWidget {
    position: absolute; bottom: 15px; left: 10px; z-index: 1000;
    background: rgba(26, 26, 26, 0.9); color: #FFD600; padding: 6px;
    border-radius: 8px; border: 1px solid #FFD600; text-align: center; width: 70px;
}
.wind-arrow { font-size: 22px; display: inline-block; transition: transform 0.3s ease; }
.wind-info { font-size: 10px; color: #fff; margin-top: 1px; font-weight: bold; }
.route-label {
    background: rgba(0, 0, 0, 0.85) !important; border: 1px solid #d97706 !important;
    color: #fff !important; font-size: 11px !important; font-weight: bold !important;
    padding: 2px 6px !important; border-radius: 4px !important; white-space: nowrap !important;
}
.leaflet-div-icon { background: transparent !important; border: none !important; box-shadow: none !important; }
.cbrn-military-lbl {
    font-family: Arial, sans-serif; font-size: 12px; font-weight: bold;
    color: #000 !important; text-align: center; display: inline-block;
    white-space: nowrap; line-height: 1.3; background: rgba(255,255,255,0.85) !important;
    padding: 1px 4px; border-radius: 3px; border: 1px solid rgba(0,0,0,0.2);
}

@media print {
    #bottomControlsPanel {
        display: none !important;
    }

    html,
    body,
    #mapContainer,
    #map {
        width: 100% !important;
        height: 100vh !important;
        margin: 0 !important;
        padding: 0 !important;
        border: none !important;
        border-radius: 0 !important;
        box-shadow: none !important;
    }
}
</style>
</head>
<body>

<div id="mapContainer">
    <div id="map"></div>
    <div id="windWidget">
        <div class="wind-arrow" id="arrow">↑</div>
        <div class="wind-info" id="degInfo">0°</div>
        <div class="wind-info" id="speedInfo">0 м/с</div>
    </div>
</div>

<div id="bottomControlsPanel">
    <div class="controls-row">
        <label>🧭 УМОВНІ ЗНАКИ РХБЗ:</label>
        <select id="signSelect">
            <option value="">-- Оберіть умовний знак для встановлення кліком --</option>
            <option value="ICO_DETECT_RADIATION">Точка рад. забруднення (detect_radiation)</option>
            <option value="ICO_DETECT_CHEMICAL">Точка хім. забруднення (detect_chemical)</option>
            <option value="ICO_DETECT_BIOLOGICAL">Точка біо. зараження (detect_biological)</option>
            <option value="ICO_CBRN_POST">Пост РХ спостереження (cbrn_post)</option>
            <option value="ICO_NUCLEAR_BLAST">Епіцентр ядерного вибуху (nuclear_blast)</option>
            <option value="ICO_BIOLOGICAL_HAZARD_SITE">Біологічно небезпечний об'єкт</option>
            <option value="ICO_CHEMICAL_HAZARD_SITE">Хімічно небезпечний об'єкт</option>
            <option value="ICO_RADIOACTIVE_SITE">Радіаціно небезпечний об'єкт</option>
            <option value="ICO_CBRN_CONTAMINATION_AREA">Район РХБ забруднення</option>
            <option value="ICO_CBRN_RECON_AREA">Район РХБЗ розвідки</option>
            <option value="ICO_DECON_AREA_SPECIAL">Район спеціальної обробки</option>
            <option value="ICO_DECON_POINT_SPECIAL">Пункт спеціальної обробки</option>
        </select>
        <button class="panel-btn" style="background:#e3f2fd;border-color:#1976d2;color:#1565c0;" id="markerBtn">📍 Маркер</button>
        <button class="panel-btn" style="background:#fff3e0;border-color:#d97706;color:#b45309;" id="reconRouteBtn">Маршрут (ручний)</button>
        <button class="panel-btn" style="background:#e1f5fe;border-color:#0288d1;" id="textBtn">Текст</button>
        <button class="panel-btn" style="background:#efebe9;border-color:#5d4037;" id="ellipseBtn">Еліпс AEGL</button>
        <button class="panel-btn" style="background:#ffffff;border-color:#616161;" id="stopBtn">ЗАВЕРШИТИ знак</button>
        <button class="panel-btn btn-stop" id="deleteModeBtn">🗑️ ВИДАЛИТИ (кліком)</button>
        <button class="panel-btn btn-clear-all" id="clearAllMapBtn">ОЧИСТИТИ ВСЮ КАРТУ</button>
    </div>

    <div class="controls-row">
        <label>МАРШРУТ (через ';'):</label>
        <input type="text" id="autoRouteInput" placeholder="Наприклад: Київ; Фастів; Житомир" style="flex:1;min-width:220px;">
        <button class="panel-btn btn-autoroute" id="buildAutoRouteBtn">Маршрут (автоматичний режим)</button>
    </div>

    <div class="controls-row">
        <label>МЕТЕО — Напрямок вітру (звідки дме):</label>
        <input type="number" id="windInput" placeholder="Градуси (0-360)" min="0" max="360" value="0" style="width:120px;">
        <label>Швидкість вітру:</label>
        <input type="number" id="windSpeedInput" placeholder="м/с" min="0" value="2.0" step="0.1" style="width:90px;">
        <button class="panel-btn" style="background:#fff59d;border-color:#fbc02d;" id="applyMeteoBtn">🌀 Застосувати</button>
        <button class="panel-btn" style="background:#ffcdd2;border-color:#d32f2f;" id="printBtn">🖨️ Друк / PDF</button>
    </div>
</div>

<script>
var DATA_FROM_PYTHON = __POINTS_JSON__;
var SAVED_MAP_OBJECTS = __MAP_OBJECTS_JSON__;
var SAVED_MAP_VIEW = __MAP_VIEW_JSON__;

var ico_biological_hazard_site = "__SRC_BIOLOGICAL_HAZARD_SITE__";
var ico_cbrn_contamination_area = "__SRC_CBRN_CONTAMINATION_AREA__";
var ico_cbrn_post = "__SRC_CBRN_POST__";
var ico_cbrn_recon_area = "__SRC_CBRN_RECON_AREA__";
var ico_chemical_hazard_site = "__SRC_CHEMICAL_HAZARD_SITE__";
var ico_decon_area_special = "__SRC_DECON_AREA_SPECIAL__";
var ico_decon_point_special = "__SRC_DECON_POINT_SPECIAL__";
var ico_detect_biological = "__SRC_DETECT_BIOLOGICAL__";
var ico_detect_chemical = "__SRC_DETECT_CHEMICAL__";
var ico_detect_radiation = "__SRC_DETECT_RADIATION__";
var ico_nuclear_blast = "__SRC_NUCLEAR_BLAST__";
var ico_radioactive_site = "__SRC_RADIOACTIVE_SITE__";

function getInitialView() {
    try {
        var cached = sessionStorage.getItem('cbrn_map_view');
        if (cached) {
            var parsed = JSON.parse(cached);
            if (Array.isArray(parsed.center) && typeof parsed.zoom === 'number') {
                return parsed;
            }
        }
    } catch (e) {}

    if (SAVED_MAP_VIEW && Array.isArray(SAVED_MAP_VIEW.center) && typeof SAVED_MAP_VIEW.zoom === 'number') {
        return SAVED_MAP_VIEW;
    }
    return { center: [48.3, 31.1], zoom: 6 };
}

var initialView = getInitialView();
var map = L.map('map', { zoomControl: true }).setView(initialView.center, initialView.zoom);
var osmLayer = L.tileLayer('https://{s}.tile.openstreetmap.org/{z}/{x}/{y}.png', { maxZoom: 19, attribution: '&copy; OpenStreetMap' });
var satLayer = L.tileLayer('https://mt1.google.com/vt/lyrs=y&x={x}&y={y}&z={z}', { attribution: '&copy; Google' });
osmLayer.addTo(map);

map.pm.addControls({
    position: 'topleft',
    drawMarker: false, drawCircleMarker: false,
    drawPolyline: true, drawRectangle: true, drawPolygon: true, drawCircle: true,
    editControls: false
});
map.pm.setGlobalOptions({
    measurements: { display: true },
    pathOptions: { color: '#d97706', fillColor: '#FFD600', fillOpacity: 0.35, weight: 4 },
    pinToMarker: true
});
map.pm.setLang('uk');

var baseMaps = { "🗺️ Карта OSM": osmLayer, "🛰️ Супутник Google": satLayer };
// Кожна точка вимірювання відображається окремим маркером без кластеризації.
var measurementPointsLayer = L.layerGroup().addTo(map);
var layerControl = L.control.layers(baseMaps, { "📍 Точки вимірювання": measurementPointsLayer }, { collapsed: false }).addTo(map);

function bindClick(id, handler) {
    var el = document.getElementById(id);
    if (el) el.onclick = handler;
}

function flattenLatLngs(raw) {
    if (!Array.isArray(raw)) return [];
    if (raw.length > 0 && Array.isArray(raw[0])) raw = raw[0];
    return raw.filter(function(p) { return p && typeof p.lat === 'number' && typeof p.lng === 'number'; });
}

function sampleLatLngs(raw, maxPoints) {
    var arr = flattenLatLngs(raw);
    if (arr.length <= maxPoints) return arr;
    var step = Math.ceil(arr.length / maxPoints);
    var out = [];
    for (var i = 0; i < arr.length; i += step) out.push(arr[i]);
    if (out[out.length - 1] !== arr[arr.length - 1]) out.push(arr[arr.length - 1]);
    return out;
}

function getTooltipText(layer) {
    if (layer.__cbrnLabel) return layer.__cbrnLabel;
    var tooltip = layer.getTooltip && layer.getTooltip();
    return (tooltip && tooltip.getContent) ? tooltip.getContent() : '';
}

function captureMapObjects() {
    var objects = [];
    map.eachLayer(function(layer) {
        if (!layer.__cbrnType || layer.__rkhbPoint) return;
        var type = layer.__cbrnType;

        if (type === 'circle' && layer.getLatLng && layer.getRadius) {
            var c = layer.getLatLng();
            objects.push({
                type: 'circle', lat: c.lat, lng: c.lng, radius: layer.getRadius(),
                color: (layer.options && layer.options.color) || '#d97706',
                fillColor: (layer.options && layer.options.fillColor) || '#FFD600',
                fillOpacity: (layer.options && layer.options.fillOpacity !== undefined) ? layer.options.fillOpacity : 0.35,
                weight: (layer.options && layer.options.weight) || 4,
                label: getTooltipText(layer)
            });
        } else if ((type === 'polygon' || type === 'route') && layer.getLatLngs) {
            var pts = sampleLatLngs(layer.getLatLngs(), 300).map(function(p) { return [p.lat, p.lng]; });
            if (pts.length < 2) return;
            objects.push({
                type: type, points: pts,
                color: (layer.options && layer.options.color) || '#d97706',
                fillColor: (layer.options && layer.options.fillColor) || '#FFD600',
                fillOpacity: (layer.options && layer.options.fillOpacity !== undefined) ? layer.options.fillOpacity : 0.35,
                weight: (layer.options && layer.options.weight) || 4,
                dashArray: (layer.options && layer.options.dashArray) || null,
                label: getTooltipText(layer)
            });
        } else if (type === 'autoRoute' && layer.__cbrnPoints) {
            objects.push({
                type: 'autoRoute', points: layer.__cbrnPoints,
                color: (layer.options && layer.options.color) || '#d97706',
                weight: (layer.options && layer.options.weight) || 4,
                dashArray: (layer.options && layer.options.dashArray) || '8, 8',
                label: getTooltipText(layer)
            });
        } else if (type === 'sign' && layer.getLatLng) {
            var s = layer.getLatLng();
            objects.push({
                type: 'sign', lat: s.lat, lng: s.lng,
                icon: layer.__cbrnIcon || '',
                size: layer.__cbrnIcon ? [32, 32] : [25, 41]
            });
        } else if (type === 'text' && layer.getLatLng) {
            var t = layer.getLatLng();
            objects.push({ type: 'text', lat: t.lat, lng: t.lng, text: layer.__cbrnText || '' });
        }
    });
    return objects;
}

function syncParentQueryParams(params) {
    try {
        var url = new URL(window.parent.location.href);
        Object.keys(params).forEach(function(k) { url.searchParams.set(k, params[k]); });
        window.parent.history.replaceState({}, '', url);
        window.parent.postMessage({ type: "streamlit:set_query_params", params: params }, "*");
    } catch (err) {
        console.warn('Не вдалося оновити параметри URL:', err);
    }
}

function saveMapState() {
    var encoded = JSON.stringify(captureMapObjects());
    syncParentQueryParams({ map_state: encoded });
}

// Для вибору координат потрібен повний rerun Streamlit: лише replaceState
// змінює URL/зелений індикатор, але не оновлює st.number_input.
function submitClickedCoordinates(lat, lng) {
    // Повна навігація батьківської сторінки гарантує rerun Streamlit.
    // Не використовуємо replaceState як fallback: він може змінити URL,
    // але залишити старі значення number_input у правій панелі.
    var url = new URL(window.parent.location.href);
    url.searchParams.set('click_lat', Number(lat).toFixed(5));
    url.searchParams.set('click_lng', Number(lng).toFixed(5));
    url.searchParams.set('click_nonce', String(Date.now()) + '_' + Math.random().toString(36).slice(2));
    window.parent.location.assign(url.toString());
}

function attachRemovalClick(layer, pointId) {
    layer.on('click', function(e) {
        if (!map.pm.globalRemovalModeEnabled()) return;
        L.DomEvent.stopPropagation(e);
        if (measurementPointsLayer.hasLayer(layer)) {
            measurementPointsLayer.removeLayer(layer);
        } else {
            map.removeLayer(layer);
        }
        saveMapState();
        if (pointId !== undefined && pointId !== null && pointId !== '') {
            syncParentQueryParams({ delete_point_id: String(pointId) });
        }
    });
}

var inputPoints = DATA_FROM_PYTHON;
if (Array.isArray(inputPoints)) {
    inputPoints.forEach(function(pt, index) {
        if (pt.lat !== undefined && pt.lng !== undefined) {
            var lat5 = Number(Number(pt.lat).toFixed(5));
            var lng5 = Number(Number(pt.lng).toFixed(5));

            var marker = L.marker([lat5, lng5], {
                icon: L.icon({ iconUrl: pt.icon, iconSize: [30, 30], iconAnchor: [15, 15] }),
                title: "Точка вимірювання №" + (index + 1),
                riseOnHover: true
            });
            marker.__rkhbPoint = true;
            marker.__rkhbPointId = pt.id || ("legacy-" + index);

            var labelHtml = "<div class='cbrn-military-lbl'><span>№" + (index + 1) + " " + pt.label + "</span></div>";
            marker.bindTooltip(labelHtml, {
                permanent: false,
                direction: 'bottom',
                offset: [0, 18],
                className: 'leaflet-div-icon'
            });

            marker.bindPopup(
                "<b>№" + (index + 1) + "</b> " + pt.label +
                "<br>Координати: " + lat5.toFixed(5) + ", " + lng5.toFixed(5) +
                "<br>Дата: " + (pt.date || "—")
            );

            attachRemovalClick(marker, marker.__rkhbPointId);
            marker.addTo(measurementPointsLayer);
        }
    });
}

var activeIcon = "", textMode = false, ellipseMode = false, isReconMode = false, markerMode = false;

function clearModes() {
    activeIcon = ""; textMode = false; ellipseMode = false; isReconMode = false; markerMode = false;
    var sel = document.getElementById('signSelect');
    if (sel) sel.value = "";
    if (map.pm.globalDrawModeEnabled()) map.pm.disableDraw();
}

bindClick('clearAllMapBtn', function() {
    if (!confirm("Ви дійсно бажаєте очистити всі знаки та маршрути з карти?")) return;
    try { sessionStorage.removeItem('cbrn_map_view'); } catch (e) {}
    measurementPointsLayer.clearLayers();
    map.eachLayer(function(layer) {
        if (layer !== osmLayer && layer !== satLayer && layer !== measurementPointsLayer) {
            map.removeLayer(layer);
        }
    });
    saveMapState();
    syncParentQueryParams({ clear_all: '1' });
});

async function geocodePlaceJS(query) {
    if (!query) return null;
    query = query.trim();
    var parts = query.split(',');
    if (parts.length === 2 && !isNaN(parts[0]) && !isNaN(parts[1])) {
        return { lat: parseFloat(parts[0].trim()), lng: parseFloat(parts[1].trim()) };
    }
    var searchStr = (query.toLowerCase().includes("україна") || query.toLowerCase().includes("ukraine")) ? query : query + ", Україна";
    try {
        var resP = await fetch("https://photon.komoot.io/api/?q=" + encodeURIComponent(searchStr) + "&limit=1");
        var dataP = await resP.json();
        if (dataP && dataP.features && dataP.features.length > 0) {
            var coordsP = dataP.features[0].geometry.coordinates;
            return { lat: coordsP[1], lng: coordsP[0] };
        }
    } catch (e) {}
    try {
        var resN = await fetch("https://nominatim.openstreetmap.org/search?format=json&q=" + encodeURIComponent(searchStr) + "&limit=1", { headers: { 'Accept-Language': 'uk,en' } });
        var dataN = await resN.json();
        if (dataN && dataN.length > 0) {
            return { lat: parseFloat(dataN[0].lat), lng: parseFloat(dataN[0].lon) };
        }
    } catch (e) {}
    return null;
}

bindClick('buildAutoRouteBtn', async function() {
    var inputVal = document.getElementById('autoRouteInput').value.trim();
    if (!inputVal) { alert("Введіть населені пункти через ';'"); return; }
    var pointsList = inputVal.split(';').map(function(p) { return p.trim(); }).filter(function(p) { return p.length > 0; });
    if (pointsList.length < 2) { alert("Введіть як мінімум 2 населені пункти"); return; }

    var btn = document.getElementById('buildAutoRouteBtn');
    btn.innerText = "⏳ Пошук...";
    btn.disabled = true;

    var coords = [];
    for (var i = 0; i < pointsList.length; i++) {
        var c = await geocodePlaceJS(pointsList[i]);
        if (!c) {
            alert("Не вдалося знайти: '" + pointsList[i] + "'");
            btn.innerText = "Маршрут (автоматичний режим)";
            btn.disabled = false;
            return;
        }
        coords.push(c);
    }

    var coordsStr = coords.map(function(c) { return c.lng + "," + c.lat; }).join(";");
    try {
        var res = await fetch("https://router.project-osrm.org/route/v1/driving/" + coordsStr + "?overview=full&geometries=geojson");
        var resData = await res.json();
        if (resData.code === 'Ok') {
            var routeData = resData.routes[0];
            var distKm = (routeData.distance / 1000).toFixed(2);
            var durMin = Math.round(routeData.duration / 60);
            var labelName = "Маршрут: " + pointsList.join(" ➔ ") + " (" + distKm + " км, ~" + durMin + " хв)";
            var rLayer = L.geoJSON(routeData.geometry, { style: { color: "#d97706", weight: 4, dashArray: "8, 8" } }).addTo(map);
            rLayer.__cbrnType = 'autoRoute';
            rLayer.__cbrnLabel = labelName;
            rLayer.__cbrnPoints = routeData.geometry.coordinates.map(function(c) { return [c[1], c[0]]; });
            rLayer.bindTooltip(labelName, { permanent: true, direction: 'center', className: 'route-label' });
            attachRemovalClick(rLayer, null);
            map.fitBounds(rLayer.getBounds(), { padding: [30, 30] });
            saveMapState();
        } else {
            alert("Помилка побудови маршруту.");
        }
    } catch (err) {
        alert("Помилка: " + err);
    } finally {
        btn.innerText = "Маршрут (автоматичний режим)";
        btn.disabled = false;
    }
});

var signMap = {
    ICO_DETECT_RADIATION: ico_detect_radiation,
    ICO_DETECT_CHEMICAL: ico_detect_chemical,
    ICO_DETECT_BIOLOGICAL: ico_detect_biological,
    ICO_CBRN_POST: ico_cbrn_post,
    ICO_NUCLEAR_BLAST: ico_nuclear_blast,
    ICO_BIOLOGICAL_HAZARD_SITE: ico_biological_hazard_site,
    ICO_CHEMICAL_HAZARD_SITE: ico_chemical_hazard_site,
    ICO_RADIOACTIVE_SITE: ico_radioactive_site,
    ICO_CBRN_CONTAMINATION_AREA: ico_cbrn_contamination_area,
    ICO_CBRN_RECON_AREA: ico_cbrn_recon_area,
    ICO_DECON_AREA_SPECIAL: ico_decon_area_special,
    ICO_DECON_POINT_SPECIAL: ico_decon_point_special
};

var signSelectEl = document.getElementById('signSelect');
if (signSelectEl) {
    signSelectEl.onchange = function(e) {
        activeIcon = signMap[e.target.value] || "";
        textMode = false; ellipseMode = false; isReconMode = false; markerMode = false;
    };
}

bindClick('markerBtn', function() { clearModes(); markerMode = true; });
bindClick('reconRouteBtn', function() {
    clearModes(); isReconMode = true;
    map.pm.enableDraw('Line', { snappable: true, pathOptions: { color: '#d97706', weight: 4, dashArray: '8, 8' } });
});
bindClick('textBtn', function() { clearModes(); textMode = true; });
bindClick('ellipseBtn', function() { clearModes(); ellipseMode = true; });
bindClick('stopBtn', function() { clearModes(); if (map.pm.globalRemovalModeEnabled()) map.pm.toggleGlobalRemovalMode(); });
bindClick('deleteModeBtn', function() { clearModes(); map.pm.toggleGlobalRemovalMode(); });

map.on('pm:create', function(e) {
    var layer = e.layer;
    if (e.shape === 'Line') {
        layer.__cbrnType = 'route';
        var latlngs = layer.getLatLngs(), totalDist = 0;
        for (var i = 0; i < latlngs.length - 1; i++) totalDist += latlngs[i].distanceTo(latlngs[i + 1]);
        var labelTxt = "Маршрут розвідки: " + (totalDist / 1000).toFixed(2) + " км";
        layer.__cbrnLabel = labelTxt;
        layer.setStyle({ color: '#d97706', weight: 4, dashArray: '8, 8' });
        layer.bindTooltip(labelTxt, { permanent: true, direction: 'center', className: 'route-label' });
    } else if (e.shape === 'Circle') {
        layer.__cbrnType = 'circle';
        var radius = layer.getRadius();
        var rTxt = radius >= 1000 ? (radius / 1000).toFixed(2) + ' км' : Math.round(radius) + ' м';
        layer.__cbrnLabel = "Радіус: " + rTxt;
        layer.bindTooltip(layer.__cbrnLabel, { permanent: true, direction: 'center', className: 'route-label' });
        layer.on('pm:change', function(ev) {
            var newR = ev.layer.getRadius();
            var newTxt = newR >= 1000 ? (newR / 1000).toFixed(2) + ' км' : Math.round(newR) + ' м';
            ev.layer.__cbrnLabel = "Радіус: " + newTxt;
            if (ev.layer.getTooltip()) ev.layer.setTooltipContent(ev.layer.__cbrnLabel);
            saveMapState();
        });
    } else if (e.shape === 'Polygon' || e.shape === 'Rectangle') {
        layer.__cbrnType = 'polygon';
    }
    attachRemovalClick(layer, null);
    saveMapState();
});

bindClick('applyMeteoBtn', function() {
    var windFromDeg = parseFloat(document.getElementById('windInput').value) || 0;
    var windSpeed = parseFloat(document.getElementById('windSpeedInput').value) || 0;
    var blowToDeg = (windFromDeg + 180) % 360;
    document.getElementById('arrow').style.transform = 'rotate(' + blowToDeg + 'deg)';
    document.getElementById('degInfo').innerText = windFromDeg + '°';
    document.getElementById('speedInfo').innerText = windSpeed + ' м/с';
});

bindClick('printBtn', function() { window.print(); });

map.on('click', function(e) {
    var lat = e.latlng.lat, lng = e.latlng.lng;
    if (window.parent && window.parent.document) {
        var targetBox = window.parent.document.getElementById('pythonCoordBox');
        if (targetBox) targetBox.innerHTML = "📍 " + lat.toFixed(5) + " , " + lng.toFixed(5);
    }

    if (!activeIcon && !textMode && !ellipseMode && !isReconMode && !markerMode) {
        if (map.pm.globalRemovalModeEnabled()) return;
        submitClickedCoordinates(lat, lng);
        return;
    }

    if (markerMode) {
        var standardMarker = L.marker(e.latlng).addTo(map);
        standardMarker.__cbrnType = 'sign';
        standardMarker.__cbrnIcon = '';
        standardMarker.bindTooltip("📍 " + lat.toFixed(5) + " , " + lng.toFixed(5), { direction: 'top', offset: [0, -10] });
        attachRemovalClick(standardMarker, null);
        saveMapState();
        markerMode = false;
        return;
    }

    if (activeIcon) {
        var m = L.marker(e.latlng, { icon: L.icon({ iconUrl: activeIcon, iconSize: [32, 32], iconAnchor: [16, 16] }) }).addTo(map);
        m.__cbrnType = 'sign';
        m.__cbrnIcon = activeIcon;
        attachRemovalClick(m, null);
        saveMapState();
        return;
    }

    if (textMode) {
        var txt = prompt("Введіть оперативно-тактичний підпис:");
        if (txt) {
            var tm = L.marker(e.latlng, {
                icon: L.divIcon({ className: 'leaflet-div-icon', html: "<span class='cbrn-military-lbl' style='font-size:13px;'>" + txt + "</span>" })
            }).addTo(map);
            tm.__cbrnType = 'text';
            tm.__cbrnText = txt;
            attachRemovalClick(tm, null);
            saveMapState();
        }
        return;
    }

    if (ellipseMode) {
        var inputL = prompt("Введіть загальну довжину зони розповсюдження L (у метрах):", "4000");
        if (!inputL) return;
        var totalLength = parseFloat(inputL);
        if (isNaN(totalLength) || totalLength <= 0) return;

        var rX = totalLength / 2.0;
        var windFromDeg = parseFloat(document.getElementById('windInput').value) || 0;
        var windSpeed = parseFloat(document.getElementById('windSpeedInput').value) || 0;
        var widthFactor = windSpeed <= 1.5 ? 0.40 : (windSpeed <= 4.0 ? 0.25 : 0.15);
        var rY = rX * widthFactor;

        var shapes = [
            { radiusX: rX * 1.0, radiusY: rY * 1.0, level: "AEGL-1", color: "#ffcc00", opacity: 0.25 },
            { radiusX: rX * 0.6, radiusY: rY * 0.6, level: "AEGL-2", color: "#ff9900", opacity: 0.40 },
            { radiusX: rX * 0.3, radiusY: rY * 0.3, level: "AEGL-3", color: "#cc0000", opacity: 0.65 }
        ];
        renderAeglGroup(e.latlng, shapes, windFromDeg, windSpeed);
        clearModes();
    }
});

function renderAeglGroup(ellipseCenter, shapes, windFromDeg, windSpeed) {
    shapes.sort(function(a, b) { return b.radiusX - a.radiusX; });
    var blowToRad = ((windFromDeg + 180) % 360) * Math.PI / 180.0;
    var cosLat = Math.cos(ellipseCenter.lat * Math.PI / 180.0);

    shapes.forEach(function(s) {
        var points = [];
        for (var i = 0; i <= 64; i++) {
            var angle = (i / 64.0) * 2.0 * Math.PI;
            var x = s.radiusY * Math.cos(angle);
            var y = s.radiusX * Math.sin(angle);
            var rotatedDx = x * Math.cos(blowToRad) + (y + s.radiusX) * Math.sin(blowToRad);
            var rotatedDy = -x * Math.sin(blowToRad) + (y + s.radiusX) * Math.cos(blowToRad);
            points.push([ellipseCenter.lat + rotatedDy / 111320.0, ellipseCenter.lng + rotatedDx / (111320.0 * cosLat)]);
        }
        var poly = L.polygon(points, { color: 'black', weight: 1, fillColor: s.color, fillOpacity: s.opacity }).addTo(map);
        var infoTxt = "<b>" + s.level + "</b><br>Довжина зони: " + Math.round(s.radiusX * 2) + " м<br>Ширина: " + Math.round(s.radiusY * 2) + " м<br>Вітер (звідки): " + windFromDeg + "°, " + windSpeed + " м/с";
        poly.__cbrnType = 'polygon';
        poly.__cbrnLabel = infoTxt;
        poly.bindTooltip(infoTxt, { permanent: false, direction: 'center' });
        attachRemovalClick(poly, null);
    });
    saveMapState();
}

function restoreMapObjects(objects) {
    if (!Array.isArray(objects)) return;
    objects.forEach(function(obj) {
        try {
            if (obj.type === 'circle') {
                var cLayer = L.circle([obj.lat, obj.lng], {
                    radius: obj.radius, color: obj.color || '#d97706',
                    fillColor: obj.fillColor || '#FFD600',
                    fillOpacity: obj.fillOpacity !== undefined ? obj.fillOpacity : 0.35,
                    weight: obj.weight || 4
                }).addTo(map);
                cLayer.__cbrnType = 'circle';
                cLayer.__cbrnLabel = obj.label || '';
                if (cLayer.__cbrnLabel) cLayer.bindTooltip(cLayer.__cbrnLabel, { permanent: true, direction: 'center', className: 'route-label' });
                cLayer.on('pm:change', function(ev) {
                    var newR = ev.layer.getRadius();
                    ev.layer.__cbrnLabel = newR >= 1000 ? 'Радіус: ' + (newR / 1000).toFixed(2) + ' км' : 'Радіус: ' + Math.round(newR) + ' м';
                    if (ev.layer.getTooltip()) ev.layer.setTooltipContent(ev.layer.__cbrnLabel);
                    saveMapState();
                });
                attachRemovalClick(cLayer, null);
            } else if (obj.type === 'polygon') {
                var pLayer = L.polygon(obj.points || [], {
                    color: obj.color || 'black', weight: obj.weight || 1,
                    fillColor: obj.fillColor || '#FFD600',
                    fillOpacity: obj.fillOpacity !== undefined ? obj.fillOpacity : 0.35
                }).addTo(map);
                pLayer.__cbrnType = 'polygon';
                pLayer.__cbrnLabel = obj.label || '';
                if (pLayer.__cbrnLabel) pLayer.bindTooltip(pLayer.__cbrnLabel, { permanent: false, direction: 'center' });
                attachRemovalClick(pLayer, null);
            } else if (obj.type === 'route' || obj.type === 'autoRoute') {
                var rRestored = L.polyline(obj.points || [], {
                    color: obj.color || '#d97706', weight: obj.weight || 4, dashArray: obj.dashArray || '8, 8'
                }).addTo(map);
                rRestored.__cbrnType = obj.type;
                rRestored.__cbrnLabel = obj.label || '';
                if (rRestored.__cbrnLabel) rRestored.bindTooltip(rRestored.__cbrnLabel, { permanent: true, direction: 'center', className: 'route-label' });
                if (obj.type === 'autoRoute') rRestored.__cbrnPoints = obj.points || [];
                attachRemovalClick(rRestored, null);
            } else if (obj.type === 'sign') {
                var sRestored = obj.icon
                    ? L.marker([obj.lat, obj.lng], { icon: L.icon({ iconUrl: obj.icon, iconSize: obj.size || [32, 32], iconAnchor: [16, 16] }) }).addTo(map)
                    : L.marker([obj.lat, obj.lng]).addTo(map);
                if (!obj.icon) {
                    sRestored.bindTooltip("📍 " + Number(obj.lat).toFixed(5) + " , " + Number(obj.lng).toFixed(5), { direction: 'top', offset: [0, -10] });
                }
                sRestored.__cbrnType = 'sign';
                sRestored.__cbrnIcon = obj.icon || '';
                attachRemovalClick(sRestored, null);
            } else if (obj.type === 'text') {
                var tRestored = L.marker([obj.lat, obj.lng], {
                    icon: L.divIcon({ className: 'leaflet-div-icon', html: "<span class='cbrn-military-lbl' style='font-size:13px;'>" + obj.text + "</span>" })
                }).addTo(map);
                tRestored.__cbrnType = 'text';
                tRestored.__cbrnText = obj.text || '';
                attachRemovalClick(tRestored, null);
            }
        } catch (restoreErr) {
            console.warn("Помилка відновлення об'єкта карти:", restoreErr);
        }
    });
}

restoreMapObjects(SAVED_MAP_OBJECTS);

var viewSyncTimer = null;
var isRestoringView = true;

map.whenReady(function() {
    setTimeout(function() { isRestoringView = false; }, 250);
});

map.on('moveend zoomend', function() {
    if (isRestoringView) return;

    var c = map.getCenter();
    var z = map.getZoom();
    var viewPayload = { center: [Number(c.lat.toFixed(5)), Number(c.lng.toFixed(5))], zoom: z };

    try {
        sessionStorage.setItem('cbrn_map_view', JSON.stringify(viewPayload));
    } catch (e) {}

    clearTimeout(viewSyncTimer);
    viewSyncTimer = setTimeout(function() {
        syncParentQueryParams({
            view_lat: viewPayload.center[0].toString(),
            view_lng: viewPayload.center[1].toString(),
            view_zoom: viewPayload.zoom.toString()
        });
    }, 200);
});
</script>
</body>
</html>
"""

replacements = {
    "__POINTS_JSON__": points_json,
    "__MAP_OBJECTS_JSON__": map_objects_json,
    "__MAP_VIEW_JSON__": map_view_json,
    "__SRC_BIOLOGICAL_HAZARD_SITE__": SRC_BIOLOGICAL_HAZARD_SITE,
    "__SRC_CBRN_CONTAMINATION_AREA__": SRC_CBRN_CONTAMINATION_AREA,
    "__SRC_CBRN_POST__": SRC_CBRN_POST,
    "__SRC_CBRN_RECON_AREA__": SRC_CBRN_RECON_AREA,
    "__SRC_CHEMICAL_HAZARD_SITE__": SRC_CHEMICAL_HAZARD_SITE,
    "__SRC_DECON_AREA_SPECIAL__": SRC_DECON_AREA_SPECIAL,
    "__SRC_DECON_POINT_SPECIAL__": SRC_DECON_POINT_SPECIAL,
    "__SRC_DETECT_BIOLOGICAL__": SRC_DETECT_BIOLOGICAL,
    "__SRC_DETECT_CHEMICAL__": SRC_DETECT_CHEMICAL,
    "__SRC_DETECT_RADIATION__": SRC_DETECT_RADIATION,
    "__SRC_NUCLEAR_BLAST__": SRC_NUCLEAR_BLAST,
    "__SRC_RADIOACTIVE_SITE__": SRC_RADIOACTIVE_SITE,
}

rendered_html = html_map_template
for placeholder, value in replacements.items():
    rendered_html = rendered_html.replace(placeholder, value)

with col_map:
    components.html(rendered_html, height=720, scrolling=False)
