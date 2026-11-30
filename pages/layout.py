from functools import partial

from nicegui import app, ui


PAGES = (
    ('/workers', 'ניהול עובדים'),
    ('/suppliers', 'ניהול ספקים'),
    ('/projects', 'ניהול פרויקטים'),
    ('/order-request', 'בקשת הזמנה'),
    ('/orders', 'צפייה בהזמנות'),
    ('/admin', 'כניסת מנהל'),
)
ADMIN_ONLY_PATHS = {'/workers', '/suppliers', '/projects'}


def require_admin() -> bool:
    if app.storage.user.get('is_admin', False):
        return True

    ui.notify('הדף זמין למנהל בלבד.', type='warning')
    ui.navigate.to('/admin')
    return False


async def logout_admin() -> None:
    app.storage.user.pop('is_admin', None)
    await ui.run_javascript(
        "document.cookie = 'sps_is_admin=false; path=/; max-age=31536000; SameSite=Lax';"
    )
    ui.notify('יצאת ממצב מנהל.', type='positive')
    ui.navigate.to('/orders')


def add_shared_navigation(current_path: str) -> None:
    is_admin = app.storage.user.get('is_admin', False)
    with ui.row().classes(
        'w-full max-w-[1100px] flex-wrap items-center justify-between gap-4 mb-5'
    ):
        with ui.row().classes('items-center gap-3'):
            ui.image('/images/Logo.jpg').classes(
                'h-12 w-auto max-w-[200px] rounded-xl object-contain'
            )
            with ui.column().classes(
                'gap-0 text-xs font-semibold leading-4 text-slate-200'
            ):
                ui.label('מערכת')
                ui.label('ניהול')
                ui.label('הזמנות')

        with ui.button(icon='menu').props('flat round dense').classes(
            'text-sky-300'
        ):
            with ui.menu().classes('min-w-[220px]'):
                ui.label('ניווט').classes(
                    'px-4 py-2 text-xs font-semibold text-slate-400'
                )
                ui.separator()
                for path, label in PAGES:
                    if path in ADMIN_ONLY_PATHS and not is_admin:
                        continue
                    if path == '/admin' and is_admin:
                        continue
                    ui.menu_item(
                        f'✓ {label}' if path == current_path else label,
                        on_click=partial(ui.navigate.to, path),
                    )
                if is_admin:
                    ui.separator()
                    ui.menu_item('יציאה ממנהל', on_click=logout_admin)
