from functools import partial

from nicegui import ui

from dal.project import Project
from dal.worker import Worker
from pages.layout import add_shared_navigation, require_admin


@ui.page('/projects')
def projects_page() -> None:
    if not require_admin():
        return

    ui.add_head_html("""
        <style>
            body {
                background: radial-gradient(circle at top, #1f2937 0, #111827 55%, #0b1220 100%);
            }
            .projects-shell { direction: rtl; }
            .project-row {
                border: 1px solid rgba(148, 163, 184, 0.12);
                background: rgba(30, 41, 59, 0.72);
            }
            @media (max-width: 600px) {
                .projects-card {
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

    workers = Worker.find_all().to_list()
    owner_options = {worker.id: worker.id for worker in workers}

    with ui.column().classes(
        'projects-shell w-full min-h-screen items-center justify-center px-3 py-6'
    ):
        add_shared_navigation('/projects')
        with ui.card().classes(
            'projects-card w-full max-w-[760px] rounded-3xl p-6'
        ).style(
            'background: rgba(15, 23, 42, 0.94); '
            'border: 1px solid rgba(148, 163, 184, 0.14);'
        ):
            with ui.row().classes('w-full items-center justify-between mb-5'):
                with ui.row().classes('items-center gap-3'):
                    ui.icon('folder_open').classes('text-3xl text-sky-400')
                    with ui.column().classes('gap-0'):
                        ui.label('ניהול פרויקטים').classes(
                            'text-2xl font-bold text-white'
                        )
                        ui.label('הוספה, צפייה ומחיקה של פרויקטים').classes(
                            'text-sm text-slate-400'
                        )

                project_count = ui.label('0 פרויקטים').classes(
                    'rounded-full px-3 py-1 text-sm text-sky-300'
                ).style('background: rgba(56, 189, 248, 0.10);')

            with ui.row().classes('add-row w-full items-center gap-3 mb-5'):
                name_input = ui.input(
                    placeholder='שם הפרויקט',
                ).props('outlined clearable').classes('grow min-w-[220px]')

                owner_input = ui.select(
                    owner_options,
                    label='בעל הפרויקט',
                ).props('outlined clearable').classes('grow min-w-[220px]')

                ui.button(
                    'הוספת פרויקט',
                    icon='create_new_folder',
                    on_click=lambda: add_project(),
                ).props('unelevated').classes(
                    'min-h-[44px] px-5'
                ).style(
                    'background: linear-gradient(135deg, #38bdf8, #2563eb); '
                    'border-radius: 12px;'
                )

            if not workers:
                ui.label('יש להוסיף עובד לפני יצירת פרויקט.').classes(
                    'mb-4 text-sm text-amber-300'
                )

            ui.separator().classes('mb-4').style(
                'background: rgba(148, 163, 184, 0.10);'
            )
            project_list = ui.column().classes('w-full gap-2')

        def refresh_projects() -> None:
            project_list.clear()
            projects = Project.find_all().to_list()
            project_count.text = f'{len(projects)} פרויקטים'

            with project_list:
                if not projects:
                    with ui.column().classes(
                        'w-full items-center py-10 text-slate-400'
                    ):
                        ui.icon('folder_off').classes('text-5xl mb-2')
                        ui.label('אין פרויקטים במערכת')
                        ui.label('הוסף את הפרויקט הראשון באמצעות הטופס למעלה').classes(
                            'text-sm'
                        )
                    return

                for project in projects:
                    with ui.row().classes(
                        'project-row w-full items-center rounded-xl px-4 py-3'
                    ):
                        with ui.row().classes('items-center gap-3 grow'):
                            ui.icon('folder').classes(
                                'rounded-full p-2 text-sky-400'
                            ).style('background: rgba(56, 189, 248, 0.10);')
                            with ui.column().classes('gap-1'):
                                ui.label(project.id).classes(
                                    'text-base font-medium text-slate-100'
                                )
                                ui.label(f'בעל הפרויקט: {project.owner}').classes(
                                    'text-sm text-slate-400'
                                )

                        ui.button(
                            icon='delete_outline',
                            on_click=partial(delete_project, project),
                        ).props('flat round').classes('text-red-400')

        def add_project() -> None:
            name = (name_input.value or '').strip()
            owner = owner_input.value

            if not name:
                ui.notify('יש להזין שם פרויקט.', type='warning')
                return
            if not owner:
                ui.notify('יש לבחור בעלים לפרויקט.', type='warning')
                return
            if Project.get(name).run() is not None:
                ui.notify('פרויקט בשם זה כבר קיים.', type='warning')
                return

            Project(id=name, owner=owner).insert()
            name_input.value = ''
            owner_input.value = None
            refresh_projects()
            ui.notify('הפרויקט נוסף בהצלחה.', type='positive')

        def delete_project(project: Project) -> None:
            project.delete()
            ui.notify('הפרויקט נמחק.', type='positive')
            refresh_projects()

        name_input.on('keydown.enter', lambda: add_project())
        refresh_projects()
