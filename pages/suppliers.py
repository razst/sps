from functools import partial

from nicegui import ui

from dal.supplier import Supplier
from pages.layout import add_shared_navigation, require_admin


@ui.page('/suppliers')
def suppliers_page() -> None:
    if not require_admin():
        return

    ui.add_head_html("""
        <style>
            body {
                background: radial-gradient(circle at top, #1f2937 0, #111827 55%, #0b1220 100%);
            }
            .suppliers-shell { direction: rtl; }
            .supplier-row {
                border: 1px solid rgba(148, 163, 184, 0.12);
                background: rgba(30, 41, 59, 0.72);
            }
            @media (max-width: 600px) {
                .suppliers-card {
                    border-radius: 18px !important;
                    padding: 16px !important;
                }
                .add-row {
                    flex-direction: column;
                    align-items: stretch !important;
                }
            }
        </style>
    """)

    with ui.column().classes(
        'suppliers-shell w-full min-h-screen items-center justify-center px-3 py-6'
    ):
        add_shared_navigation('/suppliers')
        with ui.card().classes(
            'suppliers-card w-full max-w-[960px] rounded-3xl p-6'
        ).style(
            'background: rgba(15, 23, 42, 0.94); '
            'border: 1px solid rgba(148, 163, 184, 0.14);'
        ):
            with ui.row().classes('w-full items-center justify-between mb-5'):
                with ui.row().classes('items-center gap-3'):
                    ui.icon('storefront').classes('text-3xl text-sky-400')
                    with ui.column().classes('gap-0'):
                        ui.label('ניהול ספקים').classes('text-2xl font-bold text-white')
                        ui.label('הוספה, צפייה ומחיקה של ספקים').classes(
                            'text-sm text-slate-400'
                        )

                supplier_count = ui.label('0 ספקים').classes(
                    'rounded-full px-3 py-1 text-sm text-sky-300'
                ).style('background: rgba(56, 189, 248, 0.10);')

            with ui.row().classes('add-row w-full items-center gap-3 mb-5'):
                name_input = ui.input(
                    placeholder='שם הספק',
                ).props('outlined clearable').classes('grow min-w-[180px]')

                phone_input = ui.input(
                    placeholder='טלפון (לא חובה)',
                ).props('outlined clearable type=tel').classes('grow min-w-[180px]')

                url_input = ui.input(
                    placeholder='כתובת אתר (לא חובה)',
                ).props('outlined clearable type=url').classes('grow min-w-[180px]')

                require_url_input = ui.switch('נדרש קישור למוצר בכל הזמנה').classes(
                    'text-slate-200'
                )

                ui.button(
                    'הוספת ספק',
                    icon='add_business',
                    on_click=lambda: add_supplier(),
                ).props('unelevated').classes(
                    'min-h-[44px] px-5'
                ).style(
                    'background: linear-gradient(135deg, #38bdf8, #2563eb); '
                    'border-radius: 12px;'
                )

            ui.separator().classes('mb-4').style(
                'background: rgba(148, 163, 184, 0.10);'
            )
            supplier_list = ui.column().classes('w-full gap-2')

        def refresh_suppliers() -> None:
            supplier_list.clear()
            suppliers = Supplier.find_all().to_list()
            supplier_count.text = f'{len(suppliers)} ספקים'

            with supplier_list:
                if not suppliers:
                    with ui.column().classes(
                        'w-full items-center py-10 text-slate-400'
                    ):
                        ui.icon('storefront').classes('text-5xl mb-2')
                        ui.label('אין ספקים במערכת')
                        ui.label('הוסף את הספק הראשון באמצעות הטופס למעלה').classes(
                            'text-sm'
                        )
                    return

                for supplier in suppliers:
                    with ui.row().classes(
                        'supplier-row w-full items-center rounded-xl px-4 py-3'
                    ):
                        with ui.row().classes('items-center gap-3 grow min-w-0'):
                            ui.icon('store').classes(
                                'rounded-full p-2 text-sky-400'
                            ).style('background: rgba(56, 189, 248, 0.10);')
                            with ui.column().classes('gap-1 min-w-0'):
                                ui.label(supplier.id).classes(
                                    'text-base font-medium text-slate-100'
                                )
                                if supplier.phone:
                                    ui.label(f'טלפון: {supplier.phone}').classes(
                                        'text-sm text-slate-400'
                                    )
                                else:
                                    ui.label('לא הוזן טלפון').classes(
                                        'text-sm text-slate-500'
                                    )
                                if supplier.url:
                                    ui.label(f'אתר: {supplier.url}').classes(
                                        'text-sm text-slate-400 break-all'
                                    )
                                else:
                                    ui.label('לא הוזנה כתובת אתר').classes(
                                        'text-sm text-slate-500'
                                    )
                                ui.label(
                                    'נדרשת כתובת למוצרים'
                                    if supplier.require_url
                                    else 'לא נדרשת כתובת למוצרים'
                                ).classes('text-xs text-slate-500')

                        ui.button(
                            icon='delete_outline',
                            on_click=partial(delete_supplier, supplier),
                        ).props('flat round').classes('text-red-400')

        def add_supplier() -> None:
            name = (name_input.value or '').strip()
            phone = (phone_input.value or '').strip() or None
            url = (url_input.value or '').strip() or None

            if not name:
                ui.notify('יש להזין שם ספק.', type='warning')
                return
            if Supplier.get(name).run() is not None:
                ui.notify('ספק בשם זה כבר קיים.', type='warning')
                return

            Supplier(
                id=name,
                phone=phone,
                url=url,
                require_url=require_url_input.value,
            ).insert()
            name_input.value = ''
            phone_input.value = ''
            url_input.value = ''
            require_url_input.value = False
            refresh_suppliers()
            ui.notify('הספק נוסף בהצלחה.', type='positive')

        def delete_supplier(supplier: Supplier) -> None:
            supplier.delete()
            ui.notify('הספק נמחק.', type='positive')
            refresh_suppliers()

        name_input.on('keydown.enter', lambda: add_supplier())
        phone_input.on('keydown.enter', lambda: add_supplier())
        url_input.on('keydown.enter', lambda: add_supplier())
        refresh_suppliers()
