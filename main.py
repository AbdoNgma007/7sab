from flet import *
from typing_extensions import Literal
from datetime import datetime
import flet_permission_handler as fph
import flet_webview as fwv
import asyncio
import sqlite3
import sys
import os
import getpass
import platform
import webbrowser

DIR_BASE = None
DIR_APPDATA = None
URL = None

if platform.system().lower() == "windows":

    if getattr(sys, "frozen", False):
        DIR_BASE = sys._MEIPASS
    else:
        DIR_BASE = os.path.dirname(os.path.abspath(__file__))

    DIR_APPDATA = os.path.join( f"C:\\Users\\{getpass.getuser()}\\AppData\\Local", "7sab" )

else:

    DIR_APPDATA = os.path.join( "/storage/emulated/0/", "7sab" )

DIR_DATABASE = os.path.join( DIR_APPDATA, "database" )

def navigation(page, index: int):
    async def handel_route(event):
        if event.control.selected_index == 0 :
            await page.push_route("/")
        elif event.control.selected_index == 1:
            await page.push_route("/history")
        elif event.control.selected_index == 2:
            await page.push_route("/about")
    return NavigationBar(
        selected_index=index,
        on_change=handel_route,
        destinations=[
            NavigationBarDestination(Icons.HOME, "حساب اليوم"),
            NavigationBarDestination(Icons.HISTORY, "جميع الحسابات"),
            NavigationBarDestination(Icons.HELP, "حول"),
        ]
    )

def createCustomAppBar(page, route, title):
    return AppBar(
        center_title = True,
        title = Text(
            title,
            size=14,
            font_family="font",
            color="white"
        ),
        leading=Container(
            content=Icon(Icons.ARROW_BACK, size=20, color="white"),
            on_click=lambda e: asyncio.create_task(page.push_route(route))
        )
    )

class Database:

    def __init__(self) -> None:
        self.__createTable()

    def __connect(self):
        connect = sqlite3.connect(os.path.join(DIR_DATABASE, "data.sqlite3"))
        cursor = connect.cursor()
        return connect, cursor

    def __createTable(self):
        sql = """
        CREATE TABLE IF NOT EXISTS record_days(
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            order_value FLOAT NOT NULL,
            order_date DATE NOT NULL,
            type_payment TEXT NOT NULL
        );
        """
        connect, cursor = self.__connect()
        cursor.executescript(sql)
        cursor.close()
        connect.close()

    def select(self, sql, *args):
        connect, cursor = self.__connect()
        cursor.execute(sql, args)
        data = cursor.fetchall()
        cursor.close()
        connect.close()
        return data

    def commend(self, sql, *args):
        connect, cursor = self.__connect()
        cursor.execute(sql, args)
        _id = cursor.lastrowid
        connect.commit()
        cursor.close()
        connect.close()
        return _id

class Home( View ):

    def __init__(self, page):
        super(Home, self).__init__()
        self.__page = page
        self.navigation_bar = navigation(self.__page, 0)
        self.padding = Padding.symmetric(horizontal=20, vertical=35)
        self.db = Database()
        self.data = self.db.select(
            "SELECT id, order_value, type_payment FROM record_days WHERE order_date=?",
            datetime.now().strftime("%Y-%m-%d")
        )
        self.total = self.db.select(
            "SELECT SUM(order_value) FROM record_days WHERE order_date=?",
            datetime.now().strftime("%Y-%m-%d")
        )
        self.total_wallet = self.db.select(
            "SELECT SUM(order_value) FROM record_days WHERE order_date=? AND type_payment='wallet'",
            datetime.now().strftime("%Y-%m-%d")
        )

        if self.total[0][0]:
            self.total = self.total[0][0]
        else:
            self.total = 0

        if self.total_wallet[0][0]:
            self.total_wallet = self.total_wallet[0][0]
        else:
            self.total_wallet = 0

        self.c_listview = ListView(
            scroll=ScrollMode.HIDDEN, 
            expand=True, 
            auto_scroll=True,
            controls=[
                self.cardOrder(order_value, type_payment, _id)
                for _id, order_value, type_payment in self.data
            ],
        )
        self.c_input_value = TextField(
            label="ادخل قيمة الوردر",
            hint_text="0.0",
            expand=True,
            text_align=TextAlign.CENTER,
            rtl=True,
            keyboard_type=KeyboardType.NUMBER,
        )
        self.c_type_payment = Dropdown(
            "cash",
            options=[
                DropdownOption(key="cash", text="cash"),
                DropdownOption(key="wallet", text="wallet"),
            ],
        )
        self.c_text_orders = Text(f"{len(self.data)}", weight=FontWeight.BOLD, size=26, color=Colors.ORANGE_500, font_family="font")
        self.c_text_total = Text(f"{float(self.total)}", weight=FontWeight.BOLD, size=45, color=Colors.GREEN_500, font_family="font")
        self.c_text_wallet = Text(f"{float(self.total_wallet)}", weight=FontWeight.BOLD, size=26, color=Colors.RED_500, font_family="font")
        self.controls = [
            Row(
                spacing=5,
                alignment=MainAxisAlignment.SPACE_AROUND,
                controls=[
                    Column(
                        spacing=5,
                        horizontal_alignment=CrossAxisAlignment.CENTER,
                        alignment=MainAxisAlignment.END,
                        controls=[
                            self.c_text_orders,
                            Text("الطلبات", weight=FontWeight.BOLD, color=Colors.ORANGE_500, font_family="font"),
                        ],
                    ),
                    Column(
                        spacing=5,
                        horizontal_alignment=CrossAxisAlignment.CENTER,
                        alignment=MainAxisAlignment.START,
                        margin=Margin.only(bottom=30),
                        controls=[
                            self.c_text_total,
                            Text("جــــنـــيــــة", weight=FontWeight.BOLD, size=25, color=Colors.GREEN_500, font_family="font"),
                        ],
                    ),
                    Column(
                        spacing=5,
                        horizontal_alignment=CrossAxisAlignment.CENTER,
                        alignment=MainAxisAlignment.END,
                        controls=[
                            self.c_text_wallet,
                            Text("محفظة", weight=FontWeight.BOLD, color=Colors.RED_500, font_family="font"),
                        ],
                    ),
                ],
            ),

            self.c_listview,

            Container(
                padding=20,
                border_radius=10,
                width=self.__page.width,
                bgcolor=Colors.with_opacity(.05, Colors.GREY),
                content=Column(
                    spacing=20,
                    horizontal_alignment=CrossAxisAlignment.CENTER,
                    controls=[
                        Row(
                            controls=[
                                self.c_type_payment,
                                self.c_input_value,
                            ],
                        ),
                        Button(
                            Container(
                                padding=20,
                                content=Row(
                                    alignment=MainAxisAlignment.CENTER,
                                    controls=[
                                        Icon(Icons.ADD, color=Colors.GREEN, size=25),
                                        Text("اضافة طلب جديد", size=16)
                                    ]
                                ),
                                on_click=self.add_value
                            ),
                        ),
                    ],
                ),
            )
        ]

    def updateDetails(self, order_value, type_payment):
        orders = int(self.c_text_orders.value) + 1
        total = float(self.c_text_total.value) + float(order_value)
        wallet = float(self.c_text_wallet.value) + float(order_value)

        self.c_text_orders.value = str(orders)
        self.c_text_total.value = str(total)

        if type_payment == "wallet":
            self.c_text_wallet.value = str(wallet)
        
    def cardOrder(self, order_value, type_payment: Literal["cash", "wallet"], _id: int):
        c_value = Text(f"{float(order_value)}", size=25, weight=FontWeight.W_400)
        return Container(
            padding=10,
            on_click=lambda e: self.removeOrder(e, _id, c_value, type_payment),
            ink=True,
            content=Column(
                spacing=5,
                horizontal_alignment=CrossAxisAlignment.CENTER,
                controls=[
                    Row(
                        spacing=0,
                        alignment=MainAxisAlignment.SPACE_BETWEEN,
                        controls=[
                            Icon(
                                Icons.WALLET if type_payment == "wallet" else Icons.ATTACH_MONEY_OUTLINED,
                                color=Colors.GREEN if type_payment == "cash" else Colors.BLUE
                            ),
                            Row(
                                [
                                    Text("ج.م.", size=16),
                                    c_value,
                                ], spacing=5
                            ),
                        ],
                    ),
                    Divider(expand=True, height=2)
                ],
            )
        )

    def add_value(self, event):
        order_value = self.c_input_value.value
        order_date = datetime.now().strftime("%Y-%m-%d")
        type_payment = self.c_type_payment.value

        if not order_value:
            alert = AlertDialog(
                title=Text("😏", text_align=TextAlign.CENTER),
                content=Text("انت لم تدخل قيمة ؟", text_align=TextAlign.CENTER),
            )
            self.__page.show_dialog(alert)
            return
        
        _id = self.db.commend(
            "INSERT INTO record_days( order_value, order_date, type_payment ) VALUES( ?, ?, ? )",
            order_value, order_date, type_payment
        )

        self.updateDetails(order_value, type_payment)

        self.c_listview.controls.append( self.cardOrder(order_value, type_payment, _id) )

        self.c_input_value.value = ''

    def removeOrder(self, event, _id, control, type_payment):
        
        def __remove_order():

            self.c_listview.controls.remove(event.control) 
            # self.c_listview.update()

            self.db.commend("DELETE FROM record_days WHERE id=?", _id)

            orders = int(self.c_text_orders.value) - 1
            total = float(self.c_text_total.value) - float(control.value)
            wallet = float(self.c_text_wallet.value) - float(control.value)

            if type_payment == "wallet":
                self.c_text_wallet.value = str(wallet)

            self.c_text_orders.value = str(orders)
            self.c_text_total.value = str(total)

            self.__page.update()

            self.__page.pop_dialog()



        alert = AlertDialog(
            modal=True,
            title=Text("عملية"),
            content=Text("هل تريد بالفعل حذف هذا الطلب ؟"),
            actions=[
                TextButton("Yes", on_click=lambda e: __remove_order()),
                TextButton("No", on_click=lambda e: self.__page.pop_dialog()),
            ],
            actions_alignment=MainAxisAlignment.END,
        )
        self.__page.show_dialog(alert)

class History( View ):

    def __init__(self, page):
        super(History, self).__init__()
        self.__page = page
        self.navigation_bar = navigation(self.__page, 1)
        self.padding = Padding.symmetric(horizontal=20, vertical=35)
        self.scroll = ScrollMode.HIDDEN
        self.db = Database()
        self.dates = self.db.select(
            """
            SELECT order_date FROM record_days
            GROUP BY order_date
            """
        )
        self.controls = [
            ExpansionPanelList(
                controls=[
                    self.createEP(dt[0])
                    for dt in self.dates
                ]
            )
        ]

    def createEP(self, dt):
        data = self.db.select("SELECT order_value, type_payment FROM record_days WHERE order_date=?", dt)
        total = self.db.select("SELECT SUM(order_value) FROM record_days WHERE order_date=?", dt)
        return ExpansionPanel(
            can_tap_header=True,
            header=ListTile(title=Text(f"{dt} ( {total[0][0]} EGY )", weight=FontWeight.BOLD, size=16)),
            content=Container(
                bgcolor=Colors.with_opacity(.20, Colors.BLUE_800),
                border_radius=10,
                content=Column(
                    controls=[
                        self.cardOrder(order_value, type_payment)
                        for order_value, type_payment in data
                    ],
                ),
            ),
        )

    def cardOrder(self, order_value, type_payment: Literal["cash", "wallet"]):
        return Container(
            padding=10,
            content=Column(
                spacing=5,
                horizontal_alignment=CrossAxisAlignment.CENTER,
                controls=[
                    Row(
                        spacing=0,
                        alignment=MainAxisAlignment.SPACE_BETWEEN,
                        controls=[
                            Icon(
                                Icons.WALLET if type_payment == "wallet" else Icons.ATTACH_MONEY_OUTLINED,
                                color=Colors.GREEN if type_payment == "cash" else Colors.BLUE
                            ),
                            Row(
                                [
                                    Text("ج.م.", size=16),
                                    Text(f"{float(order_value)}", size=25, weight=FontWeight.W_400)
                                ], spacing=5
                            ),
                        ],
                    ),
                    Divider(expand=True, height=2)
                ],
            )
        )

class About(View):

    def __init__(self, page):
        super().__init__()
        self.__page = page
        self.route = "/about"
        self.padding = Padding.symmetric(horizontal=20, vertical=35)
        self.spacing = 20
        self.scroll = ScrollMode.HIDDEN
        self.navigation_bar = navigation(self.__page, 2)
        self.horizontal_alignment = CrossAxisAlignment.CENTER
        self.vertical_alignment = MainAxisAlignment.CENTER

        self.controls = [
            Container(
                content=Image(
                    "author.jpg",
                    width=185,
                    height=185,
                    border_radius=200,
                    fit=BoxFit.COVER
                ),
                border_radius=200,
                border=Border.all(2,"#4f46e5")
            ),

            Container(
                border_radius=10,
                border=Border.all(1, Colors.with_opacity(.20, "#707070")),
                padding=10,
                on_click=lambda e: self.open_url("www.linkedin.com/in/abdongma"),
                ink=True,
                on_hover=self.event_hover,
                content=Row(
                    alignment=MainAxisAlignment.CENTER,
                    controls=[
                        Image(
                            "socials/linkedin.png",
                            width=30,
                            height=25
                        ),
                        Text(
                            "Linked In",
                            font_family="font-bold",
                            size=20,
                            color="white"
                        )
                    ],
                )
            ),
            
            Container(
                border_radius=10,
                border=Border.all(1, Colors.with_opacity(.20, "#707070")),
                padding=10,
                on_click=lambda e: self.open_url("https://www.youtube.com/@ngmascript"),
                ink=True,
                on_hover=self.event_hover,
                content=Row(
                    alignment=MainAxisAlignment.CENTER,
                    controls=[
                        Image(
                            "socials/youtube.png",
                            width=30,
                            height=25
                        ),
                        Text(
                            "Youtube",
                            font_family="font-bold",
                            size=20,
                            color="white"
                        )
                    ],
                )
            ),

            Container(
                border_radius=10,
                border=Border.all(1, Colors.with_opacity(.20, "#707070")),
                padding=10,
                on_click=lambda e: self.open_url("https://github.com/AbdoNgma007"),
                ink=True,
                on_hover=self.event_hover,
                content=Row(
                    alignment=MainAxisAlignment.CENTER,
                    controls=[
                        Image(
                            "socials/github.png",
                            width=30,
                            height=25,
                            color="white"
                        ),
                        Text(
                            "Github",
                            font_family="font-bold",
                            size=20,
                            color="white"
                        )
                    ],
                )
            ),

            Container(
                border_radius=10,
                border=Border.all(1, Colors.with_opacity(.20, "#707070")),
                padding=10,
                on_click=lambda e: self.open_url("https://www.facebook.com/@ngmascript"),
                ink=True,
                on_hover=self.event_hover,
                content=Row(
                    alignment=MainAxisAlignment.CENTER,
                    controls=[
                        Image(
                            "socials/facebook.png",
                            width=30,
                            height=25
                        ),
                        Text(
                            "Facebook",
                            font_family="font-bold",
                            size=20,
                            color="white"
                        )
                    ],
                )
            ),

            Container(
                border_radius=10,
                border=Border.all(1, Colors.with_opacity(.20, "#707070")),
                padding=10,
                on_click=lambda e: self.open_url("https://www.instagram.com/abdo_ngma/"),
                ink=True,
                on_hover=self.event_hover,
                content=Row(
                    alignment=MainAxisAlignment.CENTER,
                    controls=[
                        Image(
                            "socials/instagram.png",
                            width=30,
                            height=25
                        ),
                        Text(
                            "Instagram",
                            font_family="font-bold",
                            size=20,
                            color="white"
                        )
                    ],
                )
            ),

        ]

    def open_url(self, url: str):
        global URL

        current_platform = platform.system()

        if current_platform.lower() == 'windows':
            webbrowser.open_new_tab(url)
        else:
            URL = url
            asyncio.create_task( self.__page.push_route("/openurl") )

    def event_hover(self, e):
        color = "#4f46e5"
        e.control.bgcolor = color if e.control.bgcolor != color else "TRANSPARENT"

class OpenUrl(View):

    def __init__(self, page):
        super().__init__()
        self.__page = page
        self.route = "/openurl"
        self.scroll = ScrollMode.HIDDEN
        self.appbar = createCustomAppBar(self.__page, "/about", "About")
        self.padding = 0
        self.horizontal_alignment = CrossAxisAlignment.CENTER
        self.vertical_alignment = MainAxisAlignment.CENTER
        self.navigation_bar = navigation(self.__page, 2)
        self.expand=True
        self.height = self.__page.height
        self.controls = [
            fwv.WebView(
                url=URL,
                expand=True,
                height=self.__page.height,
            )
        ]


async def check_storage_permission(page):
    ph = fph.PermissionHandler()

    page.services.append(ph)

    status = await ph.get_status(fph.Permission.MANAGE_EXTERNAL_STORAGE)

    if status == fph.PermissionStatus.GRANTED:
        return True

    status = await ph.request(fph.Permission.MANAGE_EXTERNAL_STORAGE)

    if status == fph.PermissionStatus.GRANTED:
        return True

    page.show_dialog(
        SnackBar(
            Text("يجب السماح للتطبيق بالوصول إلى التخزين ل تخزين الكلمات و المعاني و النتائج و الاحصائيات", text_align=TextAlign.CENTER)
        )
    )

    return False

async def main(page: Page):

    page.theme_mode = ThemeMode.DARK

    # ==============================
    # Permission
    # ==============================
    if platform.system().lower() != "windows":

        has_permission = await check_storage_permission(page)

        # if not has_permission:
        #     os._exit(0)

    # ==============================
    # Database
    # ==============================
    os.makedirs(DIR_DATABASE, exist_ok=True)

    # ==============================
    # Routes
    # ==============================
    async def routeChange(event=None):
        page.views.clear()

        if page.route == "/":
            page.views.append(
                Home(page)
            )

        elif page.route == "/history":
            page.views.append(
                History(page)
            )

        elif page.route == "/about":
            page.views.append(
                About(page)
            )

        elif page.route == "/openurl":
            page.views.append(OpenUrl(page))

        page.update()

    async def viewPop(event):
        if page.views:
            page.views.remove(event.route)
            route = page.views[-1].route
            await page.push_route(route)

    page.on_route_change = routeChange
    page.on_view_pop = viewPop

    await routeChange()

if __name__ == "__main__":
    run(main, assets_dir="assets")
