import os
import secrets
from pathlib import Path

from nicegui import app, ui

from dal.db import init_db
from dal.worker import Worker
from dal.project import Project
from dal.supplier import Supplier
from dal.order import Order
import pages.workers
import pages.suppliers
import pages.projects
import pages.order_request
import pages.orders
import pages.admin


def get_storage_secret() -> str:
    configured_secret = os.environ.get('SPS_STORAGE_SECRET')
    if configured_secret:
        return configured_secret

    secret_path = Path.home() / '.sps' / 'storage-secret'
    secret_path.parent.mkdir(parents=True, exist_ok=True)
    try:
        descriptor = os.open(
            secret_path,
            os.O_WRONLY | os.O_CREAT | os.O_EXCL,
            0o600,
        )
    except FileExistsError:
        pass
    else:
        with os.fdopen(descriptor, 'w', encoding='utf-8') as secret_file:
            secret_file.write(secrets.token_urlsafe(32))

    storage_secret = secret_path.read_text(encoding='utf-8').strip()
    if not storage_secret:
        raise RuntimeError(f'The storage secret file is empty: {secret_path}')
    return storage_secret


@ui.page('/')
def root_page() -> None:
    ui.navigate.to('/order-request')


if __name__ in {"__main__", "__mp_main__"}:
    print("starting server...")
    storage_secret = get_storage_secret()
    init_db([Worker, Project, Supplier, Order])
    app.add_static_files('/images', str(Path(__file__).resolve().parent / 'images'))
    ui.run(
        reload=False,
        show=False,
        title='SPS',
        dark=True,
        storage_secret=storage_secret,
        session_middleware_kwargs={'max_age': 31536000},
    )
    print("server started.")
