"""Comprehensive API test suite for TableTak backend."""
import requests
import json
import sys

BASE = "http://localhost:8000"
errors = []

# 1. Health
r = requests.get(f"{BASE}/health")
if r.status_code == 200:
    print(f"1. GET /health -> {r.status_code} ✅")
else:
    print(f"1. FAIL: {r.status_code}")
    errors.append(("health", r.text[:200]))

# 2. Login as admin
r = requests.post(f"{BASE}/api/v1/auth/login", json={"username": "admin1", "password": "demo123"})
if r.status_code == 200:
    print(f"2. POST /auth/login -> {r.status_code} ✅")
else:
    print(f"2. FAIL: {r.text}")
    errors.append(("login", r.text[:200]))
token = r.json().get("access_token", "")
headers = {"Authorization": f"Bearer {token}"}

# 3. Get menu (public)
r = requests.get(f"{BASE}/api/v1/menu")
if r.status_code == 200:
    data = r.json()
    print(f"3. GET /menu -> {r.status_code}, {data.get('count', 0)} items ✅")
else:
    print(f"3. FAIL: {r.status_code} {r.text[:200]}")
    errors.append(("menu", r.text[:200]))

# 4. Get menu item
r = requests.get(f"{BASE}/api/v1/menu/ITEM-001")
if r.status_code == 200:
    print(f"4. GET /menu/ITEM-001 -> {r.status_code}, {r.json().get('name', '?')} ✅")
else:
    print(f"4. FAIL: {r.status_code} {r.text[:200]}")
    errors.append(("menu_item", r.text[:200]))

# 5. List tables
r = requests.get(f"{BASE}/api/v1/tables", headers=headers)
if r.status_code == 200:
    data = r.json()
    print(f"5. GET /tables -> {r.status_code}, {data.get('count', 0)} tables ✅")
else:
    print(f"5. FAIL: {r.status_code} {r.text[:200]}")
    errors.append(("tables", r.text[:200]))

# 6. Get table
r = requests.get(f"{BASE}/api/v1/tables/TBL-001", headers=headers)
if r.status_code == 200:
    print(f"6. GET /tables/TBL-001 -> {r.status_code}, status={r.json().get('status', '?')} ✅")
else:
    print(f"6. FAIL: {r.status_code} {r.text[:200]}")
    errors.append(("table_detail", r.text[:200]))

# 7. Start session
r = requests.post(f"{BASE}/api/v1/tables/TBL-002/session", headers=headers, json={"customer_count": 2})
if r.status_code == 200:
    print(f"7. POST /tables/TBL-002/session -> {r.status_code}, session={r.json().get('session_id', '?')} ✅")
else:
    print(f"7. FAIL: {r.status_code} {r.text[:200]}")
    errors.append(("session", r.text[:200]))

# 8. Create order
r = requests.post(f"{BASE}/api/v1/orders", headers=headers, json={
    "restaurant_id": "REST-001", "table_id": "TBL-001",
    "items": [{"menu_item_id": "ITEM-001", "quantity": 2}, {"menu_item_id": "ITEM-004", "quantity": 1}],
    "customer_name": "Test User",
})
order_id = None
if r.status_code == 201:
    order = r.json()
    order_id = order["order_id"]
    print(f"8. POST /orders -> {r.status_code}, id={order_id}, total=${order['total_amount']} ✅")
else:
    print(f"8. FAIL: {r.status_code} {r.text[:200]}")
    errors.append(("create_order", r.text[:200]))

# 9. Get order
if order_id:
    r = requests.get(f"{BASE}/api/v1/orders/{order_id}", headers=headers)
    if r.status_code == 200:
        print(f"9. GET /orders/{order_id} -> {r.status_code} ✅")
    else:
        print(f"9. FAIL: {r.status_code} {r.text[:200]}")
        errors.append(("get_order", r.text[:200]))
else:
    print("9. SKIP (no order_id)")

# 10. Update order status
if order_id:
    r = requests.put(f"{BASE}/api/v1/orders/{order_id}/status", headers=headers, json={"status": "PREPARING"})
    if r.status_code == 200:
        print(f"10. PUT /orders/{order_id}/status -> {r.status_code}, status={r.json().get('status', '?')} ✅")
    else:
        print(f"10. FAIL: {r.status_code} {r.text[:200]}")
        errors.append(("update_status", r.text[:200]))
else:
    print("10. SKIP")

# 11. List orders by table
r = requests.get(f"{BASE}/api/v1/orders?table_id=TBL-001", headers=headers)
if r.status_code == 200:
    data = r.json()
    print(f"11. GET /orders?table_id=TBL-001 -> {r.status_code}, {data.get('count', 0)} orders ✅")
else:
    print(f"11. FAIL: {r.status_code} {r.text[:200]}")
    errors.append(("list_orders", r.text[:200]))

# 12. Kitchen queue
r = requests.get(f"{BASE}/api/v1/kitchen/queue", headers=headers)
if r.status_code == 200:
    print(f"12. GET /kitchen/queue -> {r.status_code}, {len(r.json())} items ✅")
else:
    print(f"12. FAIL: {r.status_code} {r.text[:200]}")
    errors.append(("kitchen_queue", r.text[:200]))

# 13. Kitchen load
r = requests.get(f"{BASE}/api/v1/kitchen/load", headers=headers)
if r.status_code == 200:
    data = r.json()
    print(f"13. GET /kitchen/load -> {r.status_code}, load={data.get('load_level', '?')} ✅")
else:
    print(f"13. FAIL: {r.status_code} {r.text[:200]}")
    errors.append(("kitchen_load", r.text[:200]))

# Summary
print(f"\n{'=' * 40}")
passed = 13 - len(errors)
print(f"RESULTS: {passed}/13 passed, {len(errors)} failed")
if errors:
    for name, err in errors:
        print(f"  ❌ {name}: {err}")
    sys.exit(1)
else:
    print("All endpoints working! ✅")
