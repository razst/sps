import hmac

from nicegui import app, ui

from pages.layout import add_shared_navigation, logout_admin


ADMIN_PIN = '11223344'


@ui.page('/admin')
def admin_page() -> None:
    ui.add_head_html("""
        <style>
            body {
                background: radial-gradient(circle at top, #1f2937 0, #111827 55%, #0b1220 100%);
            }
            .admin-shell { direction: rtl; }
        </style>
    """)

    with ui.column().classes(
        'admin-shell w-full min-h-screen items-center justify-center px-3 py-6'
    ):
        add_shared_navigation('/admin')
        with ui.card().classes(
            'w-full max-w-[480px] rounded-3xl p-6'
        ).style(
            'background: rgba(15, 23, 42, 0.94); '
            'border: 1px solid rgba(148, 163, 184, 0.14);'
        ):
            ui.label('כניסה למנהל').classes(
                'text-2xl font-bold text-white mb-4'
            )

            if app.storage.user.get('is_admin', False):
                ui.label('אתה מחובר כמנהל במכשיר זה.').classes(
                    'mb-4 text-slate-300'
                )

                ui.button(
                    'יציאה ממצב מנהל',
                    icon='logout',
                    on_click=logout_admin,
                ).props('unelevated')
                return

            code_input = ui.input(
                label='קוד מנהל',
                password=True,
                password_toggle_button=True,
            ).props('outlined').classes('w-full mb-4')

            async def login() -> None:
                if hmac.compare_digest(
                    (code_input.value or '').strip(),
                    ADMIN_PIN,
                ):
                    app.storage.user['is_admin'] = True
                    await ui.run_javascript(
                        "document.cookie = 'sps_is_admin=true; path=/; max-age=31536000; SameSite=Lax';"
                    )
                    ui.notify('התחברת כמנהל.', type='positive')
                    ui.navigate.to('/orders')
                    return

                ui.notify('קוד מנהל שגוי.', type='negative')
                code_input.value = ''

            ui.button(
                'כניסה',
                icon='login',
                on_click=login,
            ).props('unelevated')
            code_input.on('keydown.enter', lambda: login())
