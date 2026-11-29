# Gestión comercial básica

Aplicación web local con un diseño moderno y adaptable para gestionar clientes, productos y pedidos mediante Flask y SQLite.

## Requisitos e instalación

- Python 3.9 o posterior.
- SQLite está incluido con Python; no hace falta instalar un servidor de base de datos.

En Windows PowerShell, abre la carpeta del proyecto y ejecuta:

```powershell
python -m venv .venv
.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
python app.py
```

También puedes iniciar con doble clic en `inicio.bat` si creaste ese archivo. Abre <http://127.0.0.1:5000> y deja la consola abierta mientras usas la aplicación.

## Diseño moderno

La interfaz incluye navegación superior fija, fondo con degradados suaves, tarjetas del panel principal, botones claros, tablas adaptables y formularios accesibles con estados de foco visibles.

## Funcionalidades

- Clientes: nombre, apellidos, NIF/CIF, dirección, teléfono y email.
- Productos: nombre, categoría, precio unitario y stock entero.
- Pedidos: cliente, fecha y estado (Pendiente, Pagado o Enviado).
- Detalles de pedido: productos y cantidades; subtotal calculado con el precio unitario actual.
- Validación de stock al añadir líneas. El stock no se descuenta automáticamente.
- Protección CSRF básica en formularios de escritura y relaciones con claves foráneas.

Los datos se guardan en `instance/contacts.sqlite3`. La aplicación crea las tablas automáticamente y conserva la tabla de contactos anterior.

> Está pensada para uso local. No la publiques en Internet tal cual. Para un entorno real, configura una clave secreta fuerte en `SECRET_KEY` y aplica medidas adicionales de seguridad y despliegue.
