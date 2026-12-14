"""Comprehensive backend API, 3-role RBAC, Purchase Request workflow, and ML tests."""
from __future__ import annotations

import os
import sys
import unittest

BACKEND_DIR = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
if BACKEND_DIR not in sys.path:
    sys.path.insert(0, BACKEND_DIR)

from sqlalchemy.pool import StaticPool
from app import create_app
from config.settings import Config
from database.db import db
from database.seed import seed_demonstration_data


class TestConfig(Config):
    TESTING = True
    SQLALCHEMY_DATABASE_URI = "sqlite:///:memory:"
    SQLALCHEMY_ENGINE_OPTIONS = {
        "connect_args": {"check_same_thread": False},
        "poolclass": StaticPool,
    }
    SECRET_KEY = "test-secret-key-at-least-32-bytes-long"
    JWT_SECRET_KEY = "test-jwt-secret-key-at-least-32-bytes-long"


class SparePartsPlannerTestCase(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.app = create_app(TestConfig)
        cls.client = cls.app.test_client()
        with cls.app.app_context():
            db.create_all()
            seed_demonstration_data(force=True)

    @classmethod
    def tearDownClass(cls):
        with cls.app.app_context():
            db.drop_all()

    def _login(self, identifier: str, password: str) -> str:
        res = self.client.post(
            "/api/auth/login",
            json={"identifier": identifier, "password": password},
        )
        self.assertEqual(res.status_code, 200, res.get_json())
        return res.get_json()["token"]

    def test_01_health_endpoint(self):
        res = self.client.get("/api/health")
        self.assertEqual(res.status_code, 200)
        body = res.get_json()
        self.assertEqual(body["status"], "healthy")
        self.assertEqual(body["database"], "connected")

    def test_02_protected_endpoints_require_auth(self):
        res = self.client.get("/api/dashboard/summary")
        self.assertEqual(res.status_code, 401)

    def test_03_register_login_and_logout(self):
        reg = self.client.post(
            "/api/auth/register",
            json={
                "username": "testtech",
                "email": "testtech@example.com",
                "full_name": "Test Technician",
                "password": "Password123",
                "department": "Maintenance",
                "role": "engineer",
            },
        )
        self.assertEqual(reg.status_code, 201)
        token = reg.get_json()["token"]

        me = self.client.get("/api/auth/me", headers={"Authorization": f"Bearer {token}"})
        self.assertEqual(me.status_code, 200)
        self.assertEqual(me.get_json()["user"]["role"], "engineer")

        out = self.client.post("/api/auth/logout", headers={"Authorization": f"Bearer {token}"})
        self.assertEqual(out.status_code, 200)

        after = self.client.get("/api/auth/me", headers={"Authorization": f"Bearer {token}"})
        self.assertEqual(after.status_code, 401)

    def test_04_role_based_access_control(self):
        eng_token = self._login("engineer@plantai.demo", "Engineer@123")
        inv_token = self._login("inventory@plantai.demo", "Inventory@123")
        adm_token = self._login("admin@plantai.demo", "Admin@123")

        # Engineer cannot manage users or create spare parts
        self.assertEqual(
            self.client.get("/api/users", headers={"Authorization": f"Bearer {eng_token}"}).status_code,
            403,
        )
        self.assertEqual(
            self.client.post(
                "/api/inventory/parts",
                headers={"Authorization": f"Bearer {eng_token}"},
                json={"part_number": "X-1", "name": "X", "category": "Bearings"},
            ).status_code,
            403,
        )

        # Inventory Manager cannot manage users, machines, or demand AI
        self.assertEqual(
            self.client.get("/api/users", headers={"Authorization": f"Bearer {inv_token}"}).status_code,
            403,
        )
        self.assertEqual(
            self.client.get(
                "/api/ai/predictions", headers={"Authorization": f"Bearer {inv_token}"}
            ).status_code,
            403,
        )
        self.assertEqual(
            self.client.get(
                "/api/maintenance/records", headers={"Authorization": f"Bearer {inv_token}"}
            ).status_code,
            403,
        )

        # Admin can list users
        users_res = self.client.get("/api/users", headers={"Authorization": f"Bearer {adm_token}"})
        self.assertEqual(users_res.status_code, 200)
        self.assertGreaterEqual(len(users_res.get_json()["users"]), 3)

    def test_05_inventory_crud_and_stock_transaction(self):
        inv_token = self._login("inventory@plantai.demo", "Inventory@123")
        headers = {"Authorization": f"Bearer {inv_token}"}

        create_res = self.client.post(
            "/api/inventory/parts",
            headers=headers,
            json={
                "part_number": "SP-TEST-99",
                "name": "Test Coupling",
                "category": "Belts & Drives",
                "current_stock": 20,
                "minimum_stock": 5,
                "reorder_point": 10,
                "maximum_stock": 50,
                "unit_cost": 45.0,
                "lead_time_days": 5,
            },
        )
        self.assertEqual(create_res.status_code, 201)
        part_id = create_res.get_json()["part"]["id"]

        tx_res = self.client.post(
            f"/api/inventory/parts/{part_id}/stock",
            headers=headers,
            json={"transaction_type": "OUT", "quantity": 6, "notes": "Test issue"},
        )
        self.assertEqual(tx_res.status_code, 200)
        self.assertEqual(tx_res.get_json()["part"]["current_stock"], 14)

        del_res = self.client.delete(f"/api/inventory/parts/{part_id}", headers=headers)
        self.assertEqual(del_res.status_code, 200)

    def test_06_full_purchase_request_workflow(self):
        eng_token = self._login("engineer@plantai.demo", "Engineer@123")
        adm_token = self._login("admin@plantai.demo", "Admin@123")
        inv_token = self._login("inventory@plantai.demo", "Inventory@123")

        # 1. Engineer checks demand predictions & sends a purchase request
        preds_res = self.client.get(
            "/api/ai/predictions?horizon_days=30",
            headers={"Authorization": f"Bearer {eng_token}"},
        )
        self.assertEqual(preds_res.status_code, 200)
        first_pred = preds_res.get_json()["predictions"][0]
        part_id = first_pred["spare_part_id"]
        stock_before = first_pred["current_stock"]

        pr_create = self.client.post(
            "/api/purchase-requests",
            headers={"Authorization": f"Bearer {eng_token}"},
            json={
                "spare_part_id": part_id,
                "requested_quantity": 5,
                "urgency": "High",
                "reason": "Predicted 30d demand exceeds stock.",
            },
        )
        self.assertEqual(pr_create.status_code, 201)
        pr_id = pr_create.get_json()["purchase_request"]["id"]

        # 2. Engineer cannot approve their own request
        self.assertEqual(
            self.client.patch(
                f"/api/purchase-requests/{pr_id}/approve",
                headers={"Authorization": f"Bearer {eng_token}"},
            ).status_code,
            403,
        )

        # 3. Admin approves request
        app_res = self.client.patch(
            f"/api/purchase-requests/{pr_id}/approve",
            headers={"Authorization": f"Bearer {adm_token}"},
            json={"admin_notes": "Approved for purchase."},
        )
        self.assertEqual(app_res.status_code, 200)
        self.assertEqual(app_res.get_json()["purchase_request"]["status"], "Approved")

        # 4. Inventory Manager marks Ordered -> Fulfilled and stock updates automatically
        ord_res = self.client.patch(
            f"/api/purchase-requests/{pr_id}/process",
            headers={"Authorization": f"Bearer {inv_token}"},
            json={"action": "Ordered"},
        )
        self.assertEqual(ord_res.status_code, 200)
        self.assertEqual(ord_res.get_json()["purchase_request"]["status"], "Ordered")

        ful_res = self.client.patch(
            f"/api/purchase-requests/{pr_id}/process",
            headers={"Authorization": f"Bearer {inv_token}"},
            json={"action": "Fulfilled"},
        )
        self.assertEqual(ful_res.status_code, 200)
        self.assertEqual(ful_res.get_json()["purchase_request"]["status"], "Fulfilled")
        self.assertEqual(ful_res.get_json()["part"]["current_stock"], stock_before + 5)

    def test_07_machine_hours_and_maintenance_priority(self):
        eng_token = self._login("engineer@plantai.demo", "Engineer@123")
        headers = {"Authorization": f"Bearer {eng_token}"}

        m_res = self.client.get("/api/machines", headers=headers)
        self.assertEqual(m_res.status_code, 200)
        first_machine = m_res.get_json()["machines"][0]

        hrs_res = self.client.post(
            f"/api/machines/{first_machine['id']}/hours",
            headers=headers,
            json={"added_hours": 100, "condition_status": "Poor"},
        )
        self.assertEqual(hrs_res.status_code, 200)
        self.assertIn("priority_explanation", hrs_res.get_json()["machine"])

        prio_res = self.client.get("/api/maintenance/priorities", headers=headers)
        self.assertEqual(prio_res.status_code, 200)
        self.assertGreaterEqual(len(prio_res.get_json()["priorities"]), 10)


if __name__ == "__main__":
    unittest.main()
