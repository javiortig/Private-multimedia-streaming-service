"""Gestiona la sesión de invitado que usan las pruebas de Moonfin en Firefox.

Recibe una página de Playwright, el origen del laboratorio y las
credenciales que aporta el ensayo. Entrega al ensayo la sesión de Jellyfin
y solicita su cierre al salir del contexto.
"""

from contextlib import contextmanager
import re
from urllib.parse import urlsplit


@contextmanager
def guest_session(page, origin, username, password):
    """Autentica al invitado en Moonfin y cierra su sesión al salir.

    Navega en ``page`` a Moonfin Web en ``origin`` e inicia sesión con
    ``username`` y ``password``. Cede el JSON de autenticación de la cuenta
    oculta y sin privilegios de administración. Una vez recibida la sesión,
    usa su token para pedir el cierre aunque el ensayo falle.

    Lanza ``RuntimeError`` si el formulario falla, si se rechaza el acceso,
    si la cuenta difiere del invitado esperado o si Jellyfin rechaza el cierre.
    """
    page.goto(f"{origin}/Moonfin/Web/")
    # Flutter construye el árbol accesible al activar este control.
    page.locator("flt-semantics-placeholder").evaluate("control => control.click()")
    page.get_by_role("button", name=re.compile(r"^Laboratorio multimedia .*•")).click()
    page.get_by_role("button", name="Contraseña", exact=True).click()
    for label, value in (("Nombre de usuario", username), ("Contraseña", password)):
        # Flutter puede sustituir el input al enfocarlo. Solo se envía el formulario completo.
        for _ in range(3):
            page.get_by_role("textbox", name=label, exact=True).click()
            field = page.locator(f'input[aria-label="{label}"]:focus')
            field.fill(value)
            if field.input_value() == value:
                break
        else:
            raise RuntimeError(f"El formulario no registró el campo {label}.")
        field.press("Tab")
    with page.expect_response(lambda response: urlsplit(response.url).path == "/Users/AuthenticateByName") as login:
        page.get_by_role("button", name="Iniciar sesión", exact=True).click()
    if not login.value.ok:
        raise RuntimeError(f"Moonfin rechazó el acceso de {username} con HTTP {login.value.status}.")
    session = login.value.json()
    user = session["User"]
    try:
        if user["Name"] != username or user["Policy"]["IsAdministrator"] or not user["Policy"]["IsHidden"]:
            raise RuntimeError(f"El formulario no abrió la sesión de invitado de {username}.")
        yield session
    finally:
        logout = page.request.post(f"{origin}/Sessions/Logout", headers={
            "Authorization": f'MediaBrowser Token="{session["AccessToken"]}"',
        })
        if not logout.ok:
            raise RuntimeError(f"Jellyfin rechazó el cierre de sesión con HTTP {logout.status}.")
