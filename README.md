# Pañol de informática

Aplicación Django para gestionar el préstamo de materiales de un pañol de informática. Permite controlar existencias, armar kits, solicitar materiales y registrar entregas y devoluciones parciales. La interfaz está disponible en modo claro y oscuro, en español de Chile y con zona horaria `America/Santiago`.

![Inicio del Pañol con indicadores y una tabla de solicitudes y préstamos](readme-media/inicio.webp)

*Inicio del Pañol en modo claro. Las capturas se generaron con datos ficticios.*

## Pantallas

| Inventario | Mi carrito |
| --- | --- |
| [![Inventario con existencias, mínimos y búsqueda por categoría](readme-media/inventario.webp)](readme-media/inventario.webp) | [![Carrito en modo oscuro con artículos seleccionados y búsqueda de kits](readme-media/carrito.webp)](readme-media/carrito.webp) |
| Consulta las cantidades disponibles y detecta artículos bajo el mínimo. | Busca kits y artículos y arma un pedido para enviar o reutilizar. |

## Uso del pañol

**ADMIN** y **MANAGER** administran inventario, kits, solicitudes, entregas y devoluciones. **RESTRICTED** prepara carritos, guarda pedidos para repetirlos y consulta sus propias solicitudes y préstamos. Los kits usan las existencias de sus componentes. Docente y estudiante son tipos de solicitud.

1. En **Catálogos del pañol**, registra una categoría. Áreas/carreras/asignaturas son opcionales.
2. En **Inventario**, registra artículos y cantidades iniciales. Para cambiar cantidades después, usa **Ajustar existencias** con motivo.
3. En **Kits del pañol**, prepara conjuntos de artículos por cantidad.
4. En **Mi carrito**, agrega artículos/kits, guarda el pedido con un nombre o envía una solicitud. Para modificar un pedido guardado, cárgalo, edita el carrito y guarda con el mismo nombre confirmando su actualización.
5. Un operador aprueba o rechaza la solicitud. **Aprobar no reserva ni descuenta**. **Confirmar entrega** crea el préstamo y descuenta todo de forma atómica. También puede entregar un préstamo directo desde su carrito a una cuenta habilitada.
6. **Registrar devolución** admite recepciones parciales por artículo. Solo las unidades utilizables vuelven a disponibles; daños quedan separados y pérdidas como incidencias justificadas, sin sanciones automáticas.

En **Inicio** puedes filtrar la tabla de documentos desde los indicadores y abrir un resumen de cada solicitud o préstamo pulsando su folio. Los operadores ven cifras globales y los solicitantes ven las de sus propios documentos. **Movimientos** registra el operador, la fecha, el motivo y el documento de origen de cada movimiento.

Si olvidaste tu contraseña, usa la ayuda del login y comunícate con el administrador de la plataforma. Este proyecto no envía enlaces de recuperación por correo; las URLs antiguas muestran la misma orientación y no aceptan restablecimientos por token. El administrador autorizado conserva la acción de restablecimiento del listado de usuarios. El menú de cuenta incluye perfil, seguridad y cierre de sesión, sin acceso a correo electrónico. El cambio de tu propia contraseña con sesión y MFA siguen disponibles.

### Seguimiento académico y búsqueda

En **Mi carrito** puedes buscar artículos por nombre o código y filtrar por categoría. Los resultados están paginados y los kits tienen su propio buscador. En **Catálogos del pañol → Asignaturas → Equipamiento**, una cuenta con cargo **ADMIN** configura el equipamiento previsto y los docentes de cada carrera, asignatura y período. También puede entrar por la pestaña **Equipamiento por asignatura**. Las cuentas activas con cargo **RESTRICTED** se pueden asignar como docentes. Los registros históricos se conservan si cambia su cargo.

Los informes para **ADMIN** distinguen solicitudes de docentes y estudiantes, unidades solicitadas y entregas realizadas. En **Uso por asignatura** y **Adicionales**, los filtros siguen el orden período → carrera → asignatura → docente. También se puede consultar la frecuencia de solicitudes y la inactividad de artículos por semanas, meses o años. Cada solicitud académica conserva su contexto y la pauta vigente al enviarla. Los pedidos pueden incluir artículos adicionales y también se pueden hacer pedidos generales sin contexto académico.

## Instalar

La versión verificada usa **Python 3.12.16 y Django 5.2.20 LTS**. El archivo [`.python-version`](.python-version) registra la versión esperada de Python. Para clonar el proyecto, ejecuta:

```bash
git clone --depth 1 --single-branch --branch main https://github.com/fersrm/PANOL.git
cd PANOL
```

Con Python 3.12.16 instalado, crea un entorno virtual e instala las dependencias. En Linux:

```bash
python3.12 -m venv .venv
source .venv/bin/activate
python -m pip install --upgrade pip==26.2.2
python -m pip install --require-hashes -r requirements.txt
python -m pip check
```

En Windows comprueba primero `py -3.12 --version`: debe indicar 3.12.16. Crea el entorno con `py -3.12 -m venv .venv` y actívalo con `.\.venv\Scripts\Activate.ps1`. Después ejecuta los mismos comandos de instalación y comprobación de dependencias. Si usas uv para obtener el runtime parcheado, `uv venv --python 3.12.16 --seed .venv` prepara el entorno; no copies entornos de otros equipos.

Para actualizar una instalación existente, conserva el entorno anterior y valida uno nuevo antes de sustituirlo. Instala el lock con hashes en el nuevo entorno y ejecuta `pip check`. Las migraciones se gestionan como un paso aparte según la sección de instalación del esquema.

[`requirements.txt`](requirements.txt) fija las dependencias directas y transitivas, con hashes de sus distribuciones. Tailwind 4.3.0 usa un binario standalone y su CSS compilado se versiona en `theme/static/css/dist/styles.css`.

## Configuración de cada instalación

Crea `.env` en la raíz, protegido y excluido de Git. En una instalación nueva genera una clave propia con:

```bash
python -c "from django.core.management.utils import get_random_secret_key; print(get_random_secret_key())"
```

Guarda el resultado únicamente en el entorno de esa instalación. Al actualizar o trasladar una instalación existente, conserva su `SECRET_KEY` para mantener las firmas y sesiones existentes. Respalda conjuntamente configuración, base y archivos antes de actualizar. Los autenticadores MFA están en la base; el adaptador actual de allauth no añade cifrado a sus secretos, por lo que la base y sus respaldos requieren protección propia.

### Desarrollo local · HTTP

Usa una clave exclusiva de desarrollo y estos valores en tu `.env` local:

```dotenv
SECRET_KEY=<genera-una-clave-unica>
DEBUG=True
ALLOWED_HOSTS=127.0.0.1,localhost
CSRF_TRUSTED_ORIGINS=http://127.0.0.1:8000,http://localhost:8000
SECURE_SSL_REDIRECT=False
SESSION_COOKIE_SECURE=False
CSRF_COOKIE_SECURE=False
SECURE_HSTS_SECONDS=0
```

### Producción · HTTPS

Usa una clave exclusiva de esa instalación y reemplaza el dominio de ejemplo por el del servidor:

```dotenv
SECRET_KEY=<genera-una-clave-unica-para-esta-instalacion>
DEBUG=False
ALLOWED_HOSTS=plataforma.example.org
CSRF_TRUSTED_ORIGINS=https://plataforma.example.org
SECURE_SSL_REDIRECT=True
SESSION_COOKIE_SECURE=True
CSRF_COOKIE_SECURE=True
SECURE_HSTS_SECONDS=3600
```

Las variables anteriores se leen en `core/settings.py`. La base se selecciona en `.env` con `DATABASE_URL=sqlite:///db.sqlite3`; si se omite, se conserva SQLite en `db.sqlite3`. Las rutas SQLite relativas parten de la raíz del proyecto. [`.env.example`](.env.example) incluye la configuración local y alternativas comentadas para PostgreSQL y MySQL: activa solo una `DATABASE_URL`, crea la base e instala el controlador correspondiente (`psycopg` o `mysqlclient`) antes de cambiar de motor. Cambiar la URL no traslada los datos existentes. El correo sigue usando consola; configurar SMTP requiere adaptar y verificar los settings.

La configuración confía en `HTTP_X_FORWARDED_PROTO=https`. Comprueba que el proxy del destino establezca ese encabezado y controle los valores enviados por el cliente. Las pruebas usan `core.test_settings`, que no lee `.env`; no uses esos settings para servir la aplicación.

### CSP y caché HTTP

Django bloquea recursos que la política CSP no autoriza. Durante una comprobación temporal, `CSP_REPORT_ONLY=True` muestra infracciones en la consola del navegador sin bloquearlas con esta política. Usa `CSP_REPORT_ONLY=False` o deja la variable ausente para activar el bloqueo.

Django envía `Cache-Control: no-store` en HTML y respuestas sensibles. Si Nginx o una CDN sirven archivos directamente, comprueba sus propias reglas de caché y acceso para fotos de perfil en `/media/`. Aplica la caché pública únicamente a assets públicos y conserva las cabeceras de protección al reenviar respuestas de Django.

### Confirmación de acceso en 2FA

allauth 65.23.4 pide confirmar el acceso al activar o desactivar TOTP y al generar nuevos códigos de recuperación, incluso tras un inicio de sesión reciente. Pañol admite la contraseña y, si ya tienes MFA, un código de la aplicación autenticadora o un código de recuperación.

## Instalación del esquema y cuenta inicial

La configuración normal usa SQLite en `db.sqlite3`. Sobre una **instalación nueva y una base vacía**, prepara tablas y la cuenta inicial:

```bash
python manage.py migrate
python manage.py createsuperuser
```

En el administrador Django (`/admin/`), crea un cargo con código **ADMIN** y asígnalo al perfil de la cuenta operadora. **Registro** y el seguimiento académico comprueban el cargo asignado en el perfil.

Para actualizar una base existente, respalda la base y ensaya la actualización en una copia. Revisa las migraciones pendientes con `python manage.py migrate --plan` y aplica las previstas en la base de destino con `python manage.py migrate`. Las migraciones de [PanolApp](PanolApp/migrations/) crean las tablas del pañol e incorporan el seguimiento académico. Las solicitudes anteriores conservan el campo Profesor como texto histórico. Para revisar una actualización de allauth, consulta `python manage.py verificar_actualizacion_allauth --help`.

Para iniciar desarrollo con el `.env` HTTP descrito arriba:

```bash
python manage.py runserver
```

## CI y verificación local

El workflow [CI Django](.github/workflows/ci.yml) se ejecuta en cada push a `main`, en pull requests hacia `main` y bajo ejecución manual. Usa Ubuntu 24.04 y Python 3.12.16, instala dependencias con hashes y ejecuta `pip check` y las comprobaciones siguientes con `core.test_settings`.

```bash
python manage.py check --settings=core.test_settings
python manage.py makemigrations --check --dry-run --settings=core.test_settings
python manage.py test UsuarioApp homeApp PanolApp --noinput --settings=core.test_settings
```

`core.test_settings` usa SQLite en memoria, correo y caché locales y archivos temporales. La suite cubre permisos del pañol, inventario, préstamos, devoluciones, seguimiento académico y regresiones de la base. [Historial de ejecuciones](https://github.com/fersrm/PANOL/actions/workflows/ci.yml).

## Preparar el servidor

Configura el `.env` de producción descrito arriba y prepara el servidor WSGI según tu hosting. La entrada es `core.wsgi:application` (módulo `core.wsgi`, objeto `application`); el servidor WSGI no está incluido en las dependencias actuales.

```bash
python manage.py check --deploy
python manage.py collectstatic --noinput
```

Sirve `/static/` desde `staticfiles/` y `/media/` desde `media/`. La base y las subidas necesitan almacenamiento persistente, permisos y respaldo/restauración propios: clonar el código no recupera cuentas, MFA ni fotos. Configura correo, logs y acceso según la instalación. Axes y preventconcurrentlogins permanecen desactivados. `runserver` es solo para desarrollo. El alojamiento y el servidor WSGI se configuran por instalación.

## Personalizar y mantener liviana la copia

Los colores se centralizan en `static/css/tokens.css`. Si cambias clases, plantillas o fuentes Tailwind, recompila:

```bash
python manage.py tailwind --settings=core.test_settings install
python manage.py tailwind --settings=core.test_settings build
```

Conserva las raíces de fuentes en `theme/static_src/src/styles.css` y versiona el CSS compilado. Cambiar valores de colores existentes no exige compilar.

El README y sus capturas en `readme-media/` se versionan juntos. Los archivos de configuración de cada instalación, bases de datos, archivos subidos y documentos internos del proyecto se mantienen fuera del repositorio.
