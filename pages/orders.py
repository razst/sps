from io import BytesIO
import json
from functools import partial
from urllib.parse import quote, urlsplit
from xml.etree import ElementTree
from zipfile import ZIP_DEFLATED, ZipFile

from nicegui import app, ui

from dal.order import Order
from dal.project import Project
from dal.supplier import Supplier
from dal.worker import Worker
from pages.layout import add_shared_navigation


STATUS_LABELS = {
    'מחכה לאישור': 'מחכה לאישור',
    'מחכה להזמנה': 'מחכה להזמנה',
    'הוזמן': 'הוזמן',
    'הגיע': 'הגיע',
    'בוטל': 'בוטל',
}
QUICK_STATUS_LABELS = {
    'מחכה להזמנה': 'מחכה להזמנה',
    'הוזמן': 'הוזמן',
    'הגיע': 'הגיע',
    'בוטל': 'בוטל',
}
STATUS_CLASSES = {
    'הגיע': 'text-green-400',
    'מחכה לאישור': 'text-red-400',
    'מחכה להזמנה': 'text-red-400',
    'הוזמן': 'text-blue-400',
}


def create_orders_excel(orders) -> bytes:
    spreadsheet_ns = 'http://schemas.openxmlformats.org/spreadsheetml/2006/main'
    office_rel_ns = 'http://schemas.openxmlformats.org/officeDocument/2006/relationships'
    package_rel_ns = 'http://schemas.openxmlformats.org/package/2006/relationships'
    content_types_ns = 'http://schemas.openxmlformats.org/package/2006/content-types'
    xml_ns = 'http://www.w3.org/XML/1998/namespace'

    worksheet = ElementTree.Element(f'{{{spreadsheet_ns}}}worksheet')
    sheet_data = ElementTree.SubElement(
        worksheet,
        f'{{{spreadsheet_ns}}}sheetData',
    )
    rows = [
        ['מוצר', 'כמות', 'פרויקט', 'הערות'],
        *[
            [
                order.product_name,
                order.amount,
                order.project,
                order.notes or '',
            ]
            for order in orders
        ],
    ]
    columns = ('A', 'B', 'C', 'D')
    for row_number, values in enumerate(rows, start=1):
        row = ElementTree.SubElement(
            sheet_data,
            f'{{{spreadsheet_ns}}}row',
            {'r': str(row_number)},
        )
        for column, value in zip(columns, values):
            cell = ElementTree.SubElement(
                row,
                f'{{{spreadsheet_ns}}}c',
                {'r': f'{column}{row_number}'},
            )
            if isinstance(value, int):
                ElementTree.SubElement(
                    cell,
                    f'{{{spreadsheet_ns}}}v',
                ).text = str(value)
            else:
                cell.set('t', 'inlineStr')
                inline_string = ElementTree.SubElement(
                    cell,
                    f'{{{spreadsheet_ns}}}is',
                )
                text = ElementTree.SubElement(
                    inline_string,
                    f'{{{spreadsheet_ns}}}t',
                )
                text.set(f'{{{xml_ns}}}space', 'preserve')
                text.text = str(value)

    workbook = ElementTree.Element(f'{{{spreadsheet_ns}}}workbook')
    sheets = ElementTree.SubElement(workbook, f'{{{spreadsheet_ns}}}sheets')
    ElementTree.SubElement(
        sheets,
        f'{{{spreadsheet_ns}}}sheet',
        {
            'name': 'הזמנות',
            'sheetId': '1',
            f'{{{office_rel_ns}}}id': 'rId1',
        },
    )

    content_types = ElementTree.Element(f'{{{content_types_ns}}}Types')
    ElementTree.SubElement(
        content_types,
        f'{{{content_types_ns}}}Default',
        {
            'Extension': 'rels',
            'ContentType': 'application/vnd.openxmlformats-package.relationships+xml',
        },
    )
    ElementTree.SubElement(
        content_types,
        f'{{{content_types_ns}}}Default',
        {'Extension': 'xml', 'ContentType': 'application/xml'},
    )
    for part_name, content_type in (
        (
            '/xl/workbook.xml',
            'application/vnd.openxmlformats-officedocument.spreadsheetml.sheet.main+xml',
        ),
        (
            '/xl/worksheets/sheet1.xml',
            'application/vnd.openxmlformats-officedocument.spreadsheetml.worksheet+xml',
        ),
    ):
        ElementTree.SubElement(
            content_types,
            f'{{{content_types_ns}}}Override',
            {'PartName': part_name, 'ContentType': content_type},
        )

    package_relationships = ElementTree.Element(
        f'{{{package_rel_ns}}}Relationships'
    )
    ElementTree.SubElement(
        package_relationships,
        f'{{{package_rel_ns}}}Relationship',
        {
            'Id': 'rId1',
            'Type': f'{office_rel_ns}/officeDocument',
            'Target': 'xl/workbook.xml',
        },
    )
    workbook_relationships = ElementTree.Element(
        f'{{{package_rel_ns}}}Relationships'
    )
    ElementTree.SubElement(
        workbook_relationships,
        f'{{{package_rel_ns}}}Relationship',
        {
            'Id': 'rId1',
            'Type': f'{office_rel_ns}/worksheet',
            'Target': 'worksheets/sheet1.xml',
        },
    )

    def serialize(element) -> bytes:
        return ElementTree.tostring(
            element,
            encoding='utf-8',
            xml_declaration=True,
        )

    output = BytesIO()
    with ZipFile(output, 'w', ZIP_DEFLATED) as excel_file:
        excel_file.writestr('[Content_Types].xml', serialize(content_types))
        excel_file.writestr(
            '_rels/.rels',
            serialize(package_relationships),
        )
        excel_file.writestr('xl/workbook.xml', serialize(workbook))
        excel_file.writestr(
            'xl/_rels/workbook.xml.rels',
            serialize(workbook_relationships),
        )
        excel_file.writestr(
            'xl/worksheets/sheet1.xml',
            serialize(worksheet),
        )
    return output.getvalue()


@ui.page('/orders')
def orders_page() -> None:
    ui.add_head_html("""
        <style>
            body {
                background: radial-gradient(circle at top, #1f2937 0, #111827 55%, #0b1220 100%);
            }
            .orders-shell { direction: rtl; }
            .order-row {
                border: 1px solid rgba(148, 163, 184, 0.12);
                background: rgba(30, 41, 59, 0.72);
            }
            .order-row.urgent-order {
                border-color: rgba(244, 114, 182, 0.38);
                background: rgba(236, 72, 153, 0.18);
            }
            @media (max-width: 600px) {
                .orders-card {
                    border-radius: 18px !important;
                    padding: 16px !important;
                }
                .order-filters {
                    flex-direction: column;
                    align-items: stretch !important;
                }
            }
        </style>
    """)

    orders = Order.find_all().to_list()
    projects = Project.find_all().to_list()
    suppliers = Supplier.find_all().to_list()
    workers = Worker.find_all().to_list()
    projects_by_name = {project.id: project for project in projects}
    suppliers_by_name = {supplier.id: supplier for supplier in suppliers}
    worker_options = {worker.id: worker.id for worker in workers}
    status_values = set(STATUS_LABELS)
    status_values.update(order.status for order in orders)
    status_options = {
        status: STATUS_LABELS.get(status, status)
        for status in sorted(status_values)
    }
    project_options = {project.id: project.id for project in projects}
    supplier_options = {supplier.id: supplier.id for supplier in suppliers}
    for order in orders:
        project_options.setdefault(order.project, order.project)
        supplier_options.setdefault(order.supplier, order.supplier)
        worker_options.setdefault(order.worker, order.worker)

    saved_filters = app.storage.user.get('order_filters', {})
    if not isinstance(saved_filters, dict):
        saved_filters = {}
    def saved_filter_values(key, options, default=None):
        value = saved_filters.get(key, default)
        if value is None:
            return []
        values = value if isinstance(value, list) else [value]
        return [
            item
            for item in values
            if isinstance(item, str) and item in options
        ]

    saved_status = saved_filter_values(
        'status',
        status_options,
        ['מחכה לאישור'],
    )
    if saved_filters.get('status') not in (None, []) and not saved_status:
        saved_status = ['מחכה לאישור']
    saved_project = saved_filter_values('project', project_options)
    saved_supplier = saved_filter_values('supplier', supplier_options)
    saved_worker = saved_filter_values('worker', worker_options)

    def get_filtered_orders() -> list[Order]:
        selected_status = status_filter.value
        selected_project = project_filter.value
        selected_supplier = supplier_filter.value
        selected_worker = worker_filter.value
        search_term = (product_search.value or '').strip().casefold()

        filtered_orders = [
            order
            for order in orders
            if (not selected_status or order.status in selected_status)
            and (not selected_project or order.project in selected_project)
            and (not selected_supplier or order.supplier in selected_supplier)
            and (not selected_worker or order.worker in selected_worker)
            and (
                not search_term
                or search_term in order.product_name.casefold()
            )
        ]
        filtered_orders.sort(key=lambda order: order.order_date)
        return filtered_orders

    def export_filtered_orders() -> None:
        ui.download(
            create_orders_excel(get_filtered_orders()),
            'orders.xlsx',
            media_type=(
                'application/vnd.openxmlformats-officedocument.spreadsheetml.sheet'
            ),
        )

    with ui.column().classes(
        'orders-shell w-full min-h-screen items-center justify-center px-3 py-6'
    ):
        add_shared_navigation('/orders')
        with ui.card().classes(
            'orders-card w-full max-w-[960px] rounded-3xl p-6'
        ).style(
            'background: rgba(15, 23, 42, 0.94); '
            'border: 1px solid rgba(148, 163, 184, 0.14);'
        ):
            with ui.row().classes('w-full items-center justify-between mb-5'):
                with ui.row().classes('items-center gap-3'):
                    ui.icon('receipt_long').classes('text-3xl text-sky-400')
                    with ui.column().classes('gap-0'):
                        ui.label('צפייה בהזמנות').classes(
                            'text-2xl font-bold text-white'
                        )
                        ui.label('סינון וחיפוש הזמנות').classes(
                            'text-sm text-slate-400'
                        )

                with ui.row().classes('items-center gap-2'):
                    order_count = ui.label('0 הזמנות').classes(
                        'rounded-full px-3 py-1 text-sm text-sky-300'
                    ).style('background: rgba(56, 189, 248, 0.10);')
                    ui.button(
                        'ייצוא ל-Excel',
                        icon='download',
                        on_click=export_filtered_orders,
                    ).props('outline')

            with ui.row().classes('order-filters w-full flex-wrap gap-3 mb-4'):
                status_filter = ui.select(
                    status_options,
                    label='סטטוס',
                    value=saved_status,
                    multiple=True,
                ).props('outlined clearable').classes('grow min-w-[180px]')

                project_filter = ui.select(
                    project_options,
                    label='פרויקט',
                    value=saved_project,
                    multiple=True,
                ).props('outlined clearable').classes('grow min-w-[180px]')

                supplier_filter = ui.select(
                    supplier_options,
                    label='ספק',
                    value=saved_supplier,
                    multiple=True,
                ).props('outlined clearable').classes('grow min-w-[180px]')

                worker_filter = ui.select(
                    worker_options,
                    label='מזמין',
                    value=saved_worker,
                    multiple=True,
                ).props('outlined clearable').classes('grow min-w-[180px]')

            product_search = ui.input(
                label='חיפוש לפי שם מוצר',
                placeholder='הקלד שם מוצר',
            ).props('outlined clearable').classes('w-full mb-5')

            ui.separator().classes('mb-4').style(
                'background: rgba(148, 163, 184, 0.10);'
            )
            order_list = ui.column().classes('w-full gap-2')

        def update_requester_from_project(
            project_input,
            worker_input,
            _event=None,
        ) -> None:
            project = projects_by_name.get(project_input.value)
            worker_input.value = (
                project.owner
                if project and project.owner in worker_options
                else None
            )

        def update_url_requirement(
            supplier_input,
            requirement_label,
            _event=None,
        ) -> None:
            supplier = suppliers_by_name.get(supplier_input.value)
            if supplier and supplier.require_url:
                requirement_label.text = 'הספק שנבחר דורש קישור למוצר.'
            elif supplier:
                requirement_label.text = 'קישור למוצר אינו חובה עבור הספק שנבחר.'
            else:
                requirement_label.text = ''

        def update_product_link(url_input, link_container, _event=None) -> None:
            link_container.clear()
            product_url = (url_input.value or '').strip()
            parsed_url = urlsplit(product_url)
            if parsed_url.scheme in {'http', 'https'} and parsed_url.netloc:
                with link_container:
                    ui.link(
                        'לפתיחת קישור',
                        product_url,
                        new_tab=True,
                    ).classes('text-sm text-sky-400')

        def save_order(
            order: Order,
            dialog,
            project_input,
            supplier_input,
            worker_input,
            product_input,
            amount_input,
            url_input,
            picture_url_input,
            urgent_input,
            notes_input,
            status_input,
        ) -> None:
            project_name = project_input.value
            supplier_name = supplier_input.value
            worker_name = worker_input.value
            product_name = (product_input.value or '').strip()
            url = (url_input.value or '').strip() or None
            picture_url = (picture_url_input.value or '').strip() or None
            notes = (notes_input.value or '').strip() or None
            amount_value = amount_input.value
            status = status_input.value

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
            if not status:
                ui.notify('יש לבחור סטטוס להזמנה.', type='warning')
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
            if picture_url:
                try:
                    parsed_picture_url = urlsplit(picture_url)
                except ValueError:
                    parsed_picture_url = None
                if (
                    parsed_picture_url is None
                    or parsed_picture_url.scheme not in {'http', 'https'}
                    or not parsed_picture_url.netloc
                ):
                    ui.notify(
                        'יש להזין קישור מלא לתמונה המתחיל ב-http:// או https://.',
                        type='warning',
                    )
                    return

            order.project = project_name
            order.supplier = supplier_name
            order.worker = worker_name
            order.product_name = product_name
            order.amount = int(amount_value)
            order.url = url
            order.picture_url = picture_url
            order.notes = notes
            order.is_orgent = urgent_input.value
            order.status = status
            order.save()

            ui.notify('ההזמנה עודכנה בהצלחה.', type='positive')
            dialog.close()
            refresh_orders()

        def update_order_status(order: Order, status_input, _event=None) -> None:
            status = status_input.value
            if status not in QUICK_STATUS_LABELS:
                return

            order.status = status
            order.save()
            ui.notify(
                f'סטטוס ההזמנה עודכן ל־{STATUS_LABELS.get(status, status)}.',
                type='positive',
            )
            refresh_orders()

        def refresh_orders() -> None:
            filtered_orders = get_filtered_orders()
            order_count.text = f'{len(filtered_orders)} מתוך {len(orders)} הזמנות'
            order_list.clear()

            with order_list:
                if not filtered_orders:
                    with ui.column().classes(
                        'w-full items-center py-10 text-slate-400'
                    ):
                        ui.icon('search_off').classes('text-5xl mb-2')
                        ui.label(
                            'אין הזמנות התואמות לסינון.'
                            if orders
                            else 'אין הזמנות במערכת.'
                        )
                    return

                for order in filtered_orders:
                    with ui.dialog() as edit_dialog:
                        with ui.card().classes('w-full max-w-[680px]'):
                            ui.label('עדכון הזמנה').classes(
                                'text-xl font-bold text-white mb-4'
                            )

                            edit_project_input = ui.select(
                                project_options,
                                label='פרויקט',
                                value=order.project,
                            ).props('outlined clearable').classes('w-full mb-3')
                            edit_supplier_input = ui.select(
                                supplier_options,
                                label='ספק',
                                value=order.supplier,
                            ).props('outlined clearable').classes('w-full mb-3')
                            edit_worker_input = ui.select(
                                worker_options,
                                label='מבקש ההזמנה',
                                value=order.worker,
                            ).props('outlined clearable').classes('w-full mb-3')
                            edit_project_input.on_value_change(
                                partial(
                                    update_requester_from_project,
                                    edit_project_input,
                                    edit_worker_input,
                                )
                            )

                            edit_product_input = ui.input(
                                label='שם המוצר',
                                value=order.product_name,
                            ).props('outlined clearable').classes('w-full mb-3')

                            with ui.row().classes('w-full items-center gap-3'):
                                edit_amount_input = ui.number(
                                    label='כמות',
                                    value=order.amount,
                                    min=1,
                                    step=1,
                                ).props('outlined').classes('grow min-w-[160px]')
                                edit_url_input = ui.input(
                                    label='קישור למוצר',
                                    value=order.url or '',
                                    placeholder='https://example.com/product',
                                ).props(
                                    'outlined clearable type=url'
                                ).classes('grow min-w-[200px]')
                                edit_urgent_input = ui.switch(
                                    'הזמנה דחופה',
                                    value=order.is_orgent,
                                )

                            edit_product_link = ui.row().classes('w-full mb-2')
                            edit_url_input.on_value_change(
                                partial(
                                    update_product_link,
                                    edit_url_input,
                                    edit_product_link,
                                )
                            )
                            update_product_link(
                                edit_url_input,
                                edit_product_link,
                            )

                            edit_picture_url_input = ui.input(
                                label='קישור לתמונת המוצר (לא חובה)',
                                value=order.picture_url or '',
                                placeholder='https://example.com/product-image.jpg',
                            ).props(
                                'outlined clearable type=url'
                            ).classes('w-full mt-2')

                            edit_url_requirement = ui.label().classes(
                                'text-sm text-amber-300'
                            )
                            update_url_requirement(
                                edit_supplier_input,
                                edit_url_requirement,
                            )
                            edit_supplier_input.on_value_change(
                                partial(
                                    update_url_requirement,
                                    edit_supplier_input,
                                    edit_url_requirement,
                                )
                            )

                            edit_notes_input = ui.textarea(
                                label='הערות',
                                value=order.notes or '',
                            ).props('outlined').classes('w-full mt-3')
                            edit_status_input = ui.select(
                                status_options,
                                label='סטטוס',
                                value=order.status,
                            ).props('outlined').classes('w-full mt-3')

                            with ui.row().classes('w-full justify-end gap-2 mt-4'):
                                ui.button(
                                    'ביטול',
                                    on_click=edit_dialog.close,
                                ).props('flat')
                                ui.button(
                                    'שמירת שינויים',
                                    icon='save',
                                    on_click=partial(
                                        save_order,
                                        order,
                                        edit_dialog,
                                        edit_project_input,
                                        edit_supplier_input,
                                        edit_worker_input,
                                        edit_product_input,
                                        edit_amount_input,
                                        edit_url_input,
                                        edit_picture_url_input,
                                        edit_urgent_input,
                                        edit_notes_input,
                                        edit_status_input,
                                    ),
                                ).props('unelevated')

                    row_classes = 'order-row w-full items-start rounded-xl px-4 py-3'
                    if order.is_orgent and order.status != 'הגיע':
                        row_classes += ' urgent-order'
                    with ui.row().classes(row_classes):
                        ui.icon('shopping_cart').classes(
                            'rounded-full p-2 text-sky-400 cursor-pointer'
                        ).style(
                            'background: rgba(56, 189, 248, 0.10);'
                        ).on('click', edit_dialog.open)

                        with ui.column().classes('grow gap-1 min-w-0'):
                            with ui.row().classes('items-center gap-2'):
                                ui.label(order.product_name).classes(
                                    'text-base font-medium text-sky-300 cursor-pointer hover:underline'
                                ).on('click', edit_dialog.open)
                                ui.label(f'({order.amount})').classes(
                                    'text-base text-slate-300'
                                )
                                ui.label(
                                    STATUS_LABELS.get(order.status, order.status)
                                ).classes(
                                    f'text-sm {STATUS_CLASSES.get(order.status, "text-sky-300")}'
                                )
                                if order.is_orgent:
                                    ui.label('דחוף').classes(
                                        'rounded-full px-2 py-1 text-xs text-amber-300'
                                    ).style('background: rgba(251, 191, 36, 0.10);')
                            ui.label(
                                f'פרויקט: {order.project} · ספק: {order.supplier}'
                            ).classes('text-sm text-slate-400')
                            if order.picture_url:
                                parsed_picture_url = urlsplit(order.picture_url)
                                if (
                                    parsed_picture_url.scheme in {'http', 'https'}
                                    and parsed_picture_url.netloc
                                ):
                                    ui.link(
                                        'קישור לתמונת המוצר',
                                        order.picture_url,
                                        new_tab=True,
                                    ).classes('text-sm text-sky-400')
                            ui.label(f'מזמין: {order.worker}').classes(
                                'text-sm text-slate-400'
                            )
                            ui.label(
                                f'תאריך הזמנה: {order.order_date.strftime("%d/%m/%Y %H:%M")}'
                            ).classes('text-sm text-slate-400')
                            if order.notes:
                                ui.label(f'הערות: {order.notes}').classes(
                                    'text-sm text-slate-400 break-words'
                                )

                        quick_status_input = ui.select(
                            QUICK_STATUS_LABELS,
                            label='שינוי סטטוס',
                        ).props('outlined dense').classes('min-w-[150px]')
                        quick_status_input.on_value_change(
                            partial(
                                update_order_status,
                                order,
                                quick_status_input,
                            )
                        )

                        if app.storage.user.get('is_admin', False):
                            ui.button(
                                icon='delete_outline',
                                on_click=partial(delete_order, order),
                            ).props('flat round').classes('text-red-400')

        def delete_order(order: Order) -> None:
            if not app.storage.user.get('is_admin', False):
                ui.notify('מחיקת הזמנות מותרת למנהל בלבד.', type='warning')
                return

            order.delete()
            orders.remove(order)
            ui.notify('ההזמנה נמחקה.', type='positive')
            refresh_orders()

        async def save_filters_and_refresh(_event=None) -> None:
            filters = {
                'status': status_filter.value,
                'project': project_filter.value,
                'supplier': supplier_filter.value,
                'worker': worker_filter.value,
            }
            app.storage.user['order_filters'] = filters
            cookie_value = quote(json.dumps(filters, ensure_ascii=False), safe='')
            cookie = (
                f'sps_order_filters={cookie_value}; path=/; '
                'max-age=31536000; SameSite=Lax'
            )
            await ui.run_javascript(f'document.cookie = {json.dumps(cookie)}')
            refresh_orders()

        status_filter.on_value_change(save_filters_and_refresh)
        project_filter.on_value_change(save_filters_and_refresh)
        supplier_filter.on_value_change(save_filters_and_refresh)
        worker_filter.on_value_change(save_filters_and_refresh)
        product_search.on_value_change(lambda _: refresh_orders())
        refresh_orders()
