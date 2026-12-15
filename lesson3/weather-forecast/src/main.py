from datetime import datetime

import flet as ft
import requests

# 気象庁API
AREA_URL = "https://www.jma.go.jp/bosai/common/const/area.json"
FORECAST_URL = "https://www.jma.go.jp/bosai/forecast/data/forecast/{}.json"

# アプリの配色設定
BACKGROUND = ft.Colors.BLUE_GREY_50
COLOR_SCHEME = ft.Colors.TEAL
FONT_COLOR = ft.Colors.BLACK_87
BORDER_COLOR = ft.Colors.GREY_300
HEADER_BG = ft.Colors.WHITE
SURFACE = ft.Colors.WHITE

def fetch_json(url):
    """URLからJSONを取得する。失敗したらNoneを返す。"""
    try:
        response = requests.get(url, timeout=10)
        response.raise_for_status()  # 404などのときは例外にする
        return response.json()
    except (requests.RequestException, ValueError):
        return None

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

    def select_office(e):# on_click 
        """府県の ListTile が押されたとき：強調して、その府県の予報を取得する"""
        tile = e.control
        if selected["tile"] is not None:
            selected["tile"].selected = False
        tile.selected = True
        selected["tile"] = tile

        office_code = tile.data
        office_name = tile.title.value
        forecast = fetch_json(FORECAST_URL.format(office_code))

        if forecast is None:
            forecast_view.controls = [
                ft.Text(f"{office_name}の予報を取得できませんでした", color=ft.Colors.RED)
            ]
        else:
            report_time = datetime.fromisoformat(forecast[0]["reportDatetime"])
            forecast_view.controls = [
                ft.Text(f"{office_name}の天気予報", size=20, color=FONT_COLOR, weight=ft.FontWeight.BOLD),
                ft.Text(
                    f"{report_time:%Y年%m月%d日 %H時} {forecast[0]['publishingOffice']} 発表",
                    size=12,
                    color=ft.Colors.GREY_700,
                ),
            ]
        page.update()

    # 地域リストを取得（centers：地方、offices：府県）
    area_data = fetch_json(AREA_URL)
    if area_data is None:
        print("地域リストを取得できませんでした")
        region_list = [ft.Text("地域リストを取得できませんでした", color=ft.Colors.RED)]

    else:
        print(f"地方：{len(area_data['centers'])}件、府県：{len(area_data['offices'])}件")
        region_list = build_region_list(area_data, select_office)


    header = ft.Container(
        bgcolor=HEADER_BG,
        padding=ft.Padding.symmetric(vertical=12, horizontal=24),
        border=ft.Border.only(bottom=ft.BorderSide(1, BORDER_COLOR)),
        content=ft.Row(
            [
                ft.Container(
                    ft.Icon(ft.CupertinoIcons.SUN_HAZE_FILL, size=24),
                    padding=8,
                    border_radius=8,
                    bgcolor=COLOR_SCHEME,
                ),
                ft.Container(
                    ft.Text("週間天気予報", size=20, color=FONT_COLOR, weight=ft.FontWeight.BOLD, expand=True),
                    ),
            ]
        )

    )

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
                header,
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


if __name__ == "__main__":
    ft.run(main)
