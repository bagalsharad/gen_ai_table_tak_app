from __future__ import annotations
"""Database initialization and seed data for development."""

import logging
import boto3
from app.config import get_settings
from app.models.menu import MenuItem, MenuItemModifierGroup, MenuItemModifierOption
from app.models.table import Table
from app.services.menu_service import MenuService
from app.services.table_service import TableService
from app.dependencies import get_menu_service, get_table_service

logger = logging.getLogger(__name__)

RESTAURANT_ID = "REST-001"


def _get_dynamodb_client():
    settings = get_settings()
    from botocore.config import Config
    kwargs = {
        "region_name": settings.aws_region,
        "config": Config(connect_timeout=2, read_timeout=2, retries={"max_attempts": 0}),
    }
    if settings.dynamodb_endpoint:
        kwargs["endpoint_url"] = settings.dynamodb_endpoint
        kwargs["aws_access_key_id"] = settings.aws_access_key_id
        kwargs["aws_secret_access_key"] = settings.aws_secret_access_key
    return boto3.client("dynamodb", **kwargs)


def _create_table_if_not_exists(client, table_name: str, gsis: list[dict] | None = None):
    """Create a DynamoDB table if it doesn't exist."""
    settings = get_settings()
    full_name = f"{settings.app_name}-{table_name}-{settings.app_env}"
    try:
        client.describe_table(TableName=full_name)
        logger.info(f"Table {full_name} already exists")
        return
    except client.exceptions.ResourceNotFoundException:
        pass

    key_schema = [
        {"AttributeName": "PK", "KeyType": "HASH"},
        {"AttributeName": "SK", "KeyType": "RANGE"},
    ]
    attr_defs = [
        {"AttributeName": "PK", "AttributeType": "S"},
        {"AttributeName": "SK", "AttributeType": "S"},
    ]
    gsi_defs = []
    if gsis:
        for gsi in gsis:
            gsi_name = gsi["name"]
            gsi_defs.append({
                "IndexName": gsi_name,
                "KeySchema": [
                    {"AttributeName": f"{gsi_name}PK", "KeyType": "HASH"},
                    {"AttributeName": f"{gsi_name}SK", "KeyType": "RANGE"},
                ],
                "Projection": {"ProjectionType": "ALL"},
            })
            attr_defs.append({"AttributeName": f"{gsi_name}PK", "AttributeType": "S"})
            attr_defs.append({"AttributeName": f"{gsi_name}SK", "AttributeType": "S"})

    create_kwargs = {
        "TableName": full_name,
        "KeySchema": key_schema,
        "AttributeDefinitions": attr_defs,
        "BillingMode": "PAY_PER_REQUEST",
    }
    if gsi_defs:
        create_kwargs["GlobalSecondaryIndexes"] = gsi_defs

    client.create_table(**create_kwargs)
    logger.info(f"Created table: {full_name}")


def create_tables() -> bool:
    """Create all DynamoDB tables. Returns False if DynamoDB is unreachable."""
    try:
        client = _get_dynamodb_client()
        # Quick connectivity check
        client.list_tables(Limit=1)
    except Exception as e:
        logger.info(f"DynamoDB not available, skipping table creation: {e}")
        return False

    _create_table_if_not_exists(client, "orders", [
        {"name": "GSI1"}, {"name": "GSI2"}, {"name": "GSI3"},
    ])
    _create_table_if_not_exists(client, "menu", [{"name": "GSI1"}])
    _create_table_if_not_exists(client, "tables")
    _create_table_if_not_exists(client, "kitchen", [{"name": "GSI1"}])

    logger.info("All DynamoDB tables created")
    return True


def get_seed_menu_items() -> list[MenuItem]:
    """Return seed menu items for demo restaurant."""
    return [
        MenuItem(
            restaurant_id=RESTAURANT_ID, item_id="ITEM-001",
            name="Classic Margherita Pizza", description="San Marzano tomatoes, fresh mozzarella, basil, EVOO",
            price=16.99, category="Pizza", prep_time_minutes=15,
            tags=["vegetarian", "popular"], calories=850,
            modifier_groups=[
                MenuItemModifierGroup(name="Size", required=True, options=[
                    MenuItemModifierOption(name="10 inch", price_adjustment=0),
                    MenuItemModifierOption(name="14 inch", price_adjustment=4.00),
                ]),
                MenuItemModifierGroup(name="Crust", options=[
                    MenuItemModifierOption(name="Regular"),
                    MenuItemModifierOption(name="Thin Crust"),
                    MenuItemModifierOption(name="Gluten-Free", price_adjustment=2.50),
                ]),
            ],
        ),
        MenuItem(
            restaurant_id=RESTAURANT_ID, item_id="ITEM-002",
            name="Truffle Mushroom Risotto", description="Arborio rice, wild mushrooms, black truffle, parmesan",
            price=22.99, category="Entrees", prep_time_minutes=20,
            tags=["vegetarian", "gluten-free"], calories=680,
        ),
        MenuItem(
            restaurant_id=RESTAURANT_ID, item_id="ITEM-003",
            name="Grilled Atlantic Salmon", description="Norwegian salmon, lemon butter, seasonal vegetables",
            price=28.99, category="Entrees", prep_time_minutes=18,
            tags=["gluten-free", "healthy"], calories=520, allergens=["fish"],
        ),
        MenuItem(
            restaurant_id=RESTAURANT_ID, item_id="ITEM-004",
            name="Caesar Salad", description="Romaine hearts, house-made dressing, croutons, aged parmesan",
            price=13.99, category="Salads", prep_time_minutes=8,
            tags=["popular"], calories=380,
            modifier_groups=[
                MenuItemModifierGroup(name="Add Protein", max_selections=1, options=[
                    MenuItemModifierOption(name="Grilled Chicken", price_adjustment=5.00),
                    MenuItemModifierOption(name="Shrimp", price_adjustment=7.00),
                ]),
            ],
        ),
        MenuItem(
            restaurant_id=RESTAURANT_ID, item_id="ITEM-005",
            name="Wagyu Beef Burger", description="6oz wagyu patty, brioche bun, truffle aioli, aged cheddar",
            price=24.99, category="Burgers", prep_time_minutes=14,
            tags=["popular", "signature"], calories=920,
        ),
        MenuItem(
            restaurant_id=RESTAURANT_ID, item_id="ITEM-006",
            name="Tiramisu", description="Classic Italian dessert with espresso-soaked ladyfingers",
            price=12.99, category="Desserts", prep_time_minutes=5,
            tags=["popular"], calories=450,
        ),
        MenuItem(
            restaurant_id=RESTAURANT_ID, item_id="ITEM-007",
            name="Crispy Calamari", description="Lightly fried calamari, marinara sauce, lemon wedge",
            price=14.99, category="Appetizers", prep_time_minutes=10,
            tags=["popular"], calories=420, allergens=["shellfish", "gluten"],
        ),
        MenuItem(
            restaurant_id=RESTAURANT_ID, item_id="ITEM-008",
            name="Sparkling Water", description="San Pellegrino 750ml",
            price=5.99, category="Beverages", prep_time_minutes=1,
            calories=0,
        ),
        MenuItem(
            restaurant_id=RESTAURANT_ID, item_id="ITEM-009",
            name="House Red Wine", description="Glass of Chianti Classico",
            price=14.99, category="Beverages", prep_time_minutes=1,
            calories=125,
        ),
        MenuItem(
            restaurant_id=RESTAURANT_ID, item_id="ITEM-010",
            name="Penne Arrabbiata", description="Spicy tomato sauce, garlic, chili flakes, fresh parsley",
            price=15.99, category="Pasta", prep_time_minutes=12,
            tags=["vegetarian", "spicy"], calories=620,
        ),
    ]


def get_seed_tables() -> list[Table]:
    """Return seed tables for demo restaurant."""
    tables = []
    zones = ["main", "main", "main", "main", "patio", "patio", "private", "private", "bar", "bar"]
    capacities = [2, 4, 4, 6, 2, 4, 8, 12, 2, 2]
    for i in range(10):
        tables.append(Table(
            restaurant_id=RESTAURANT_ID,
            table_id=f"TBL-{str(i+1).zfill(3)}",
            table_number=i + 1,
            capacity=capacities[i],
            zone=zones[i],
        ))
    return tables


async def seed_data():
    """Seed the database with demo data."""
    menu_service = get_menu_service()
    table_service = get_table_service()

    await menu_service.seed_menu(RESTAURANT_ID, get_seed_menu_items())
    await table_service.seed_tables(RESTAURANT_ID, get_seed_tables())
    logger.info("Seed data loaded successfully")
