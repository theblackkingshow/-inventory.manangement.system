# Inventory Management System

A Flask-based inventory management system with CRUD endpoints, an external product lookup integration, and a CLI.

## Features
- REST API for inventory items
- OpenFoodFacts-based product lookup by barcode or name
- CLI for add/list/view/update/delete and lookup commands
- Pytest coverage for core behavior

## Installation
```bash
python -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
```

## Run the API
```bash
flask --app app run --debug
```

## CLI examples
```bash
python app.py add --name "Apple Juice" --price 3.99 --stock 10 --barcode 1234567890123
python app.py list
python app.py view 1
python app.py update 1 --stock 15
python app.py delete 1
python app.py lookup --barcode 3017620422003
```

## API endpoints
- GET /inventory
- GET /inventory/<id>
- POST /inventory
- PATCH /inventory/<id>
- DELETE /inventory/<id>
- POST /import-product

## Git workflow
- Create a feature branch for each major enhancement.
- Commit changes with clear messages.
- Merge the feature branch back into master after review.
- Keep the branch history concise and delete completed feature branches.
