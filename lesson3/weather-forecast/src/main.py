import json
from datetime import datetime
from pathlib import Path

import flet as ft
import requests

# ===== 設定（URL・色・対応表） =====

# 気象庁API
AREA_URL = "https://www.jma.go.jp/bosai/common/const/area.json"
FORECAST_URL = "https://www.jma.go.jp/bosai/forecast/data/forecast/{}.json"

# アプリの配色設定
BACKGROUND = ft.Colors.BLUE_GREY_50
COLOR_SCHEME = ft.Colors.TEAL
FONT_COLOR = ft.Colors.BLACK_87
SUB_FONT_COLOR = ft.Colors.GREY_700 
BORDER_COLOR = ft.Colors.GREY_300
HEADER_BG = ft.Colors.WHITE
SURFACE = ft.Colors.WHITE

# 天気コード → アイコン・天気名 の対応表（気象庁の予報ページと同じもの）
with open(Path(__file__).parent / "assets" / "weather_codes.json", encoding="utf-8") as f:
    WEATHER_CODES = json.load(f)

WEEKDAYS = "月火水木金土日"

# 週間予報の信頼度（気象庁の説明）
RELIABILITY_TEXT = {
    "A": "A（確度が高い）",
    "B": "B（確度がやや高い）",
    "C": "C（確度がやや低い）",
}

# ===== データ：取得と取り出し =====

def fetch_json(url):
    """URLからJSONを取得する。失敗したらNoneを返す。"""
    try:
        response = requests.get(url, timeout=10)
        response.raise_for_status()  # 404などのときは例外にする
        return response.json()
    except (requests.RequestException, ValueError):
        return None

# ===== 表示：画面の部品を作る =====

def format_date(iso_text):
    """ISO形式の日時（2026-12-16T00:00:00+09:00）を「12/16（水）」にする"""
    date = datetime.fromisoformat(iso_text)
    return f"{date.month}/{date.day}（{WEEKDAYS[date.weekday()]}）"

def build_day_card(day, weather_code, temp_min, temp_max, pop, reliability):
    """1日分の予報を Card にする"""
    date = datetime.fromisoformat(day)
    info = WEATHER_CODES.get(weather_code)
    if info is None:  # 対応表にないコード（念のため）
        icon = ft.Icon(ft.Icons.HELP_OUTLINE, size=56)
        weather_text = "不明"
    else:
        icon = ft.Image(src=f"weather/{info['icon']}", width=56, height=56)
        weather_text = info["text"]

    return ft.Card(
        content=ft.Container(
            ft.Column(
                [
                    ft.Text(format_date(day), size=14, weight=ft.FontWeight.BOLD),
                    icon,
                    ft.Text(weather_text, size=13),
                    ft.Row(
                        [
                            ft.Text(f"{temp_min or '--'}℃", color=ft.Colors.BLUE),
                            ft.Text("/"),
                            ft.Text(f"{temp_max or '--'}℃", color=ft.Colors.RED),
                        ],
                        alignment=ft.MainAxisAlignment.CENTER,
                    ),
                    ft.Text(f"降水確率 {pop or '--'}%", size=12, color=SUB_FONT_COLOR),
                ],
                horizontal_alignment=ft.CrossAxisAlignment.CENTER,
                spacing=6,
            ),
            padding=12,
        ),
        col={"xs": 6, "sm": 4, "lg": 3},  # 画面幅で1行に並ぶ枚数が変わる
        # マウスを乗せると説明が出る（近い日は信頼度が発表されないので --）
        tooltip=(
            f"信頼度：{RELIABILITY_TEXT.get(reliability, '--')}\n"
            "降水確率：1mm以上の雨か雪が降る確率"
        ),
    )

def build_week_cards(forecast):
    """週間予報（forecast[1]）から7日分のカードを ResponsiveRow に並べる"""
    week = forecast[1]["timeSeries"]
    days = week[0]["timeDefines"]
    weather = week[0]["areas"][0]  # 天気コード・降水確率
    temps = week[1]["areas"][0]    # 最低・最高気温
    cards = []
    for i, day in enumerate(days):
        cards.append(
            build_day_card(
                day,
                weather["weatherCodes"][i],
                temps["tempsMin"][i],
                temps["tempsMax"][i],
                weather["pops"][i],
                weather["reliabilities"][i],
            )
        )
    return ft.ResponsiveRow(cards, spacing=12, run_spacing=12)

def build_detail(forecast):
    """3日間の予報（forecast[0]）から、天気の文章・風・波を日ごとに並べる"""
    series = forecast[0]["timeSeries"][0]
    area = series["areas"][0]
    rows = [ft.Text(f"今日から3日間の詳細（{area['area']['name']}）", size=16, color=FONT_COLOR, weight=ft.FontWeight.BOLD)]
    for i, day in enumerate(series["timeDefines"]):
        rows.append(ft.Text(format_date(day), size=14, color=FONT_COLOR, weight=ft.FontWeight.BOLD))
        rows.append(ft.Text(f"天気：{area['weathers'][i]}", size=13, color=SUB_FONT_COLOR))
        rows.append(ft.Text(f"風：{area['winds'][i]}", size=13, color=SUB_FONT_COLOR))
        if "waves" in area:  # 海のない県には波の予報がない
            rows.append(ft.Text(f"波：{area['waves'][i]}", size=13, color=SUB_FONT_COLOR))
    return ft.Column(rows, spacing=4)

def build_region_list(area_data, on_selsect):# eへ
    """地方ごとの ExpansionTile の中に、府県の ListTile を並べる"""
    region_tiles = []
    for center_code, center in area_data["centers"].items():
        office_tiles = []
        for office_code in center["children"]:
            office = area_data["offices"][office_code]
            office_tiles.append(
                ft.ListTile(
                    title=ft.Text(office["name"], size=14),
                    subtitle=ft.Text(office_code, size=11),
                    dense=True,
                    data=office_code,
                    on_click=on_selsect# 作って置く
                )
            )
        region_tiles.append(
            ft.ExpansionTile(
                title=ft.Text(center["name"], size=14, weight=ft.FontWeight.BOLD),
                subtitle=ft.Text(center_code, size=11),
                controls=office_tiles,
                dense=True,
            )
        )
    return region_tiles

# ===== アプリ：画面の組み立てと、押したときの動き =====

def main(page: ft.Page): 
    page.title = "週間天気予報"
    page.window.width = 1240
    page.window.height = 760
    page.window.min_width = 840
    page.window.min_height = 540
    page.padding = 0
    page.bgcolor = BACKGROUND
    page.theme = ft.Theme(color_scheme_seed=COLOR_SCHEME, use_material3=True)

    # 予報を表示する場所（メイン領域の中身）
    forecast_view = ft.Column(
        [ft.Text("左のリストから地域を選んでください", color=FONT_COLOR)]
    )
    selected = {"tile": None}  # いま選ばれている ListTile

    def reload_forecast(e):
        """メニューの「再読み込み」が押されたとき：同じ府県の予報を取り直す"""
        if selected["tile"] is None:  # まだ地域を選んでいないときは何もしない
            return
        show_forecast()

    # reload_button = ft.Button("再読み込み", icon=ft.Icons.REFRESH, on_click=reload_forecast)

    def show_error(message):
        """画面の下に SnackBar でエラーを知らせる"""
        page.show_dialog(ft.SnackBar(ft.Text(message)))

    def show_forecast():
        """選ばれている府県の予報を取得して、メイン領域に表示する"""
        tile = selected["tile"]
        office_code = tile.data
        office_name = tile.title.value

        # 取得が終わるまで、読み込み中の表示を出しておく
        forecast_view.controls = [
            ft.Row(
                [
                    ft.ProgressRing(width=24, height=24),
                    ft.Text(f"{office_name}の予報を読み込み中…", color=FONT_COLOR),
                ]
            )
        ]
        page.update()

        forecast = fetch_json(FORECAST_URL.format(office_code))

        if forecast is None:
            forecast_view.controls = [
                ft.Text(f"{office_name}の予報を取得できませんでした", color=ft.Colors.RED),
            ]
            show_error(f"{office_name}の予報を取得できませんでした")

        else:
            report_time = datetime.fromisoformat(forecast[0]["reportDatetime"])

            # タブで切り替える中身（0：週間予報、1：3日間の詳細）
            panels = [build_week_cards(forecast), build_detail(forecast)]
            tab_panel = ft.Container(panels[0], padding=ft.Padding.only(top=12))

            def switch_tab(e):
                """タブが押されたとき：下に出す中身を入れ替える"""
                tab_panel.content = panels[int(e.data)]
                page.update()

            forecast_view.controls = [
                ft.Text(f"{office_name}の天気予報", size=20, color=FONT_COLOR, weight=ft.FontWeight.BOLD),
                ft.Text(
                    f"{report_time:%Y年%m月%d日 %H時} {forecast[0]['publishingOffice']} 発表",
                    size=12,
                    color=SUB_FONT_COLOR,
                ),
                ft.Tabs(
                    length=2,
                    selected_index=0,
                    on_change=switch_tab,
                    content=ft.TabBar(
                        tabs=[
                            ft.Tab(label="週間予報", icon=ft.Icons.CALENDAR_MONTH),
                            ft.Tab(label="今日から3日間の詳細", icon=ft.Icons.ARTICLE),
                        ],
                    ),
                ),
                tab_panel,
            ]
        page.update()

    def select_office(e):# on_click 
        """府県の ListTile が押されたとき：強調して、その府県の予報を表示する"""
        tile = e.control
        if selected["tile"] is not None:
            selected["tile"].selected = False
        tile.selected = True
        selected["tile"] = tile
        show_forecast()

        
    # 地域リストを取得（centers：地方、offices：府県）
    area_data = fetch_json(AREA_URL)
    if area_data is None:
        print("地域リストを取得できませんでした")
        region_list = [ft.Text("地域リストを取得できませんでした", color=ft.Colors.RED)]

    else:
        print(f"地方：{len(area_data['centers'])}件、府県：{len(area_data['offices'])}件")
        region_list = build_region_list(area_data, select_office)

    # ヘッダー（AppBar）：右上のメニューに「再読み込み」
    page.appbar = ft.AppBar(
        leading=ft.Container(
            ft.Icon(ft.CupertinoIcons.SUN_HAZE_FILL, size=24),
            padding=8,
            margin=8,
            border_radius=8,
            bgcolor=COLOR_SCHEME,
        ),
        title=ft.Text("週間天気予報", size=20, color=FONT_COLOR, weight=ft.FontWeight.BOLD),
        bgcolor=HEADER_BG,
        actions=[
            ft.PopupMenuButton(
                items=[
                    ft.PopupMenuItem(
                        content="再読み込み",
                        icon=ft.Icons.REFRESH,
                        on_click=reload_forecast,
                    ),
                ],
            ),
        ],
    )
    # header = ft.Container(
    #     bgcolor=HEADER_BG,
    #     padding=ft.Padding.symmetric(vertical=12, horizontal=24),
    #     border=ft.Border.only(bottom=ft.BorderSide(1, BORDER_COLOR)),
    #     content=ft.Row(
    #         [
    #             ft.Container(
    #                 ft.Icon(ft.CupertinoIcons.SUN_HAZE_FILL, size=24),
    #                 padding=8,
    #                 border_radius=8,
    #                 bgcolor=COLOR_SCHEME,
    #             ),
    #             ft.Container(
    #                 ft.Text("週間天気予報", size=20, color=FONT_COLOR, weight=ft.FontWeight.BOLD, expand=True),
    #                 ),
    #         ]
    #     )

    # )

    sidebar = ft.Container(
        ft.Column(
            [
                ft.Container(ft.Text("地域を選択", size=18, color=FONT_COLOR, weight=ft.FontWeight.BOLD)),
                *region_list,
                # ft.Dropdown(
                #     label="地方",
                #     value="hogehoge",
                #     dense=True,
                #     text_size=12,
                # )
            ]
        ),
        padding=16,
        bgcolor=SURFACE,
        border=ft.Border.all(1, BORDER_COLOR),
        border_radius=8,
    )

    main_section = ft.Container(
        forecast_view,
        padding=16,
    )

    content = ft.ResponsiveRow(
        [
            ft.Container(sidebar, col={"xs": 12, "md": 4, "lg": 2}),
            ft.Container(main_section, col={"xs": 12, "md": 8, "lg": 9}),
        ],
        spacing=18,
        run_spacing=16,
        vertical_alignment=ft.CrossAxisAlignment.START,
    )



    page.add(
        ft.Column(
            [
                # header,
                ft.Container(
                    ft.Column(
                        [content],
                        scroll=ft.ScrollMode.AUTO
                    ),
                    expand=True,
                    padding=ft.Padding.all(18),
                )
            ],
            expand=True,
            spacing=0,
        )
    )
    if area_data is None:
        show_error("地域リストを取得できませんでした。通信状態を確認して、アプリを起動し直してください。")


if __name__ == "__main__":
    ft.run(main)
