import pytest
import uuid
from datetime import datetime, timezone
from types import SimpleNamespace
from main import app
from app.core.security import get_current_user
import app.services.supabase_client as sb_service
import app.api.v1.endpoints.datasets as datasets_ep
import app.api.v1.endpoints.analysis as analysis_ep


class MockQuery:
    def __init__(self, db, table):
        self.db = db
        self.table = table
        self._action = "select"
        self._filters = []
        self._data_to_insert = None
        self._data_to_update = None
        self._limit_n = None
        self._offset_n = 0
        self._order_col = None
        self._order_desc = False

    def select(self, cols="*", count=None):
        self._action = "select"
        return self

    def eq(self, col, val):
        self._filters.append((col, val))
        return self

    def limit(self, n):
        self._limit_n = n
        return self

    def order(self, col, desc=False):
        self._order_col = col
        self._order_desc = desc
        return self

    def range(self, start, end):
        self._offset_n = start
        self._limit_n = (end - start) + 1
        return self

    def insert(self, data):
        self._action = "insert"
        self._data_to_insert = data
        return self

    def update(self, data):
        self._action = "update"
        self._data_to_update = data
        return self

    def delete(self):
        self._action = "delete"
        return self

    def execute(self):
        records = self.db.setdefault(self.table, [])
        if self._action == "insert":
            items = self._data_to_insert if isinstance(self._data_to_insert, list) else [self._data_to_insert]
            res = []
            for it in items:
                rec = dict(it)
                if "id" not in rec:
                    rec["id"] = str(uuid.uuid4())
                if "created_at" not in rec:
                    rec["created_at"] = datetime.now(timezone.utc).isoformat()
                records.append(rec)
                res.append(rec)
            return type("Resp", (), {"data": res, "count": len(res)})()

        # Filtering
        matched = []
        for r in records:
            match = True
            for col, val in self._filters:
                actual_val = r.get(col)
                if col in ("workspaces.owner_id", "workspaces!inner.owner_id"):
                    ws_id = r.get("workspace_id")
                    ws = next((w for w in self.db.get("workspaces", []) if str(w.get("id")) == str(ws_id)), None)
                    actual_val = ws.get("owner_id") if ws else None
                if str(actual_val) != str(val):
                    match = False
                    break
            if match:
                matched.append(r)

        if self._action == "delete":
            self.db[self.table] = [r for r in records if r not in matched]
            return type("Resp", (), {"data": matched, "count": len(matched)})()

        if self._action == "update":
            for r in matched:
                r.update(self._data_to_update)
            return type("Resp", (), {"data": matched, "count": len(matched)})()

        # Select
        total = len(matched)
        if self._order_col:
            matched.sort(
                key=lambda x: str(x.get(self._order_col, "")),
                reverse=self._order_desc,
            )
        if self._offset_n:
            matched = matched[self._offset_n:]
        if self._limit_n is not None:
            matched = matched[:self._limit_n]

        res_data = []
        for r in matched:
            item = dict(r)
            if self.table == "datasets":
                ws_id = item.get("workspace_id")
                ws = next((w for w in self.db.get("workspaces", []) if str(w.get("id")) == str(ws_id)), None)
                if ws:
                    item["workspaces"] = {"owner_id": ws.get("owner_id")}
            res_data.append(item)
        return type("Resp", (), {"data": res_data, "count": total})()


class MockSupabaseClient:
    def __init__(self):
        self.db = {
            "workspaces": [
                {
                    "id": "00000000-0000-0000-0000-000000000001",
                    "owner_id": "00000000-0000-0000-0000-000000000000",
                    "name": "Workspace Utama",
                }
            ]
        }
        self.auth = type(
            "Auth",
            (),
            {
                "admin": type(
                    "Admin",
                    (),
                    {
                        "list_users": lambda: [
                            type("User", (), {"id": "00000000-0000-0000-0000-000000000000"})()
                        ],
                        "create_user": lambda data: type(
                            "NewUser",
                            (),
                            {"user": type("U", (), {"id": "00000000-0000-0000-0000-000000000000"})()},
                        )(),
                    },
                )(),
            },
        )()

    def table(self, name):
        return MockQuery(self.db, name)


_global_mock_client = MockSupabaseClient()


@pytest.fixture(autouse=True)
def override_auth():
    """
    By default, authenticate all test requests with a mock test user.
    Specific security tests can clear dependency_overrides to test 401 Unauthorized.
    """
    mock_user = SimpleNamespace(
        id="00000000-0000-0000-0000-000000000000",
        email="test@datalens.local",
    )
    app.dependency_overrides[get_current_user] = lambda: mock_user
    yield
    app.dependency_overrides.pop(get_current_user, None)


@pytest.fixture(autouse=True)
def mock_supabase(monkeypatch):
    """
    Mock Supabase database client during tests so tests do not rely on an external cloud network.
    """
    monkeypatch.setattr(sb_service, "get_supabase_client", lambda: _global_mock_client)
    monkeypatch.setattr(datasets_ep, "get_supabase_client", lambda: _global_mock_client)
    monkeypatch.setattr(analysis_ep, "get_supabase_client", lambda: _global_mock_client)
