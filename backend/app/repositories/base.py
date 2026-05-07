from __future__ import annotations
"""Base DynamoDB repository with common operations."""

import logging
from typing import Any
import boto3
from botocore.exceptions import ClientError
from app.config import get_settings

logger = logging.getLogger(__name__)


class DynamoDBRepository:
    """Base repository for DynamoDB operations."""

    def __init__(self, table_name: str):
        settings = get_settings()
        self._table_name = f"{settings.app_name}-{table_name}-{settings.app_env}"
        kwargs: dict[str, Any] = {"region_name": settings.aws_region}
        if settings.dynamodb_endpoint:
            kwargs["endpoint_url"] = settings.dynamodb_endpoint
            kwargs["aws_access_key_id"] = settings.aws_access_key_id
            kwargs["aws_secret_access_key"] = settings.aws_secret_access_key
        self._resource = boto3.resource("dynamodb", **kwargs)
        self._table = self._resource.Table(self._table_name)

    async def put_item(self, item: dict) -> dict:
        try:
            self._table.put_item(Item=item)
            return item
        except ClientError as e:
            logger.error(f"DynamoDB put_item failed: {e}")
            raise

    async def get_item(self, key: dict) -> dict | None:
        try:
            response = self._table.get_item(Key=key)
            return response.get("Item")
        except ClientError as e:
            logger.error(f"DynamoDB get_item failed: {e}")
            raise

    async def update_item(
        self, key: dict, update_expression: str,
        expression_values: dict, expression_names: dict | None = None,
    ) -> dict:
        try:
            kwargs: dict[str, Any] = {
                "Key": key,
                "UpdateExpression": update_expression,
                "ExpressionAttributeValues": expression_values,
                "ReturnValues": "ALL_NEW",
            }
            if expression_names:
                kwargs["ExpressionAttributeNames"] = expression_names
            response = self._table.update_item(**kwargs)
            return response.get("Attributes", {})
        except ClientError as e:
            logger.error(f"DynamoDB update_item failed: {e}")
            raise

    async def query(
        self, key_condition: str, expression_values: dict,
        index_name: str | None = None, limit: int = 100,
        scan_forward: bool = True,
    ) -> list[dict]:
        try:
            kwargs: dict[str, Any] = {
                "KeyConditionExpression": key_condition,
                "ExpressionAttributeValues": expression_values,
                "Limit": limit,
                "ScanIndexForward": scan_forward,
            }
            if index_name:
                kwargs["IndexName"] = index_name
            response = self._table.query(**kwargs)
            return response.get("Items", [])
        except ClientError as e:
            logger.error(f"DynamoDB query failed: {e}")
            raise

    async def delete_item(self, key: dict) -> None:
        try:
            self._table.delete_item(Key=key)
        except ClientError as e:
            logger.error(f"DynamoDB delete_item failed: {e}")
            raise

    async def scan_all(self, limit: int = 100) -> list[dict]:
        try:
            response = self._table.scan(Limit=limit)
            return response.get("Items", [])
        except ClientError as e:
            logger.error(f"DynamoDB scan failed: {e}")
            raise
