from app import web


def test_module_controller_page_renders_admin_layout_and_edit_modal(monkeypatch):
    monkeypatch.setattr(web, "initialize_schema", lambda: None)
    monkeypatch.setattr(web, "request_modules", lambda: [])
    monkeypatch.setattr(
        web,
        "fetch_monthly_controller_workday_counts",
        lambda month, year: {("7788", 2): 5},
    )
    monkeypatch.setattr(web, "fetch_controllers", lambda module_number: [
        {
            "id": 7,
            "nombre": "Ana García",
            "credencial": "7788",
            "sexo": "Femenino",
            "active": True,
        },
        {
            "id": 8,
            "nombre": "Luis Pérez",
            "credencial": "7799",
            "sexo": "Masculino",
            "active": False,
        },
    ])

    client = web.app.test_client()
    with client.session_transaction() as session:
        session["account"] = {"username": "user2", "module_number": 2, "is_admin": False}

    response = client.get("/modulo/2")

    assert response.status_code == 200
    assert b"admin-controller-page-content" in response.data
    assert b'class="content-header admin-controller-content-header"' in response.data
    assert b"admin-controller-table" in response.data
    assert b"table-actions-toggle" in response.data
    assert b"controller-action-option edit-button" in response.data
    assert b"controller-action-option delete-button" in response.data
    assert b'role="menu" aria-label="Acciones para Ana Garc\xc3\xada"' in response.data
    assert response.data.count(b'role="menuitem"') == 5
    assert b'class="controller-action-divider" role="separator"' in response.data
    assert response.data.count(
        b'class="admin-route-shared-module-badge admin-controller-monthly-assignment-badge"'
    ) == 1
    assert response.data.count(b'data-controller-assignment-detail') == 1
    assert b'data-controller-id="7"' in response.data
    assert b'data-controller-id="8"' not in response.data
    assert b"admin-controller-normal-count" not in response.data
    assert b"data-controller-select-all" in response.data
    assert b"data-controller-bulk-select" in response.data
    assert b"data-controller-cancel-selection" in response.data
    assert b"data-controller-bulk-delete-form" in response.data
    assert b"<th>Acciones</th>" in response.data
    assert b"controller-form-modal" in response.data
    assert b"data-controller-modal-open" in response.data
    assert b"Ana Garc\xc3\xada" in response.data
    assert b'data-controller-status="Inactivo"' in response.data
    assert b'data-controller-filter-option="status"' in response.data
    assert b'data-admin-status-form' in response.data


def test_module_controller_current_month_assignment_is_module_scoped(monkeypatch):
    controller = {
        "id": 7,
        "nombre": "Ana García",
        "credencial": "7788",
        "sexo": "Femenino",
        "active": True,
    }
    record = {
        "name": "Ana García",
        "credential": "7788",
        "nomenclature": "A",
        "shift": "2",
        "work_days": [1, 3],
        "rest_days": [2],
        "daily_assignments": {"1": "A2", "2": "D", "3": "A2"},
        "daily_details": {"1": {"code": "A2"}, "3": {"code": "A2"}},
    }
    fetched_records = []
    today = web.date.today()
    monkeypatch.setattr(web, "initialize_schema", lambda: None)
    monkeypatch.setattr(web, "fetch_controllers", lambda module_number: [controller])
    monkeypatch.setattr(
        web,
        "records_for",
        lambda month, year, module_number: (
            fetched_records.append((month, year, module_number)) or [record]
        ),
    )

    client = web.app.test_client()
    with client.session_transaction() as session:
        session["account"] = {
            "username": "supervisor-prueba",
            "is_admin": False,
            "module_number": 2,
        }

    response = client.get("/api/modulos/2/controladores/7/asignacion-actual")

    assert response.status_code == 200
    assert response.get_json() == {
        "name": "Ana García",
        "credential": "7788",
        "month": today.month,
        "year": today.year,
        "month_label": web.MONTH_NAMES_ES[today.month - 1],
        "nomenclature": "A",
        "shift": "2",
        "work_days": [1, 3],
        "rest_days": [2],
        "daily_assignments": {"1": "A2", "2": "D", "3": "A2"},
        "daily_details": {"1": {"code": "A2"}, "3": {"code": "A2"}},
    }
    assert fetched_records == [(today.month, today.year, 2)]

    with client.session_transaction() as session:
        session["account"] = {
            "username": "supervisor-prueba",
            "is_admin": False,
            "module_number": 1,
        }

    forbidden = client.get("/api/modulos/2/controladores/7/asignacion-actual")
    assert forbidden.status_code == 403
    assert fetched_records == [(today.month, today.year, 2)]


def test_module_routes_page_is_read_only_with_admin_search_and_filters(monkeypatch):
    monkeypatch.setattr(web, "initialize_schema", lambda: None)
    monkeypatch.setattr(web, "fetch_routes", lambda module_number: [
        {
            "id": 1,
            "nomenclatura": "A1",
            "ruta": "Centro - Norte",
            "origen": "Centro",
            "destino": "Norte",
            "servicio": "Ordinario",
            "tipos_descripcion": "Express",
            "estado": "Activo",
            "mod1": 2,
            "is_external": False,
            "shared_modules": [
                {"id": 2, "nombre": "Módulo Dos", "estado": "Activo"},
                {"id": 3, "nombre": "Módulo Tres", "estado": "Inactivo"},
            ],
        },
        {
            "id": 2,
            "nomenclatura": "B2",
            "ruta": "Centro - Sur",
            "origen": "Centro",
            "destino": "Sur",
            "servicio": "Express",
            "tipos_descripcion": None,
            "estado": "Activo",
            "mod1": 1,
            "is_external": True,
            "shared_modules": [
                {"id": 1, "nombre": "Módulo Uno", "estado": "Activo"},
                {"id": 2, "nombre": "Módulo Dos", "estado": "Inactivo"},
            ],
        },
        {
            "id": 3,
            "nomenclatura": "C3",
            "ruta": "Ruta Inactiva de Prueba",
            "origen": "Centro",
            "destino": "Este",
            "servicio": "Ordinario",
            "tipos_descripcion": "Express",
            "estado": "Inactivo",
            "mod1": 2,
            "is_external": False,
            "shared_modules": [
                {"id": 2, "nombre": "Módulo Dos", "estado": "Inactivo"},
            ],
        },
    ])
    monkeypatch.setattr(web, "fetch_catalog_items", lambda table: [
        {"id": 1, "descripcion": "Express"},
    ])

    client = web.app.test_client()
    with client.session_transaction() as session:
        session["account"] = {"username": "user2", "module_number": 2, "is_admin": False}

    response = client.get("/modulo/2/rutas")

    assert response.status_code == 200
    assert b"Centro - Norte" in response.data
    assert b"Ruta Inactiva de Prueba" not in response.data
    assert b"admin-controller-content-grid admin-controller-page-grid" in response.data
    assert b"admin-controller-page-panel" in response.data
    assert b"admin-module-routes-table" in response.data
    assert b'class="admin-route-pagination"' in response.data
    assert b'data-admin-pagination' in response.data
    for column in (b"Nomenclatura", b"Ruta", b"Origen", b"Destino", b"Servicio", b"Tipos"):
        assert b"<th>" + column + b"</th>" in response.data
    assert b"<th>Detalle</th>" in response.data
    assert b"<th>Estatus</th>" not in response.data
    assert b"<th>Acciones</th>" not in response.data
    assert b'class="admin-history-detail-button"' in response.data
    assert b"Ver detalles" in response.data
    assert b'data-route-detail-template="1"' in response.data
    assert b'data-route-detail-template="2"' in response.data
    assert b"Ruta original" in response.data
    assert b"Ruta vinculada" in response.data
    assert b"<th>Estatus</th>" in response.data
    assert b"admin-history-route-status is-active" in response.data
    assert b"admin-history-route-status is-inactive" in response.data
    assert b">Vinculada</td>" in response.data
    assert b"M\xc3\xb3dulo Dos" in response.data
    assert b"M\xc3\xb3dulo Tres" in response.data
    assert b"M\xc3\xb3dulo Uno" in response.data
    assert b"data-route-detail-drawer" in response.data
    assert b"data-admin-search" in response.data
    assert b"data-route-filter-toggle" in response.data
    assert b'data-route-filter-option="status"' in response.data
    assert b'data-route-filter-option="category"' in response.data
    assert b'data-route-filter-option="service"' in response.data
    assert b'data-route-filter-option="type"' in response.data
    assert b'data-filter-status="Activo"' in response.data
    assert b'data-filter-service="Ordinario"' in response.data
    assert b'data-filter-route-type="Sin tipo"' in response.data
    assert b"admin_registry_toolbar.js" in response.data
    assert b"data-route-status-action" not in response.data
    assert b"data-route-modal-open" not in response.data


def test_module_controller_creation_persists_and_reports_success(monkeypatch):
    created = []
    monkeypatch.setattr(web, "initialize_schema", lambda: None)
    monkeypatch.setattr(web, "fetch_controller_by_credential", lambda credential: None)
    monkeypatch.setattr(
        web,
        "create_controller",
        lambda payload: created.append(dict(payload)) or {
            "id": 15,
            "nombre": payload["nombre"],
            "credencial": payload["credencial"],
            "sexo": payload["sexo"],
            "mod1": payload["mod1"],
            "active": payload["active"],
        },
    )
    monkeypatch.setattr(web, "record_history", lambda *args, **kwargs: None)

    client = web.app.test_client()
    with client.session_transaction() as session:
        session["account"] = {"username": "user2", "module_number": 2, "is_admin": False}

    response = client.post(
        "/modulo/2/controladores",
        data={"nombre": "Ana García", "credencial": "7788", "sexo": "Femenino"},
    )

    assert response.status_code == 302
    assert response.location.endswith("controller_action=created&controller_id=15")
    assert created == [{
        "nombre": "Ana García",
        "credencial": "7788",
        "sexo": "Femenino",
        "mod1": 2,
        "active": True,
    }]


def test_module_controller_creation_is_available_to_admin_from_module_page(monkeypatch):
    created = []
    monkeypatch.setattr(web, "initialize_schema", lambda: None)
    monkeypatch.setattr(web, "fetch_controller_by_credential", lambda credential: None)
    monkeypatch.setattr(
        web,
        "create_controller",
        lambda payload: created.append(dict(payload)) or {
            "id": 16,
            **payload,
        },
    )
    monkeypatch.setattr(web, "record_history", lambda *args, **kwargs: None)

    client = web.app.test_client()
    with client.session_transaction() as session:
        session["account"] = {"username": "admin", "module_number": None, "is_admin": True}

    response = client.post(
        "/modulo/2/controladores",
        data={"nombre": "Ana García", "credencial": "7788", "sexo": "Femenino"},
    )

    assert response.status_code == 302
    assert response.location.endswith("controller_action=created&controller_id=16")
    assert created[0]["mod1"] == 2


def test_module_controller_creation_persists_selected_inactive_status(monkeypatch):
    created = []
    monkeypatch.setattr(web, "initialize_schema", lambda: None)
    monkeypatch.setattr(web, "fetch_controller_by_credential", lambda credential: None)
    monkeypatch.setattr(
        web,
        "create_controller",
        lambda payload: created.append(dict(payload)) or {"id": 17, **payload},
    )
    monkeypatch.setattr(web, "record_history", lambda *args, **kwargs: None)

    client = web.app.test_client()
    with client.session_transaction() as session:
        session["account"] = {"username": "user2", "module_number": 2, "is_admin": False}

    response = client.post(
        "/modulo/2/controladores",
        data={
            "nombre": "Ana García",
            "credencial": "7788",
            "sexo": "Femenino",
            "estado": "Inactivo",
        },
    )

    assert response.status_code == 302
    assert created[0]["active"] is False


def test_module_controller_edit_updates_status_without_changing_module(monkeypatch):
    class FakeCursor:
        def __enter__(self):
            return self

        def __exit__(self, exc_type, exc_value, traceback):
            return False

        def execute(self, query, params):
            assert params == (7,)

        def fetchone(self):
            return ("Ana anterior", "7788", "Femenino", 2, True)

    class FakeConnection:
        def __enter__(self):
            return self

        def __exit__(self, exc_type, exc_value, traceback):
            return False

        def cursor(self):
            return FakeCursor()

    updates = []
    monkeypatch.setattr(web, "initialize_schema", lambda: None)
    monkeypatch.setattr(web, "get_connection", lambda: FakeConnection())
    monkeypatch.setattr(web, "fetch_controller_by_credential", lambda credential: {"id": 7})
    monkeypatch.setattr(
        web,
        "update_controller",
        lambda controller_id, payload, module_scope=None: updates.append(
            (controller_id, dict(payload), module_scope)
        ) or {"id": controller_id, **payload},
    )
    monkeypatch.setattr(web, "record_history", lambda *args, **kwargs: None)

    client = web.app.test_client()
    with client.session_transaction() as session:
        session["account"] = {"username": "user2", "module_number": 2, "is_admin": False}

    response = client.post(
        "/modulo/2/controladores",
        data={
            "controller_id": "7",
            "nombre": "Ana García",
            "credencial": "7788",
            "sexo": "Femenino",
            "estado": "Inactivo",
        },
    )

    assert response.status_code == 302
    assert "controller_action=updated" in response.location
    assert updates == [(
        7,
        {
            "nombre": "Ana García",
            "credencial": "7788",
            "sexo": "Femenino",
            "mod1": 2,
            "active": False,
        },
        2,
    )]


def test_module_controller_status_toggle_is_scoped_and_audited(monkeypatch):
    class FakeCursor:
        def __enter__(self):
            return self

        def __exit__(self, exc_type, exc_value, traceback):
            return False

        def execute(self, query, params):
            assert params == (7,)

        def fetchone(self):
            return ("Ana García", "7788", "Femenino", 2, True)

    class FakeConnection:
        def __enter__(self):
            return self

        def __exit__(self, exc_type, exc_value, traceback):
            return False

        def cursor(self):
            return FakeCursor()

    updated = []
    monkeypatch.setattr(web, "initialize_schema", lambda: None)
    monkeypatch.setattr(web, "get_connection", lambda: FakeConnection())
    monkeypatch.setattr(
        web,
        "update_controller_status",
        lambda controller_id, active, module_scope=None: updated.append(
            (controller_id, active, module_scope)
        ) or {"id": controller_id, "active": active},
    )
    monkeypatch.setattr(web, "record_history", lambda *args, **kwargs: None)

    client = web.app.test_client()
    with client.session_transaction() as session:
        session["account"] = {"username": "user2", "module_number": 2, "is_admin": False}

    response = client.post(
        "/modulo/2/controladores/7/estado",
        data={"estado": "Inactivo"},
    )

    assert response.status_code == 302
    assert "controller_action=status_inactive" in response.location
    assert updated == [(7, False, 2)]


def test_module_controller_bulk_delete_is_scoped_and_audited(monkeypatch):
    deleted = []
    histories = []
    controllers = [
        {"id": 7, "nombre": "Ana García", "credencial": "7788", "sexo": "Femenino", "mod1": 2, "active": True},
        {"id": 8, "nombre": "Luis Pérez", "credencial": "7799", "sexo": "Masculino", "mod1": 2, "active": False},
    ]
    monkeypatch.setattr(web, "initialize_schema", lambda: None)
    monkeypatch.setattr(
        web,
        "delete_controllers_from_module",
        lambda controller_ids, module_number: deleted.append((controller_ids, module_number)) or controllers,
    )
    monkeypatch.setattr(web, "record_history", lambda *args, **kwargs: histories.append((args, kwargs)))

    client = web.app.test_client()
    with client.session_transaction() as session:
        session["account"] = {"username": "user2", "module_number": 2, "is_admin": False}

    response = client.post(
        "/modulo/2/controladores/eliminar-seleccionados",
        data={"controller_ids": ["7", "8", "7"]},
    )

    assert response.status_code == 302
    assert "controller_action=bulk_deleted" in response.location
    assert deleted == [([7, 8], 2)]
    assert len(histories) == 2

    forbidden_response = client.post(
        "/modulo/3/controladores/eliminar-seleccionados",
        data={"controller_ids": ["7"]},
    )
    assert forbidden_response.status_code == 302
    assert deleted == [([7, 8], 2)]


def test_module_controller_creation_surfaces_database_failure(monkeypatch, caplog):
    monkeypatch.setattr(web, "initialize_schema", lambda: None)
    monkeypatch.setattr(web, "fetch_controller_by_credential", lambda credential: None)

    def fail_create_controller(payload):
        raise RuntimeError("database unavailable")

    monkeypatch.setattr(web, "create_controller", fail_create_controller)

    client = web.app.test_client()
    with client.session_transaction() as session:
        session["account"] = {"username": "user2", "module_number": 2, "is_admin": False}

    response = client.post(
        "/modulo/2/controladores",
        data={"nombre": "Ana García", "credencial": "7788", "sexo": "Femenino"},
    )

    assert response.status_code == 302
    assert "controller_action=error" in response.location
    assert "controller_error=RuntimeError" in response.location
    assert "database unavailable" in caplog.text


def test_controller_update_and_delete_endpoints(monkeypatch):
    app = web.app

    class FakeCursor:
        def __enter__(self):
            return self

        def __exit__(self, exc_type, exc_value, traceback):
            return False

        def execute(self, query, params):
            assert params == (7,)

        def fetchone(self):
            return ("Ana anterior", "7788", "Femenino", 2, True)

    class FakeConnection:
        def __enter__(self):
            return self

        def __exit__(self, exc_type, exc_value, traceback):
            return False

        def cursor(self):
            return FakeCursor()

    def fake_initialize_schema():
        return None

    def fake_update_controller(controller_id, payload, module_scope=None):
        assert controller_id == 7
        assert payload == {
            "nombre": "Ana",
            "credencial": "7788",
            "sexo": "Femenino",
            "mod1": 2,
            "active": True,
        }
        assert module_scope == 2
        return {"id": 7, "nombre": "Ana", "credencial": "7788", "sexo": "Femenino", "mod1": 2, "active": True}

    def fake_delete_controller(controller_id, module_scope=None):
        assert controller_id == 7
        assert module_scope == 2
        return True

    monkeypatch.setattr(web, "initialize_schema", fake_initialize_schema)
    monkeypatch.setattr(web, "get_connection", lambda: FakeConnection())
    monkeypatch.setattr(web, "update_controller", fake_update_controller)
    monkeypatch.setattr(web, "delete_controller", fake_delete_controller)
    monkeypatch.setattr(web, "record_history", lambda *args, **kwargs: None)

    client = app.test_client()

    with client.session_transaction() as session:
        session["account"] = {"username": "user2", "module_number": 2, "is_admin": False}

    response = client.put(
        "/api/controladores/7",
        json={"nombre": "Ana", "credencial": "7788", "sexo": "Femenino"},
    )
    assert response.status_code == 200
    assert response.get_json()["credencial"] == "7788"

    response = client.delete("/api/controladores/7")
    assert response.status_code == 200
    assert response.get_json()["ok"] is True
