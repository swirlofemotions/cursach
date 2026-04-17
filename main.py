import json
import os
import tkinter as tk
from tkinter import messagebox, ttk, filedialog
from abc import ABC, abstractmethod
from datetime import datetime

from PIL import Image, ImageTk 

# 1. ИНТЕРФЕЙСЫ

class IStorage(ABC):
    @abstractmethod
    def save(self, key, data):
        pass

    @abstractmethod
    def load(self, key):
        pass


class IAuth(ABC):
    @abstractmethod
    def login(self, username, password, is_admin):
        pass


class IOrderAction(ABC):
    @abstractmethod
    def createorderwithcontact(self, customer_login, product_sku, fio, phone):
        pass

    @abstractmethod
    def change_status(self, order_id, new_status):
        pass

# 2. МОДЕЛИ

class User(ABC):
    def __init__(self, user_id, login, password):
        self.user_id = user_id
        self.login = login
        self.password = password

    @abstractmethod
    def get_home_screen(self):
        pass


class AdminUser(User):
    def get_home_screen(self):
        return "AdminPanel"


class CustomerUser(User):
    def get_home_screen(self):
        return "CustomerPanel"


class Product:
    def __init__(self, sku, name, category, price, quantity, desc="", images=None):
        if images is None:
            images = []
        self.data = {
            "sku": sku,
            "name": name,
            "category": category,
            "price": float(price),
            "quantity": int(quantity),
            "desc": desc,
            "images": images
        }
class System:
    def register(self, login, password):
        # Есть ли уже такой логин
        for user in self.customers:   
            if user["login"] == login:
                return False

        # Если логин уникален – добавляет пользователя
        self.customers.append({
            "login": login,
            "password": password
        })
        return True

# 3. JSON-БАЗА

class Database(IStorage):
    def __init__(self, path="database.json"):
        self.path = path
        if not os.path.exists(self.path):
            initial_data = {
                "users": [],
                "products": [
                    {
                        "sku": "SKU001",
                        "name": "Ноутбук",
                        "category": "Электроника",
                        "price": 50000,
                        "quantity": 10,
                        "desc": "Мощный ноутбук для работы и игр",
                        "images": []
                    },
                    {
                        "sku": "SKU002",
                        "name": "Мышь",
                        "category": "Электроника",
                        "price": 1500,
                        "quantity": 20,
                        "desc": "Удобная оптическая мышь",
                        "images": []
                    }
                ],
                "orders": []
            }
            with open(self.path, 'w', encoding='utf-8') as f:
                json.dump(initial_data, f, indent=4, ensure_ascii=False)

    def save(self, key, data):
        db = self.get_all()
        db[key] = data
        with open(self.path, 'w', encoding='utf-8') as f:
            json.dump(db, f, indent=4, ensure_ascii=False)

    def load(self, key):
        return self.get_all().get(key, [])

    def get_all(self):
        with open(self.path, 'r', encoding='utf-8') as f:
            return json.load(f)

# 4. ЯДРО СИСТЕМЫ

class PVZSystem(IAuth, IOrderAction):
    def __init__(self):
        self.db = Database()
        self.current_user = None  

    # авторизация / регистрация 

    def login(self, username, password, is_admin):
        username = username.strip()
        password = password.strip()

        if is_admin:
            if username == "Williams" and password == "30112006":
                self.current_user = {"login": "Williams", "role": "admin"}
                return True
        else:
            users = self.db.load("users")
            for u in users:
                if u['login'] == username and u['password'] == password:
                    self.current_user = u
                    return True
        return False

    def register(self, login, password):
        login = login.strip()
        password = password.strip()
        users = self.db.load("users")
        if any(u['login'] == login for u in users):
            return False
            users.append({
                "id": len(users) + 1,
                "login": login,
                "password": password,
                "role": "customer",
                "fio": "",
                "phone": "",
                "email": ""
            })
        self.db.save("users", users)
        return True

    # заказы 

    def createorderwithcontact(self, customer_login, product_sku, fio, phone):
        product_sku = str(product_sku).strip().lower()
        fio = fio.strip()
        phone = phone.strip()

        products = self.db.load("products")
        orders = self.db.load("orders")
        users = self.db.load("users")

        for p in products:
            sku = str(p.get('sku', '')).strip().lower()
            qty = int(p.get('quantity', 0))
            if sku == product_sku:
                if qty <= 0:
                    return False

                p['quantity'] = qty - 1

                new_order = {
                    "id": len(orders) + 100,
                    "customer": customer_login,
                    "fio": fio,
                    "phone": phone,
                    "product": p.get('name', ''),
                    "sku": p.get('sku', ''),
                    "date": datetime.now().strftime("%Y-%m-%d %H:%M"),
                    "status": "Оформлен",
                    "price": p.get('price', 0)
                }
                orders.append(new_order)

                # обновляет ФИО и телефон пользователя
                for u in users:
                    if u.get("login") == customer_login:
                        u["fio"] = fio
                        u["phone"] = phone
                        break

                self.db.save("products", products)
                self.db.save("orders", orders)
                self.db.save("users", users)
                return True
        return False

    def change_status(self, order_id, new_status):
        try:
            oid = int(order_id)
        except ValueError:
            return False

        orders = self.db.load("orders")
        changed = False
        new_orders = []

        for o in orders:
            if o.get("id") == oid:
                changed = True
                if new_status == "Выдано клиенту":
                    continue
                else:
                    o["status"] = new_status
            new_orders.append(o)

        if not changed:
            return False

        self.db.save("orders", new_orders)
        return True

# 5. ГРАФИКА

class App:
    def __init__(self, root):

        self.root = root
        self.root.title("Информационная система ПВЗ")
        self.root.geometry("1000x600")
        self.root.minsize(900, 550)
        self.sys = PVZSystem()

        self.tree_cat = None
        self.tree_my_ord = None
        self.tree_adm_p = None
        self.tree_adm_o = None

        # превью каталога
        self.catalog_preview_label = None
        self.catalog_preview_img = None
        self.catalog_preview_name = None
        self.show_auth()

    def clear(self):
        for w in self.root.winfo_children():
            w.destroy()

    # ОКНО ВХОДА 

    def show_auth(self):
        self.clear()

        main_frame = tk.Frame(self.root, bg="#f5f5f5")
        main_frame.pack(fill="both", expand=True)

        card = tk.Frame(main_frame, bg="white", bd=1, relief="solid", padx=30, pady=20)
        card.place(relx=0.5, rely=0.5, anchor="center")

        tk.Label(card, text="ИНФОРМАЦИОННАЯ СИСТЕМА ПВЗ",
                 font=("Segoe UI", 16, "bold"), bg="white").pack(pady=(0, 20))

        form = tk.Frame(card, bg="white")
        form.pack()

        tk.Label(form, text="Логин:", bg="white").grid(row=0, column=0, sticky="w", pady=5)
        self.ent_login = tk.Entry(form, width=25)
        self.ent_login.grid(row=0, column=1, pady=5)

        tk.Label(form, text="Пароль:", bg="white").grid(row=1, column=0, sticky="w", pady=5)
        self.ent_pass = tk.Entry(form, width=25, show="*")
        self.ent_pass.grid(row=1, column=1, pady=5)

        btns = tk.Frame(card, bg="white")
        btns.pack(pady=10)

        btn_font = ("Segoe UI", 11)

        tk.Button(
            btns, text="Войти как покупатель", width=25, bg="#e1f5fe", font=btn_font,
            command=lambda: self.handle_login(False)
        ).grid(row=0, column=0, pady=4)

        tk.Button(
            btns, text="Регистрация покупателя", width=25, font=btn_font,
            command=self.handle_reg
        ).grid(row=1, column=0, pady=4)

        tk.Button(
            btns, text="Войти как администратор", width=25, bg="#ffebee", font=btn_font,
            command=lambda: self.handle_login(True)
        ).grid(row=2, column=0, pady=4)

    def handle_login(self, is_admin):
        if self.sys.login(self.ent_login.get(), self.ent_pass.get(), is_admin):
            if is_admin:
                self.show_admin_main()
            else:
                self.show_customer_main()
        else:
            messagebox.showerror("Ошибка", "Неверный логин или пароль!")

    def handle_reg(self):
        login = self.ent_login.get().strip()
        password = self.ent_pass.get().strip()
        if not login or not password:
            messagebox.showwarning("Внимание", "Заполните логин и пароль!")
            return
        if self.sys.register(login, password):
             messagebox.showinfo("Успех", "Регистрация прошла успешно! Теперь можете войти.")
        else:
             messagebox.showwarning("Ошибка", "Пользователь с таким логином уже существует.")

        # ОКНО ПОКУПАТЕЛЯ 

    def show_customer_main(self):
        self.clear()

        top = tk.Frame(self.root, bg="#1976d2", height=50)
        top.pack(fill="x")
        tk.Label(top, text=f"Покупатель: {self.sys.current_user['login']}",
                 bg="#1976d2", fg="white", font=("Segoe UI", 11, "bold")).pack(side="left", padx=10)

        tk.Button(
            top, text="Выход",
            command=self.show_auth,
            bg="#d32f2f", fg="white",
            font=("Segoe UI", 11, "bold"),
            padx=15, pady=3
        ).pack(side="right", padx=10, pady=5)

        nb = ttk.Notebook(self.root)
        nb.pack(fill="both", expand=True, pady=5, padx=5)
         # Профиль 
        f_profile = tk.Frame(nb)
        nb.add(f_profile, text="Профиль")

        self.build_profile_tab(f_profile)

        # Каталог плитками +- как в озоне
        f_cat = tk.Frame(nb)
        nb.add(f_cat, text="Каталог товаров")

        search_frame = tk.Frame(f_cat, pady=5)
        search_frame.pack(fill="x")
        tk.Label(search_frame, text="Поиск (название / артикул):").pack(side="left", padx=5)
        search_ent = tk.Entry(search_frame, width=30)
        search_ent.pack(side="left", padx=5)

        tk.Button(
            search_frame,
            text="Искать",
            command=lambda: self.build_catalog_tiles(search_ent.get())
        ).pack(side="left")

                # область с плитками (прокручиваемая)
        self.catalog_canvas = tk.Canvas(f_cat)
        scroll_y = tk.Scrollbar(f_cat, orient="vertical", command=self.catalog_canvas.yview)
        tiles_frame = tk.Frame(self.catalog_canvas)

        tiles_frame.bind(
            "<Configure>",
            lambda e: self.catalog_canvas.configure(
                scrollregion=self.catalog_canvas.bbox("all")
            )
        )

        self.catalog_canvas.create_window((0, 0), window=tiles_frame, anchor="nw")
        self.catalog_canvas.configure(yscrollcommand=scroll_y.set)

        self.catalog_canvas.pack(side="left", fill="both", expand=True)
        scroll_y.pack(side="right", fill="y")

        self.catalog_tiles_frame = tiles_frame

        self.catalog_canvas.bind("<Configure>", lambda e: self.build_catalog_tiles(""))

        #  Мои заказы
        f_ord = tk.Frame(nb)
        nb.add(f_ord, text="Мои заказы")

        cols_ord = ("id", "date", "prod", "status", "price")
        self.tree_my_ord = ttk.Treeview(f_ord, columns=cols_ord, show="headings")
        self.tree_my_ord.heading("id", text="Номер")
        self.tree_my_ord.heading("date", text="Дата")
        self.tree_my_ord.heading("prod", text="Товар")
        self.tree_my_ord.heading("status", text="Статус")
        self.tree_my_ord.heading("price", text="Стоимость")
        self.tree_my_ord.column("id", width=80)
        self.tree_my_ord.column("date", width=130)
        self.tree_my_ord.pack(fill="both", expand=True, padx=5, pady=5)

        self.build_catalog_tiles("")  
        self.refresh_my_orders()
       

    def refresh_catalog(self, query=""):
        # больше не используется, но оставлю на всякий случай
        self.build_catalog_tiles(query)

    # построение плиток каталога: квадраты с картинкой и названием
    def build_catalog_tiles(self, query=""):
        if not hasattr(self, "catalog_tiles_frame"):
            return

        query = query.lower().strip()

        frame = self.catalog_tiles_frame
        for w in frame.winfo_children():
            w.destroy()

        products = self.sys.db.load("products")
        self._tile_images_cache = []

        # определяем, сколько колонок помещается по ширине canvas
        default_cols = 4
        max_cols = 7
        tile_width = 180  # ширина одной карточки + отступы

        try:
            canvas_width = self.catalog_canvas.winfo_width()
        except Exception:
            canvas_width = 0

        if canvas_width <= 0:
            cols = default_cols
        else:
            cols = max(1, min(max_cols, canvas_width // tile_width))

        row = 0
        col = 0

        for p in products:
            name = p.get("name", "")
            sku = p.get("sku", "")
            if query and (query not in name.lower() and query not in sku.lower()):
                continue

            card = tk.Frame(frame, bd=1, relief="solid", padx=5, pady=5)
            card.grid(row=row, column=col, padx=8, pady=8, sticky="n")

            # картинка ~160x160
            img_label = tk.Label(card, bg="#eeeeee", width=160, height=160)
            img_label.pack()

            images_paths = p.get("images", [])
            img_obj = None
            if isinstance(images_paths, list) and images_paths:
                for path in images_paths:
                    if os.path.exists(path):
                        try:
                            img = Image.open(path)
                            img.thumbnail((160, 160))
                            img_obj = ImageTk.PhotoImage(img)
                            break
                        except Exception:
                            continue

            if img_obj:
                img_label.config(image=img_obj)
                img_label.image = img_obj
                self._tile_images_cache.append(img_obj)
            else:
                img_label.config(text="Нет\nизображения")

            lbl_name = tk.Label(
                card,
                text=name,
                font=("Segoe UI", 9, "bold"),
                wraplength=160,
                justify="center"
            )
            lbl_name.pack(pady=5)

            def on_click(event, p=p):
                self.open_product_window(p)

            card.bind("<Button-1>", on_click)
            img_label.bind("<Button-1>", on_click)
            lbl_name.bind("<Button-1>", on_click)

            col += 1
            if col >= cols:
                col = 0
                row += 1

        if row == 0 and col == 0 and not products:
            tk.Label(frame, text="Нет товаров").grid(row=0, column=0, padx=10, pady=10)

    # подробное окно товара 
    def open_product_window(self, product):
        win = tk.Toplevel(self.root)
        win.title(f"Товар: {product.get('name', '')}")
        win.geometry("650x420")
        win.resizable(False, False)

        left = tk.Frame(win)
        left.pack(side="left", fill="both", expand=True, padx=5, pady=5)

        right = tk.Frame(win)
        right.pack(side="right", fill="both", expand=True, padx=5, pady=5)

        # картинка слева
        tk.Label(left, text="Изображение товара:").pack(anchor="w")

        img_label = tk.Label(left)
        img_label.pack(fill="both", expand=True, pady=5)

        images_paths = product.get("images", [])
        loaded_images = []
        if isinstance(images_paths, list) and images_paths:
            for path in images_paths:
                if os.path.exists(path):
                    try:
                        img = Image.open(path)
                        img.thumbnail((300, 300))
                        loaded_images.append(ImageTk.PhotoImage(img))
                    except Exception:
                        continue

        if loaded_images:
            img_label.config(image=loaded_images[0])
            img_label.image = loaded_images[0]
        else:
            tk.Label(left, text="Нет изображения.").pack()

        # справа крупно данные
        tk.Label(right, text=product.get("name", ""),
                 font=("Segoe UI", 14, "bold")).pack(anchor="w")
        tk.Label(right, text=f"Артикул: {product.get('sku', '')}",
                 font=("Segoe UI", 11)).pack(anchor="w", pady=2)
        tk.Label(right, text=f"Цена: {product.get('price', 0)} ₽",
                 font=("Segoe UI", 11, "bold")).pack(anchor="w", pady=2)

        cat = product.get("category", "")
        if cat:
            tk.Label(right, text=f"Категория: {cat}",
                     font=("Segoe UI", 11)).pack(anchor="w", pady=2)

        desc = product.get("desc", "")
        tk.Label(right, text="Описание:", font=("Segoe UI", 10, "bold")).pack(anchor="w", pady=(10, 0))
        text_desc = tk.Text(right, height=10, wrap="word")
        text_desc.insert("1.0", desc)
        text_desc.config(state="disabled")
        text_desc.pack(fill="both", expand=True, pady=5)
        def order_this():
            sku = product.get("sku", "")
            if not sku:
               messagebox.showerror("Ошибка", "У выбранного товара не указан артикул.")
               return
            self.openorderdialog(sku)

        tk.Button(
           right,
           text="Оформить заказ",
           bg="#2e7d32",
           fg="white",
           font=("Segoe UI", 10, "bold"),
           height=2,
           command=order_this
        ).pack(fill="x", pady=10)
    


        

    # оформление заказа, если товар выбран из карточки
    def make_order_for_product(self, product):
        sku = product.get("sku", "")
        if not sku:
            messagebox.showerror("Ошибка", "Не найден артикул товара.")
            return
        self._open_order_dialog(sku)

    # общий диалог оформления
    def make_order(self):
       
        products = self.sys.db.load("products")
        if not products:
            messagebox.showwarning("Внимание", "Нет товаров для заказа.")
            return
        sku = products[0].get("sku", "")
        if not sku:
            messagebox.showwarning("Внимание", "Нет корректного товара.")
            return
        self._open_order_dialog(sku)

    def openorderdialog(self, sku):
        savedfio = ""
        savedphone = ""
        allusers = self.sys.db.load("users")
        for u in allusers:
            if u.get("login") == self.sys.current_user["login"]:
               savedfio = u.get("fio") or ""
               savedphone = u.get("phone") or ""
               break

        win = tk.Toplevel(self.root)
        win.title("Оформление заказа")
        win.geometry("300x200")
        win.resizable(False, False)

        form = tk.Frame(win)
        form.pack(padx=10, pady=10, fill="both", expand=True)

        tk.Label(form, text="ФИО:").grid(row=0, column=0, sticky="w", pady=5)
        vcmdfio = form.register(lambda P: P.replace(" ", "").isalpha() or P == "")
        entfio = tk.Entry(
            form,
            width=25,
            validate="key",
            validatecommand=(vcmdfio, "%P"),
        )
        entfio.grid(row=0, column=1, pady=5, padx=5)
        entfio.insert(0, savedfio)

        tk.Label(form, text="Телефон:").grid(row=1, column=0, sticky="w", pady=5)
        vcmdphone = form.register(lambda P: P.isdigit() or P == "")
        entphone = tk.Entry(
           form,
           width=25,
           validate="key",
           validatecommand=(vcmdphone, "%P"),
        )
        entphone.grid(row=1, column=1, pady=5, padx=5)
        entphone.insert(0, savedphone)

        def confirm():
            fio = entfio.get().strip()
            phone = entphone.get().strip()
            if not fio or not phone:
               messagebox.showwarning("Внимание", "Заполните ФИО и телефон.")
               return
            if self.sys.createorderwithcontact(
               self.sys.current_user["login"], sku, fio, phone
            ):
               messagebox.showinfo("Заказ", "Заказ успешно оформлен!")
               win.destroy()
               self.build_catalog_tiles("")   
               self.refresh_my_orders()  
            else:
               messagebox.showerror("Ошибка", "Товар не найден или нет в наличии.")

        tk.Button(win, text="Подтвердить", command=confirm).pack(pady=10)
    def refresh_my_orders(self):
        if not self.tree_my_ord:
            return
        # очищает таблицу
        for i in self.tree_my_ord.get_children():
            self.tree_my_ord.delete(i)

        current_login = self.sys.current_user['login']
        # заполняет только заказы текущего пользователя
        for o in self.sys.db.load("orders"):
            if o.get('customer') == current_login:
                self.tree_my_ord.insert(
                    "", "end",
                    values=(
                        o.get('id'),
                        o.get('date'),
                        o.get('product'),
                        o.get('status'),
                        o.get('price')
                    )
                )

    #  ОКНО АДМИНА 

    def show_admin_main(self):
        self.clear()

        top = tk.Frame(self.root, bg="#424242", height=50)
        top.pack(fill="x")
        tk.Label(top, text="Режим администратора",
                 bg="#424242", fg="white", font=("Segoe UI", 11, "bold")).pack(side="left", padx=10)

        tk.Button(
            top, text="Выход",
            command=self.show_auth,
            bg="#d32f2f", fg="white",
            font=("Segoe UI", 11, "bold"),
            padx=15, pady=3
        ).pack(side="right", padx=10, pady=5)

        nb = ttk.Notebook(self.root)
        nb.pack(fill="both", expand=True, pady=5, padx=5)

        # Товары
        f_prod = tk.Frame(nb)
        nb.add(f_prod, text="Товары")

        self.tree_adm_p = ttk.Treeview(
            f_prod, columns=("sku", "name", "cat", "price", "qty"), show="headings"
        )
        self.tree_adm_p.heading("sku", text="Артикул")
        self.tree_adm_p.heading("name", text="Название")
        self.tree_adm_p.heading("cat", text="Категория")
        self.tree_adm_p.heading("price", text="Цена")
        self.tree_adm_p.heading("qty", text="Остаток")
        self.tree_adm_p.column("sku", width=100)
        self.tree_adm_p.column("name", width=200)
        self.tree_adm_p.pack(fill="both", expand=True, padx=5, pady=5)

        btn_p = tk.Frame(f_prod)
        btn_p.pack(fill="x", padx=5, pady=5)

        btn_font = ("Segoe UI", 10, "bold")

        tk.Button(
            btn_p, text="Добавить товар",
            font=btn_font,
            padx=10, pady=3,
            command=self.add_prod_win
        ).pack(side="left", padx=2)

        tk.Button(
            btn_p, text="Удалить выбранный товар",
            font=btn_font,
            padx=10, pady=3,
            command=self.delete_product
        ).pack(side="left", padx=5)

        self.refresh_admin_products()

        # Заказы
        f_ord = tk.Frame(nb)
        nb.add(f_ord, text="Заказы")

        self.tree_adm_o = ttk.Treeview(
            f_ord, columns=("id", "cust", "fio", "phone", "date", "status"), show="headings"
        )
        self.tree_adm_o.heading("id", text="Номер")
        self.tree_adm_o.heading("cust", text="Логин")
        self.tree_adm_o.heading("fio", text="ФИО")
        self.tree_adm_o.heading("phone", text="Телефон")
        self.tree_adm_o.heading("date", text="Дата")
        self.tree_adm_o.heading("status", text="Статус")
        self.tree_adm_o.column("id", width=70)
        self.tree_adm_o.column("cust", width=100)
        self.tree_adm_o.column("fio", width=150)
        self.tree_adm_o.column("phone", width=110)
        self.tree_adm_o.column("date", width=130)
        self.tree_adm_o.pack(fill="both", expand=True, padx=5, pady=5)

        btn_o = tk.Frame(f_ord)
        btn_o.pack(fill="x", padx=5, pady=5)

        tk.Label(btn_o, text="Новый статус:").pack(side="left")
        statuses = ["В пути", "Прибыло в пункт", "Выдано клиенту"]
        cb_status = ttk.Combobox(btn_o, values=statuses, width=20)
        cb_status.pack(side="left", padx=5)

        def change_status_ui():
            sel = self.tree_adm_o.selection()
            if not sel:
                messagebox.showwarning("Внимание", "Выберите заказ.")
                return
            status = cb_status.get()
            if not status:
                messagebox.showwarning("Внимание", "Выберите новый статус.")
                return
            oid = self.tree_adm_o.item(sel[0])['values'][0]
            if self.sys.change_status(oid, status):
                self.refresh_admin_orders()
            else:
                messagebox.showerror("Ошибка", "Не удалось изменить статус.")

        tk.Button(
            btn_o, text="Обновить статус",
            font=("Segoe UI", 10, "bold"),
            padx=10, pady=3,
            command=change_status_ui
        ).pack(side="left", padx=5)

        self.refresh_admin_orders()

    def refresh_admin_products(self):
        if not self.tree_adm_p:
            return
        for i in self.tree_adm_p.get_children():
            self.tree_adm_p.delete(i)
        for p in self.sys.db.load("products"):
            self.tree_adm_p.insert(
                "", "end", values=(p['sku'], p['name'], p['category'], p['price'], p['quantity'])
            )

    def refresh_admin_orders(self):
        if not self.tree_adm_o:
            return
        for i in self.tree_adm_o.get_children():
            self.tree_adm_o.delete(i)
        for o in self.sys.db.load("orders"):
            self.tree_adm_o.insert(
                "", "end",
                values=(
                    o.get('id'),
                    o.get('customer'),
                    o.get('fio', ''),
                    o.get('phone', ''),
                    o.get('date'),
                    o.get('status')
                )
            )

    def delete_product(self):
        if not self.tree_adm_p:
            return
        sel = self.tree_adm_p.selection()
        if not sel:
            messagebox.showwarning("Внимание", "Выберите товар для удаления.")
            return
        sku = self.tree_adm_p.item(sel[0])['values'][0]

        products = self.sys.db.load("products")
        new_products = [p for p in products if str(p.get('sku', '')).strip().lower() != str(sku).strip().lower()]

        if len(new_products) == len(products):
            messagebox.showerror("Ошибка", "Товар не найден в базе.")
            return

        if messagebox.askyesno("Подтверждение", f"Удалить товар с артикулом {sku}?"):
            self.sys.db.save("products", new_products)
            self.refresh_admin_products()

    # ОКНО ДОБАВЛЕНИЯ ТОВАРА 

    def add_prod_win(self):
        win = tk.Toplevel(self.root)
        win.title("Добавление товара")
        win.geometry("380x460")
        win.resizable(False, False)

        tk.Label(win, text="Новый товар", font=("Segoe UI", 12, "bold")).pack(pady=10)

        form = tk.Frame(win)
        form.pack(pady=5, padx=10, fill="x")

        tk.Label(form, text="Артикул:").grid(row=0, column=0, sticky="w", pady=5)
        ent_sku = tk.Entry(form, width=25)
        ent_sku.grid(row=0, column=1, pady=5, padx=5)

        tk.Label(form, text="Название:").grid(row=1, column=0, sticky="w", pady=5)
        ent_name = tk.Entry(form, width=25)
        ent_name.grid(row=1, column=1, pady=5, padx=5)

        tk.Label(form, text="Категория:").grid(row=2, column=0, sticky="w", pady=5)
        cat_var = tk.StringVar()
        cb_cat = ttk.Combobox(form, textvariable=cat_var, width=23, state="readonly")
        cb_cat['values'] = ("Спорт", "Кухня","Дети", "Электроника", "Одежда", "Другое")
        cb_cat.current(0)
        cb_cat.grid(row=2, column=1, pady=5, padx=5)

        tk.Label(form, text="Цена:").grid(row=3, column=0, sticky="w", pady=5)
        ent_price = tk.Entry(form, width=25)
        ent_price.grid(row=3, column=1, pady=5, padx=5)

        tk.Label(form, text="Количество:").grid(row=4, column=0, sticky="w", pady=5)
        ent_qty = tk.Entry(form, width=25)
        ent_qty.grid(row=4, column=1, pady=5, padx=5)

        tk.Label(form, text="Описание:").grid(row=5, column=0, sticky="nw", pady=5)
        txt_desc = tk.Text(form, width=25, height=4)
        txt_desc.grid(row=5, column=1, pady=5, padx=5)

        images = []

        def add_image():
            win.lift()
            win.focus_force()
            path = filedialog.askopenfilename(
                parent=win,
                title="Выберите изображение",
                filetypes=[
                    ("Изображения", "*.png;*.jpg;*.jpeg;*.gif;*.bmp"),
                    ("Все файлы", "*.*")
                ]
            )
            if path:
                path = os.path.normpath(path)
                images.append(path)
                lst_imgs.insert("end", path)
            win.lift()
            win.focus_force()

        tk.Label(win, text="Изображения товара:").pack(anchor="w", padx=10, pady=(5, 0))
        lst_imgs = tk.Listbox(win, height=4)
        lst_imgs.pack(fill="x", padx=10)
        tk.Button(win, text="Добавить изображение", command=add_image).pack(pady=5)

        def save_product():
            sku = ent_sku.get().strip()
            name = ent_name.get().strip()
            cat = cat_var.get().strip()
            price_text = ent_price.get().strip()
            qty_text = ent_qty.get().strip()

            if not sku or not name:
                messagebox.showwarning("Внимание", "Артикул и Название обязательны!")
                return

            try:
                price = float(price_text)
                qty = int(qty_text)
            except ValueError:
                messagebox.showerror(
                    "Ошибка",
                    "Цена должна быть числом (через точку), количество — целым числом."
                )
                return

            desc = txt_desc.get("1.0", "end").strip()

            products = self.sys.db.load("products")
            for p in products:
                if str(p.get('sku', '')).strip().lower() == sku.lower():
                    messagebox.showwarning("Ошибка", "Товар с таким артикулом уже существует.")
                    return

            new_p = {
                "sku": sku,
                "name": name,
                "category": cat,
                "price": price,
                "quantity": qty,
                "desc": desc,
                "images": list(images)
            }

            try:
                products.append(new_p)
                self.sys.db.save("products", products)
            except Exception as ex:
                messagebox.showerror("Ошибка сохранения", f"{ex}")
                return

            messagebox.showinfo("Успех", f"Товар '{name}' сохранён.")
            win.destroy()
            self.refresh_admin_products()

        tk.Button(win, text="Сохранить",
                  bg="#2e7d32", fg="white",
                  width=15, command=save_product).pack(pady=15)
    def build_profile_tab(self, parent):
        user_login = self.sys.current_user['login']
        users = self.sys.db.load("users")
        current_user = None
        for u in users:
            if u.get("login") == user_login:
                current_user = u
                break

        if current_user is None:
            current_user = {"fio": "", "phone": "", "email": ""}

        # верхняя часть - данные профиля
        frame_info = tk.LabelFrame(parent, text="Персональные данные")
        frame_info.pack(fill="x", padx=10, pady=10)

        tk.Label(frame_info, text="ФИО:").grid(row=0, column=0, sticky="w", pady=5, padx=5)
        self.profile_fio = tk.Entry(frame_info, width=40)
        self.profile_fio.grid(row=0, column=1, pady=5, padx=5)
        self.profile_fio.insert(0, current_user.get("fio", ""))

        tk.Label(frame_info, text="Телефон:").grid(row=1, column=0, sticky="w", pady=5, padx=5)
        self.profile_phone = tk.Entry(frame_info, width=40)
        self.profile_phone.grid(row=1, column=1, pady=5, padx=5)
        self.profile_phone.insert(0, current_user.get("phone", ""))

        tk.Label(frame_info, text="E-mail (по желанию):").grid(row=2, column=0, sticky="w", pady=5, padx=5)
        self.profile_email = tk.Entry(frame_info, width=40)
        self.profile_email.grid(row=2, column=1, pady=5, padx=5)
        self.profile_email.insert(0, current_user.get("email", ""))

        tk.Button(frame_info, text="Сохранить профиль",
                  command=self.save_profile).grid(row=3, column=0, columnspan=2, pady=10)

        # блок статистики
        frame_stats = tk.LabelFrame(parent, text="Моя статистика заказов")
        frame_stats.pack(fill="x", padx=10, pady=10)

        self.label_stat_popular = tk.Label(frame_stats, text="Самый популярный товар: -")
        self.label_stat_popular.pack(anchor="w", padx=5, pady=2)

        self.label_stat_once = tk.Label(frame_stats, text="Товар, заказанный один раз: -")
        self.label_stat_once.pack(anchor="w", padx=5, pady=2)

        self.label_stat_never = tk.Label(frame_stats, text="Товаров, которые я ещё не заказывал(а): -")
        self.label_stat_never.pack(anchor="w", padx=5, pady=2)
        self.refresh_profile_stats()
        # блок настроек
        frame_settings = tk.LabelFrame(parent, text="Настройки")
        frame_settings.pack(fill="x", padx=10, pady=10)

        # строка с почтой админа
        frame_admin = tk.Frame(parent)
        frame_admin.pack(fill="x", padx=10, pady=10)
        tk.Label(frame_admin, text="При обнаружении ошибок пишите: ",
                 fg="gray").pack(side="left")
        tk.Label(frame_admin, text="support_pvz@example.com",
                 fg="blue").pack(side="left")
        frame_issue = tk.LabelFrame(parent, text="Пожаловаться на проблему")
        frame_issue.pack(fill="x", padx=10, pady=10)

        tk.Label(frame_issue, text="Что не работает:").grid(row=0, column=0, sticky="w", padx=5, pady=5)

        self.issue_type_var = tk.StringVar()
        cb_issue_type = ttk.Combobox(
            frame_issue,
            textvariable=self.issue_type_var,
            values=("Авторизация", "Каталог", "Оформление заказа", "Профиль", "Другое"),
            state="readonly",
            width=25
        )
        cb_issue_type.grid(row=0, column=1, padx=5, pady=5)
        cb_issue_type.current(0)

        tk.Label(frame_issue, text="Описание проблемы:").grid(row=1, column=0, sticky="nw", padx=5, pady=5)
        self.issue_text = tk.Text(frame_issue, width=40, height=4)
        self.issue_text.grid(row=1, column=1, padx=5, pady=5)

        tk.Button(frame_issue, text="Отправить жалобу",
                  command=self.send_issue).grid(row=2, column=0, columnspan=2, pady=10)
    def send_issue(self):
        issue_type = self.issue_type_var.get().strip()
        text = self.issue_text.get("1.0", "end").strip()
        if not text:
            messagebox.showwarning("Жалоба", "Опишите, пожалуйста, проблему.")
            return

        db_all = self.sys.db.get_all()
        issues = db_all.get("issues", [])

        issues.append({
            "user": self.sys.current_user['login'],
            "type": issue_type or "Не указано",
            "text": text,
            "date": datetime.now().strftime("%Y-%m-%d %H:%M")
        })

        db_all["issues"] = issues
        with open(self.sys.db.path, 'w', encoding='utf-8') as f:
            json.dump(db_all, f, indent=4, ensure_ascii=False)

        self.issue_text.delete("1.0", "end")
        messagebox.showinfo("Жалоба", "Сообщение сохранено. Администратор рассмотрит проблему.")

        # заполнить статистику
        self.refresh_profile_stats()
    def save_profile(self):
        fio = self.profile_fio.get().strip()
        phone = self.profile_phone.get().strip()
        email = self.profile_email.get().strip()

        users = self.sys.db.load("users")
        changed = False
        for u in users:
            if u.get("login") == self.sys.current_user['login']:
                u["fio"] = fio
                u["phone"] = phone
                u["email"] = email
                changed = True
                break

        if changed:
            self.sys.db.save("users", users)
            messagebox.showinfo("Профиль", "Данные профиля сохранены.")
        else:
            messagebox.showerror("Профиль", "Не удалось найти текущего пользователя.")
    def refresh_profile_stats(self):
        current_login = self.sys.current_user['login']
        orders = self.sys.db.load("orders")
        products = self.sys.db.load("products")

        # считает, сколько раз пользователь заказывал каждый товар
        counts = {}
        for o in orders:
            if o.get("customer") == current_login:
                name = o.get("product")
                if name:
                    counts[name] = counts.get(name, 0) + 1

        if counts:
            # самый популярный
            popular = max(counts.items(), key=lambda x: x[1])
            self.label_stat_popular.config(
                text=f"Самый популярный товар: {popular[0]} (заказов: {popular[1]})"
            )

            # товар, заказанный один раз (если есть)
            once_list = [name for name, c in counts.items() if c == 1]
            if once_list:
                self.label_stat_once.config(
                    text=f"Товар, заказанный один раз: {once_list[0]}"
                )
            else:
                self.label_stat_once.config(
                    text="Товар, заказанный один раз: нет"
                )
        else:
            self.label_stat_popular.config(
                text="Самый популярный товар: ещё нет заказов"
            )
            self.label_stat_once.config(
                text="Товар, заказанный один раз: ещё нет заказов"
            )

        # товары, которые пользователь ни разу не заказывал
        ordered_names = set(counts.keys())
        all_names = set(p.get("name", "") for p in products)
        never = [name for name in all_names if name and name not in ordered_names]

        if never:
            self.label_stat_never.config(
                text=f"Товаров, которые я ещё не заказывал(а): {len(never)}"
            )
        else:
            self.label_stat_never.config(
                text="Товаров, которые я ещё не заказывал(а): нет"
            )

# Точка входа

if __name__ == "__main__":
    root = tk.Tk()
    app = App(root)
    root.mainloop()