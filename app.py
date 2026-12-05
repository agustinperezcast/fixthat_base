import hmac
import os
import secrets
import sqlite3
from datetime import date
from pathlib import Path
from urllib.parse import urlparse

from flask import Flask, abort, flash, redirect, render_template, request, session, url_for


BASE_DIR = Path(__file__).resolve().parent
STATUSES = ("Pendiente", "Pagado", "Enviado")
SCULPTURE_IMAGE_PREFIX = "https://raw.githubusercontent.com/agustinperezcast/esculturas/"


def create_app():
    app = Flask(__name__, instance_path=str(BASE_DIR / "instance"))
    app.config["SECRET_KEY"] = os.environ.get("SECRET_KEY", "dev-only-change-this-secret")
    app.config["DATABASE"] = str(Path(app.instance_path) / "contacts.sqlite3")
    Path(app.instance_path).mkdir(parents=True, exist_ok=True)

    def get_db():
        db = sqlite3.connect(app.config["DATABASE"])
        db.row_factory = sqlite3.Row
        db.execute("PRAGMA foreign_keys = ON")
        return db

    def check_csrf():
        token = session.get("csrf_token", "")
        submitted = request.form.get("csrf_token", "")
        if not token or not hmac.compare_digest(token, submitted):
            abort(400, description="El formulario ha caducado. Recarga la página e inténtalo de nuevo.")

    @app.context_processor
    def inject_csrf_token():
        if "csrf_token" not in session:
            session["csrf_token"] = secrets.token_urlsafe(32)
        return {"csrf_token": session["csrf_token"]}

    def initialize_database():
        with get_db() as db:
            db.execute("""CREATE TABLE IF NOT EXISTS contacts (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                name TEXT NOT NULL,
                email TEXT NOT NULL DEFAULT '',
                notes TEXT NOT NULL DEFAULT '',
                created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
            )""")
            db.executescript("""
                CREATE TABLE IF NOT EXISTS Clientes (
                    ID_Cliente INTEGER PRIMARY KEY AUTOINCREMENT,
                    Nombre TEXT NOT NULL,
                    Apellidos TEXT NOT NULL DEFAULT '',
                    NIF_CIF TEXT NOT NULL DEFAULT '',
                    Direccion TEXT NOT NULL DEFAULT '',
                    Telefono TEXT NOT NULL DEFAULT '',
                    Email TEXT NOT NULL DEFAULT ''
                );
                CREATE TABLE IF NOT EXISTS Productos (
                    ID_Producto INTEGER PRIMARY KEY AUTOINCREMENT,
                    Nombre_Producto TEXT NOT NULL,
                    Categoria TEXT NOT NULL DEFAULT '',
                    Precio_Unitario REAL NOT NULL DEFAULT 0 CHECK (Precio_Unitario >= 0),
                    Stock_Actual INTEGER NOT NULL DEFAULT 0 CHECK (Stock_Actual >= 0),
                    Imagenes TEXT NOT NULL DEFAULT ''
                );
                CREATE TABLE IF NOT EXISTS Pedidos (
                    ID_Pedido INTEGER PRIMARY KEY AUTOINCREMENT,
                    ID_Cliente INTEGER NOT NULL,
                    Fecha_Pedido TEXT NOT NULL,
                    Estado TEXT NOT NULL DEFAULT 'Pendiente'
                        CHECK (Estado IN ('Pendiente', 'Pagado', 'Enviado')),
                    FOREIGN KEY (ID_Cliente) REFERENCES Clientes(ID_Cliente) ON DELETE RESTRICT
                );
                CREATE TABLE IF NOT EXISTS Detalle_Pedidos (
                    ID_Detalle INTEGER PRIMARY KEY AUTOINCREMENT,
                    ID_Pedido INTEGER NOT NULL,
                    ID_Producto INTEGER NOT NULL,
                    Cantidad INTEGER NOT NULL CHECK (Cantidad > 0),
                    FOREIGN KEY (ID_Pedido) REFERENCES Pedidos(ID_Pedido) ON DELETE CASCADE,
                    FOREIGN KEY (ID_Producto) REFERENCES Productos(ID_Producto) ON DELETE RESTRICT
                );
            """)
            product_columns = {column[1] for column in db.execute("PRAGMA table_info(Productos)")}
            if "Imagenes" not in product_columns:
                db.execute("ALTER TABLE Productos ADD COLUMN Imagenes TEXT NOT NULL DEFAULT ''")

    def required_text(field, label):
        value = request.form.get(field, "").strip()
        if not value:
            raise ValueError(f"El campo {label} es obligatorio.")
        return value

    def validated_sculpture_images(raw_value):
        urls = []
        for value in raw_value.splitlines():
            image_url = value.strip()
            if not image_url:
                continue
            parsed = urlparse(image_url)
            if (parsed.scheme != "https" or parsed.netloc != "raw.githubusercontent.com"
                    or not image_url.startswith(SCULPTURE_IMAGE_PREFIX)
                    or not Path(parsed.path).suffix.lower() in {".jpg", ".jpeg", ".png", ".gif", ".webp", ".avif"}):
                raise ValueError("Selecciona imágenes del repositorio Esculturas usando la galería.")
            if image_url not in urls:
                urls.append(image_url)
        return "\n".join(urls)

    @app.get("/")
    def index():
        with get_db() as db:
            counts = {
                "clientes": db.execute("SELECT COUNT(*) FROM Clientes").fetchone()[0],
                "productos": db.execute("SELECT COUNT(*) FROM Productos").fetchone()[0],
                "pedidos": db.execute("SELECT COUNT(*) FROM Pedidos").fetchone()[0],
            }
        return render_template("dashboard.html", counts=counts)

    @app.get("/clientes")
    def clientes():
        with get_db() as db:
            rows = db.execute("SELECT * FROM Clientes ORDER BY Nombre, Apellidos").fetchall()
        return render_template("clientes.html", rows=rows)

    @app.route("/clientes/nuevo", methods=["GET", "POST"])
    @app.route("/clientes/<int:client_id>/editar", methods=["GET", "POST"])
    def cliente_form(client_id=None):
        with get_db() as db:
            row = db.execute("SELECT * FROM Clientes WHERE ID_Cliente = ?", (client_id,)).fetchone() if client_id else None
            if client_id and row is None:
                abort(404)
            if request.method == "POST":
                check_csrf()
                values = [request.form.get(key, "").strip() for key in
                          ("Nombre", "Apellidos", "NIF_CIF", "Direccion", "Telefono", "Email")]
                try:
                    values[0] = required_text("Nombre", "Nombre")
                except ValueError as exc:
                    flash(str(exc), "error")
                    return render_template("cliente_form.html", row=request.form, editing=bool(client_id)), 400
                if client_id:
                    db.execute("UPDATE Clientes SET Nombre=?, Apellidos=?, NIF_CIF=?, Direccion=?, Telefono=?, Email=? WHERE ID_Cliente=?", (*values, client_id))
                else:
                    db.execute("INSERT INTO Clientes (Nombre, Apellidos, NIF_CIF, Direccion, Telefono, Email) VALUES (?, ?, ?, ?, ?, ?)", values)
                flash("Cliente guardado correctamente.", "success")
                return redirect(url_for("clientes"))
        return render_template("cliente_form.html", row=row, editing=bool(client_id))

    @app.post("/clientes/<int:client_id>/eliminar")
    def cliente_delete(client_id):
        check_csrf()
        try:
            with get_db() as db:
                db.execute("DELETE FROM Clientes WHERE ID_Cliente = ?", (client_id,))
            flash("Cliente eliminado.", "success")
        except sqlite3.IntegrityError:
            flash("No se puede eliminar: el cliente tiene pedidos asociados.", "error")
        return redirect(url_for("clientes"))

    @app.get("/productos")
    def productos():
        with get_db() as db:
            rows = db.execute("SELECT * FROM Productos ORDER BY Nombre_Producto").fetchall()
        return render_template("productos.html", rows=rows)

    @app.route("/productos/nuevo", methods=["GET", "POST"])
    @app.route("/productos/<int:product_id>/editar", methods=["GET", "POST"])
    def producto_form(product_id=None):
        with get_db() as db:
            row = db.execute("SELECT * FROM Productos WHERE ID_Producto = ?", (product_id,)).fetchone() if product_id else None
            if product_id and row is None:
                abort(404)
            if request.method == "POST":
                check_csrf()
                name = request.form.get("Nombre_Producto", "").strip()
                category = request.form.get("Categoria", "").strip()
                try:
                    if not name:
                        raise ValueError("El nombre del producto es obligatorio.")
                    price = float(request.form.get("Precio_Unitario", "0").replace(",", "."))
                    stock = int(request.form.get("Stock_Actual", "0"))
                    image_urls = validated_sculpture_images(request.form.get("Imagenes", ""))
                    if price < 0 or stock < 0:
                        raise ValueError("El precio y el stock no pueden ser negativos.")
                except ValueError as exc:
                    flash(str(exc) or "Introduce un precio y un stock válidos.", "error")
                    return render_template("producto_form.html", row=request.form, editing=bool(product_id)), 400
                if product_id:
                    db.execute("UPDATE Productos SET Nombre_Producto=?, Categoria=?, Precio_Unitario=?, Stock_Actual=?, Imagenes=? WHERE ID_Producto=?", (name, category, price, stock, image_urls, product_id))
                else:
                    db.execute("INSERT INTO Productos (Nombre_Producto, Categoria, Precio_Unitario, Stock_Actual, Imagenes) VALUES (?, ?, ?, ?, ?)", (name, category, price, stock, image_urls))
                flash("Producto guardado correctamente.", "success")
                return redirect(url_for("productos"))
        return render_template("producto_form.html", row=row, editing=bool(product_id))

    @app.post("/productos/<int:product_id>/eliminar")
    def producto_delete(product_id):
        check_csrf()
        try:
            with get_db() as db:
                db.execute("DELETE FROM Productos WHERE ID_Producto = ?", (product_id,))
            flash("Producto eliminado.", "success")
        except sqlite3.IntegrityError:
            flash("No se puede eliminar: el producto aparece en detalles de pedidos.", "error")
        return redirect(url_for("productos"))

    @app.get("/pedidos")
    def pedidos():
        with get_db() as db:
            rows = db.execute("""SELECT p.ID_Pedido, p.Fecha_Pedido, p.Estado,
                c.Nombre, c.Apellidos,
                COALESCE(SUM(d.Cantidad * pr.Precio_Unitario), 0) AS Total
                FROM Pedidos p JOIN Clientes c ON c.ID_Cliente=p.ID_Cliente
                LEFT JOIN Detalle_Pedidos d ON d.ID_Pedido=p.ID_Pedido
                LEFT JOIN Productos pr ON pr.ID_Producto=d.ID_Producto
                GROUP BY p.ID_Pedido ORDER BY p.ID_Pedido DESC""").fetchall()
        return render_template("pedidos.html", rows=rows)

    @app.route("/pedidos/nuevo", methods=["GET", "POST"])
    @app.route("/pedidos/<int:order_id>/editar", methods=["GET", "POST"])
    def pedido_form(order_id=None):
        with get_db() as db:
            clients = db.execute("SELECT ID_Cliente, Nombre, Apellidos FROM Clientes ORDER BY Nombre, Apellidos").fetchall()
            row = db.execute("SELECT * FROM Pedidos WHERE ID_Pedido=?", (order_id,)).fetchone() if order_id else None
            if order_id and row is None:
                abort(404)
            if request.method == "POST":
                check_csrf()
                try:
                    client_id = int(request.form.get("ID_Cliente", ""))
                    if not db.execute("SELECT 1 FROM Clientes WHERE ID_Cliente=?", (client_id,)).fetchone():
                        raise ValueError("Selecciona un cliente válido.")
                    order_date = required_text("Fecha_Pedido", "Fecha del pedido")
                    date.fromisoformat(order_date)
                    status = request.form.get("Estado", "")
                    if status not in STATUSES:
                        raise ValueError("Selecciona un estado válido.")
                except (ValueError, TypeError):
                    flash("Revisa el cliente, la fecha y el estado del pedido.", "error")
                    return render_template("pedido_form.html", row=request.form, clients=clients, statuses=STATUSES, editing=bool(order_id)), 400
                if order_id:
                    db.execute("UPDATE Pedidos SET ID_Cliente=?, Fecha_Pedido=?, Estado=? WHERE ID_Pedido=?", (client_id, order_date, status, order_id))
                    saved_id = order_id
                else:
                    cursor = db.execute("INSERT INTO Pedidos (ID_Cliente, Fecha_Pedido, Estado) VALUES (?, ?, ?)", (client_id, order_date, status))
                    saved_id = cursor.lastrowid
                flash("Pedido guardado correctamente.", "success")
                return redirect(url_for("pedido_detail", order_id=saved_id))
        return render_template("pedido_form.html", row=row, clients=clients, statuses=STATUSES, editing=bool(order_id))

    @app.get("/pedidos/<int:order_id>")
    def pedido_detail(order_id):
        with get_db() as db:
            order = db.execute("""SELECT p.*, c.Nombre, c.Apellidos FROM Pedidos p
                JOIN Clientes c ON c.ID_Cliente=p.ID_Cliente WHERE p.ID_Pedido=?""", (order_id,)).fetchone()
            if order is None:
                abort(404)
            products = db.execute("SELECT ID_Producto, Nombre_Producto, Precio_Unitario, Stock_Actual FROM Productos ORDER BY Nombre_Producto").fetchall()
            lines = db.execute("""SELECT d.ID_Detalle, d.Cantidad, pr.Nombre_Producto,
                pr.Precio_Unitario, d.Cantidad * pr.Precio_Unitario AS Subtotal
                FROM Detalle_Pedidos d JOIN Productos pr ON pr.ID_Producto=d.ID_Producto
                WHERE d.ID_Pedido=? ORDER BY d.ID_Detalle""", (order_id,)).fetchall()
        total = sum(line["Subtotal"] for line in lines)
        return render_template("pedido_detail.html", order=order, products=products, lines=lines, total=total)

    @app.post("/pedidos/<int:order_id>/detalles")
    def detalle_add(order_id):
        check_csrf()
        try:
            product_id = int(request.form.get("ID_Producto", ""))
            quantity = int(request.form.get("Cantidad", ""))
            if quantity <= 0:
                raise ValueError
            with get_db() as db:
                if not db.execute("SELECT 1 FROM Pedidos WHERE ID_Pedido=?", (order_id,)).fetchone():
                    abort(404)
                product = db.execute("SELECT Stock_Actual FROM Productos WHERE ID_Producto=?", (product_id,)).fetchone()
                if product is None:
                    raise ValueError
                if quantity > product["Stock_Actual"]:
                    flash("La cantidad supera el stock actual del producto.", "error")
                    return redirect(url_for("pedido_detail", order_id=order_id))
                db.execute("INSERT INTO Detalle_Pedidos (ID_Pedido, ID_Producto, Cantidad) VALUES (?, ?, ?)", (order_id, product_id, quantity))
            flash("Producto añadido al pedido.", "success")
        except (ValueError, TypeError):
            flash("Selecciona un producto y una cantidad válida.", "error")
        return redirect(url_for("pedido_detail", order_id=order_id))

    @app.post("/pedidos/<int:order_id>/detalles/<int:detail_id>/eliminar")
    def detalle_delete(order_id, detail_id):
        check_csrf()
        with get_db() as db:
            db.execute("DELETE FROM Detalle_Pedidos WHERE ID_Detalle=? AND ID_Pedido=?", (detail_id, order_id))
        flash("Línea eliminada del pedido.", "success")
        return redirect(url_for("pedido_detail", order_id=order_id))

    @app.post("/pedidos/<int:order_id>/eliminar")
    def pedido_delete(order_id):
        check_csrf()
        with get_db() as db:
            db.execute("DELETE FROM Pedidos WHERE ID_Pedido=?", (order_id,))
        flash("Pedido eliminado.", "success")
        return redirect(url_for("pedidos"))

    initialize_database()
    return app


app = create_app()

if __name__ == "__main__":
    app.run(host="127.0.0.1", port=5000, debug=False)
