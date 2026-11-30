from urllib.parse import urlsplit
from datetime import datetime

from nicegui import ui

from dal.order import Order
from dal.project import Project
from dal.supplier import Supplier
from dal.worker import Worker
from pages.layout import add_shared_navigation


@ui.page('/order-request')
def order_request_page() -> None:
    ui.add_head_html("""
        <style>
            body {
                background: radial-gradient(circle at top, #1f2937 0, #111827 55%, #0b1220 100%);
            }
            .order-request-shell { direction: rtl; }
            @media (max-width: 600px) {
                .order-request-card {
                    border-radius: 18px !important;
                    padding: 16px !important;
                }
                .order-request-fields {
                    flex-direction: column;
                    align-items: stretch !important;
                }
            }
        </style>
    """)

    workers = Worker.find_all().to_list()
    projects = Project.find_all().to_list()
    suppliers = Supplier.find_all().to_list()
    worker_options = {worker.id: worker.id for worker in workers}
    project_options = {project.id: project.id for project in projects}
    projects_by_name = {project.id: project for project in projects}
    supplier_options = {supplier.id: supplier.id for supplier in suppliers}
    suppliers_by_name = {supplier.id: supplier for supplier in suppliers}

    with ui.column().classes(
        'order-request-shell w-full min-h-screen items-center justify-center px-3 py-6'
    ):
        add_shared_navigation('/order-request')
        with ui.card().classes(
            'order-request-card w-full max-w-[760px] rounded-3xl p-6'
        ).style(
            'background: rgba(15, 23, 42, 0.94); '
            'border: 1px solid rgba(148, 163, 184, 0.14);'
        ):
            with ui.row().classes('items-center gap-3 mb-5'):
                ui.icon('shopping_cart').classes('text-3xl text-sky-400')
                with ui.column().classes('gap-0'):
                    ui.label('בקשת הזמנה').classes(
                        'text-2xl font-bold text-white'
                    )
                    ui.label('מלא את פרטי המוצר וההזמנה').classes(
                        'text-sm text-slate-400'
                    )

            if not workers or not projects or not suppliers:
                missing = []
                if not workers:
                    missing.append('עובדים')
                if not projects:
                    missing.append('פרויקטים')
                if not suppliers:
                    missing.append('ספקים')
                ui.label(
                    f'כדי להגיש בקשה יש להוסיף תחילה: {", ".join(missing)}.'
                ).classes('mb-4 text-sm text-amber-300')

            with ui.row().classes('order-request-fields w-full gap-3 mb-4'):
                project_input = ui.select(
                    project_options,
                    label='פרויקט',
                ).props('outlined clearable').classes('grow min-w-[180px]')

                supplier_input = ui.select(
                    supplier_options,
                    label='ספק',
                ).props('outlined clearable').classes('grow min-w-[180px]')

                worker_input = ui.select(
                    worker_options,
                    label='מבקש ההזמנה',
                ).props('outlined clearable').classes('grow min-w-[180px]')

            def update_requester_from_project() -> None:
                project = projects_by_name.get(project_input.value)
                if project:
                    worker_input.value = (
                        project.owner if project.owner in worker_options else None
                    )

            project_input.on_value_change(
                lambda _: update_requester_from_project()
            )

            product_input = ui.input(
                label='שם המוצר',
                placeholder='הזן את שם המוצר',
            ).props('outlined clearable').classes('w-full mb-4')

            with ui.row().classes('order-request-fields w-full items-center gap-3 mb-4'):
                amount_input = ui.number(
                    label='כמות',
                    value=1,
                    min=1,
                    step=1,
                ).props('outlined').classes('grow min-w-[180px]')

                url_input = ui.input(
                    label='קישור למוצר',
                    placeholder='https://example.com/product',
                ).props('outlined clearable type=url').classes('grow min-w-[180px]')

                urgent_input = ui.switch('הזמנה דחופה').classes('text-slate-200')

            url_requirement_label = ui.label().classes(
                'mb-3 text-sm text-amber-300'
            )

            def update_url_requirement() -> None:
                supplier = suppliers_by_name.get(supplier_input.value)
                if supplier and supplier.require_url:
                    url_requirement_label.text = (
                        'קישור למוצר חובה עבור הספק שנבחר. יש להזין כתובת מלאה '
                        'המתחילה ב-http:// או https://.'
                    )
                elif supplier:
                    url_requirement_label.text = (
                        'קישור למוצר אינו חובה עבור הספק שנבחר. אם מזינים קישור, '
                        'יש להשתמש בכתובת מלאה המתחילה ב-http:// או https://.'
                    )
                else:
                    url_requirement_label.text = (
                        'יש להזין כתובת מלאה המתחילה ב-http:// או https://.'
                    )

            supplier_input.on_value_change(
                lambda _: update_url_requirement()
            )
            update_url_requirement()

            notes_input = ui.textarea(
                label='הערות (לא חובה)',
                placeholder='פרטים נוספים לבקשה',
            ).props('outlined').classes('w-full mb-5')

            ui.button(
                'שליחת בקשה',
                icon='send',
                on_click=lambda: submit_order_request(),
            ).props('unelevated').classes(
                'min-h-[44px] px-5'
            ).style(
                'background: linear-gradient(135deg, #38bdf8, #2563eb); '
                'border-radius: 12px;'
            )

        def submit_order_request() -> None:
            project_name = project_input.value
            supplier_name = supplier_input.value
            worker_name = worker_input.value
            product_name = (product_input.value or '').strip()
            url = (url_input.value or '').strip() or None
            notes = (notes_input.value or '').strip() or None
            amount_value = amount_input.value

            if not project_name or not supplier_name or not worker_name:
                ui.notify('יש לבחור פרויקט, ספק ומבקש הזמנה.', type='warning')
                return
            if not product_name:
                ui.notify('יש להזין שם מוצר.', type='warning')
                return
            if (
                amount_value is None
                or amount_value < 1
                or not float(amount_value).is_integer()
            ):
                ui.notify('הכמות חייבת להיות מספר שלם וחיובי.', type='warning')
                return

            supplier = suppliers_by_name.get(supplier_name)
            if supplier is None:
                ui.notify('הספק שנבחר אינו זמין.', type='warning')
                return
            if supplier.require_url and not url:
                ui.notify('הספק דורש קישור למוצר.', type='warning')
                return
            if url:
                parsed_url = urlsplit(url)
                if parsed_url.scheme not in {'http', 'https'} or not parsed_url.netloc:
                    ui.notify(
                        'יש להזין קישור מלא המתחיל ב-http:// או https://.',
                        type='warning',
                    )
                    return

            Order(
                project=project_name,
                supplier=supplier_name,
                worker=worker_name,
                product_name=product_name,
                amount=int(amount_value),
                notes=notes,
                url=url,
                is_orgent=urgent_input.value,
                status='מחכה לאישור',
                order_date=datetime.now(),
            ).insert()

            product_input.value = ''
            amount_input.value = 1
            url_input.value = ''
            notes_input.value = ''
            urgent_input.value = False
            ui.notify('בקשת ההזמנה נשלחה בהצלחה.', type='positive')
            ui.navigate.to('/orders')
