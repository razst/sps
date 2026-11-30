from functools import partial

from nicegui import ui

from dal.worker import Worker
from pages.layout import add_shared_navigation, require_admin


@ui.page('/workers')
def workers_page() -> None:
    if not require_admin():
        return

    ui.add_head_html("""
        <style>
            body {
                background: radial-gradient(circle at top, #1f2937 0, #111827 55%, #0b1220 100%);
            }
            .workers-shell { direction: rtl; }
            .worker-row {
                border: 1px solid rgba(148, 163, 184, 0.12);
                background: rgba(30, 41, 59, 0.72);
            }
            @media (max-width: 600px) {
                .workers-card {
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
        'workers-shell w-full min-h-screen items-center justify-center px-3 py-6'
    ):
        add_shared_navigation('/workers')
        with ui.card().classes(
            'workers-card w-full max-w-[760px] rounded-3xl p-6'
        ).style(
            'background: rgba(15, 23, 42, 0.94); '
            'border: 1px solid rgba(148, 163, 184, 0.14);'
        ):
            with ui.row().classes('w-full items-center justify-between mb-5'):
                with ui.row().classes('items-center gap-3'):
                    ui.icon('groups').classes('text-3xl text-sky-400')
                    with ui.column().classes('gap-0'):
                        ui.label('ניהול עובדים').classes('text-2xl font-bold text-white')
                        ui.label('הוספה, צפייה ומחיקה של עובדים').classes(
                            'text-sm text-slate-400'
                        )

                worker_count = ui.label('0 עובדים').classes(
                    'rounded-full px-3 py-1 text-sm text-sky-300'
                ).style('background: rgba(56, 189, 248, 0.10);')

            with ui.row().classes('add-row w-full items-center gap-3 mb-5'):
                name_input = ui.input(
                    placeholder='הכנס שם עובד',
                ).props('outlined clearable').classes('grow min-w-[220px]')

                add_button = ui.button(
                    'הוספת עובד',
                    icon='person_add',
                    on_click=lambda: add_worker(),
                ).props('unelevated').classes(
                    'min-h-[44px] px-5'
                ).style(
                    'background: linear-gradient(135deg, #38bdf8, #2563eb); '
                    'border-radius: 12px;'
                )

            ui.separator().classes('mb-4').style(
                'background: rgba(148, 163, 184, 0.10);'
            )
            worker_list = ui.column().classes('w-full gap-2')

        def refresh_workers() -> None:
            worker_list.clear()
            workers = Worker.find_all().to_list()
            worker_count.text = f'{len(workers)} עובדים'

            with worker_list:
                if not workers:
                    with ui.column().classes(
                        'w-full items-center py-10 text-slate-400'
                    ):
                        ui.icon('person_off').classes('text-5xl mb-2')
                        ui.label('אין עובדים במערכת')
                        ui.label('הוסף את העובד הראשון באמצעות הטופס למעלה').classes(
                            'text-sm'
                        )
                    return

                for worker in workers:
                    with ui.row().classes(
                        'worker-row w-full items-center rounded-xl px-4 py-3'
                    ):
                        with ui.row().classes('items-center gap-3 grow'):
                            ui.icon('person').classes(
                                'rounded-full p-2 text-sky-400'
                            ).style('background: rgba(56, 189, 248, 0.10);')
                            ui.label(worker.id).classes(
                                'text-base font-medium text-slate-100'
                            )

                        ui.button(
                            icon='delete_outline',
                            on_click=partial(delete_worker, worker),
                        ).props('flat round').classes('text-red-400')

        def add_worker() -> None:
            name = (name_input.value or '').strip()
            if not name:
                ui.notify('יש להזין שם עובד.', type='warning')
                return
            if Worker.get(name).run() is not None:
                ui.notify('עובד בשם זה כבר קיים.', type='warning')
                return

            Worker(id=name).insert()
            name_input.value = ''
            refresh_workers()
            ui.notify('העובד נוסף בהצלחה.', type='positive')

        def delete_worker(worker: Worker) -> None:
            worker.delete()
            ui.notify('העובד נמחק.', type='positive')
            refresh_workers()

        name_input.on('keydown.enter', lambda: add_worker())
        refresh_workers()