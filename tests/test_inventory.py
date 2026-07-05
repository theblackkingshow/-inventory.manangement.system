import copy
from unittest.mock import patch

import pytest

import app


@pytest.fixture(autouse=True)
def reset_inventory():
    app.INVENTORY[:] = copy.deepcopy(app.SEED_INVENTORY)
    yield
    app.INVENTORY[:] = copy.deepcopy(app.SEED_INVENTORY)


def test_get_inventory_returns_seeded_items():
    client = app.app.test_client()
    response = client.get('/inventory')

    assert response.status_code == 200
    payload = response.get_json()
    assert isinstance(payload, list)
    assert payload[0]['name'] == 'Organic Almond Milk'


def test_create_item_adds_new_inventory_entry():
    client = app.app.test_client()
    response = client.post('/inventory', json={
        'name': 'Granola Bars',
        'price': 2.75,
        'stock': 18,
        'barcode': '1111111111111'
    })

    assert response.status_code == 201
    payload = response.get_json()
    assert payload['name'] == 'Granola Bars'
    assert payload['id'] == 4


def test_patch_item_updates_existing_fields():
    client = app.app.test_client()
    response = client.patch('/inventory/2', json={'price': 6.99, 'stock': 7})

    assert response.status_code == 200
    payload = response.get_json()
    assert payload['price'] == 6.99
    assert payload['stock'] == 7


def test_delete_item_removes_item():
    client = app.app.test_client()
    response = client.delete('/inventory/1')

    assert response.status_code == 200
    assert all(item['id'] != 1 for item in app.INVENTORY)


def test_fetch_product_details_uses_api_client():
    fake_response = type('Resp', (), {'status_code': 200, 'json': lambda self: {'product': {'product_name': 'Test Milk', 'brands': 'Acme', 'ingredients_text': 'Water'}}})()

    with patch('app.requests.get', return_value=fake_response):
        details = app.fetch_product_details(barcode='1234567890123')

    assert details['product']['product_name'] == 'Test Milk'


def test_health_endpoint_reports_ok():
    client = app.app.test_client()
    response = client.get('/health')

    assert response.status_code == 200
    assert response.get_json() == {'status': 'ok'}


def test_import_product_route_adds_enriched_item_to_inventory():
    fake_payload = {
        'product': {
            'product_name': 'Imported Yogurt',
            'brands': 'Sunny Farms',
            'ingredients_text': 'Milk, culture',
        }
    }

    with patch('app.fetch_product_details', return_value=fake_payload):
        client = app.app.test_client()
        response = client.post('/import-product', data={'barcode': '9999999999999'})

    assert response.status_code == 201
    payload = response.get_json()
    assert payload['name'] == 'Imported Yogurt'
    assert payload['barcode'] == '9999999999999'
    assert payload['category'] == 'Sunny Farms'
