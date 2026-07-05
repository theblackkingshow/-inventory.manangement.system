"""Inventory management API and CLI entrypoint."""

from __future__ import annotations

import argparse
import copy
from typing import Any

import requests
from flask import Flask, jsonify, render_template_string, request

app = Flask(__name__)

SEED_INVENTORY = [
    {
        "id": 1,
        "name": "Organic Almond Milk",
        "price": 3.49,
        "stock": 12,
        "barcode": "0000000000000",
        "category": "Dairy Alternative",
    },
    {
        "id": 2,
        "name": "Whole Grain Bread",
        "price": 2.99,
        "stock": 20,
        "barcode": "1111111111111",
        "category": "Bakery",
    },
    {
        "id": 3,
        "name": "Green Tea",
        "price": 4.25,
        "stock": 8,
        "barcode": "2222222222222",
        "category": "Beverages",
    },
]

INVENTORY = copy.deepcopy(SEED_INVENTORY)


@app.get('/')
def index():
    return render_template_string("""
    <!doctype html>
    <html>
      <head><title>Inventory Admin Portal</title></head>
      <body>
        <h1>Inventory Admin Portal</h1>
        <p>Use the API endpoints or CLI to manage stock.</p>
        <form action="/import-product" method="post">
          <label>Barcode: <input name="barcode" /></label>
          <button type="submit">Fetch and add product</button>
        </form>
        <ul>
          <li>GET /inventory</li>
          <li>GET /inventory/&lt;id&gt;</li>
          <li>POST /inventory</li>
          <li>PATCH /inventory/&lt;id&gt;</li>
          <li>DELETE /inventory/&lt;id&gt;</li>
        </ul>
      </body>
    </html>
    """)


@app.get('/health')
def health_check():
    return jsonify({'status': 'ok'})


@app.post('/import-product')
def import_product():
    barcode = request.form.get('barcode', '').strip()
    if not barcode:
        return jsonify({'error': 'barcode is required'}), 400

    details = fetch_product_details(barcode=barcode)
    product = details.get('product', {})
    name = product.get('product_name') or 'Imported Product'
    brands = product.get('brands') or 'Unknown Brand'
    ingredients = product.get('ingredients_text') or ''

    item = {
        'id': (max((entry['id'] for entry in INVENTORY), default=0) + 1),
        'name': name,
        'price': 0.0,
        'stock': 0,
        'barcode': barcode,
        'category': brands,
        'ingredients': ingredients,
    }
    INVENTORY.append(item)
    return jsonify(item), 201


@app.get('/inventory')
def get_inventory():
    return jsonify(INVENTORY)


@app.get('/inventory/<int:item_id>')
def get_item(item_id: int):
    item = next((entry for entry in INVENTORY if entry['id'] == item_id), None)
    if item is None:
        return jsonify({'error': 'Item not found'}), 404
    return jsonify(item)


@app.post('/inventory')
def create_item():
    payload = request.get_json(silent=True) or {}
    if not payload.get('name'):
        return jsonify({'error': 'name is required'}), 400

    item = {
        'id': (max((entry['id'] for entry in INVENTORY), default=0) + 1),
        'name': payload['name'],
        'price': float(payload.get('price', 0.0)),
        'stock': int(payload.get('stock', 0)),
        'barcode': payload.get('barcode', ''),
        'category': payload.get('category', 'General'),
    }
    INVENTORY.append(item)
    return jsonify(item), 201


@app.patch('/inventory/<int:item_id>')
def update_item(item_id: int):
    payload = request.get_json(silent=True) or {}
    item = next((entry for entry in INVENTORY if entry['id'] == item_id), None)
    if item is None:
        return jsonify({'error': 'Item not found'}), 404

    for key in ('name', 'price', 'stock', 'barcode', 'category'):
        if key in payload:
            item[key] = payload[key]
            if key in {'price'}:
                item[key] = float(item[key])
            if key in {'stock'}:
                item[key] = int(item[key])

    return jsonify(item)


@app.delete('/inventory/<int:item_id>')
def delete_item(item_id: int):
    global INVENTORY
    item = next((entry for entry in INVENTORY if entry['id'] == item_id), None)
    if item is None:
        return jsonify({'error': 'Item not found'}), 404
    INVENTORY = [entry for entry in INVENTORY if entry['id'] != item_id]
    return jsonify({'deleted': item_id})


def fetch_product_details(*, barcode: str | None = None, product_name: str | None = None) -> dict[str, Any]:
    if barcode:
        url = f'https://world.openfoodfacts.org/api/v2/product/{barcode}.json'
    elif product_name:
        url = f'https://world.openfoodfacts.org/cgi/search.pl?search_terms={product_name}&search_simple=1&json=1'
    else:
        raise ValueError('Either barcode or product_name is required')

    response = requests.get(url, timeout=10)
    if hasattr(response, 'raise_for_status'):
        response.raise_for_status()
    elif getattr(response, 'status_code', 200) >= 400:
        raise requests.HTTPError(f'HTTP {response.status_code}')
    return response.json()


def _print_items(items: list[dict[str, Any]]) -> None:
    if not items:
        print('No inventory items found.')
        return
    for item in items:
        print(f"{item['id']}: {item['name']} | price=${item['price']:.2f} | stock={item['stock']} | barcode={item['barcode']}")


def _cli_add_item(args: argparse.Namespace) -> None:
    payload = {
        'name': args.name,
        'price': args.price,
        'stock': args.stock,
        'barcode': args.barcode,
        'category': args.category,
    }
    response = requests.post(f'{args.base_url}/inventory', json=payload, timeout=10)
    response.raise_for_status()
    print('Added item:', response.json())


def _cli_list_items(args: argparse.Namespace) -> None:
    response = requests.get(f'{args.base_url}/inventory', timeout=10)
    response.raise_for_status()
    _print_items(response.json())


def _cli_view_item(args: argparse.Namespace) -> None:
    response = requests.get(f'{args.base_url}/inventory/{args.item_id}', timeout=10)
    response.raise_for_status()
    print(response.json())


def _cli_update_item(args: argparse.Namespace) -> None:
    payload = {}
    if args.price is not None:
        payload['price'] = args.price
    if args.stock is not None:
        payload['stock'] = args.stock
    response = requests.patch(f'{args.base_url}/inventory/{args.item_id}', json=payload, timeout=10)
    response.raise_for_status()
    print('Updated item:', response.json())


def _cli_delete_item(args: argparse.Namespace) -> None:
    response = requests.delete(f'{args.base_url}/inventory/{args.item_id}', timeout=10)
    response.raise_for_status()
    print(response.json())


def _cli_lookup_product(args: argparse.Namespace) -> None:
    details = fetch_product_details(barcode=args.barcode) if args.barcode else fetch_product_details(product_name=args.product_name)
    print(details)


def main() -> None:
    parser = argparse.ArgumentParser(description='Inventory management CLI')
    parser.add_argument('--base-url', default='http://127.0.0.1:5000')
    subparsers = parser.add_subparsers(dest='command', required=True)

    add_parser = subparsers.add_parser('add', help='Add a new inventory item')
    add_parser.add_argument('--name', required=True)
    add_parser.add_argument('--price', type=float, default=0.0)
    add_parser.add_argument('--stock', type=int, default=0)
    add_parser.add_argument('--barcode', default='')
    add_parser.add_argument('--category', default='General')
    add_parser.set_defaults(func=_cli_add_item)

    list_parser = subparsers.add_parser('list', help='List inventory items')
    list_parser.set_defaults(func=_cli_list_items)

    view_parser = subparsers.add_parser('view', help='View a single item')
    view_parser.add_argument('item_id', type=int)
    view_parser.set_defaults(func=_cli_view_item)

    update_parser = subparsers.add_parser('update', help='Update an item')
    update_parser.add_argument('item_id', type=int)
    update_parser.add_argument('--price', type=float)
    update_parser.add_argument('--stock', type=int)
    update_parser.set_defaults(func=_cli_update_item)

    delete_parser = subparsers.add_parser('delete', help='Delete an item')
    delete_parser.add_argument('item_id', type=int)
    delete_parser.set_defaults(func=_cli_delete_item)

    lookup_parser = subparsers.add_parser('lookup', help='Lookup a product via OpenFoodFacts')
    lookup_parser.add_argument('--barcode')
    lookup_parser.add_argument('--product-name')
    lookup_parser.set_defaults(func=_cli_lookup_product)

    args = parser.parse_args()
    args.func(args)


if __name__ == '__main__':
    main()
