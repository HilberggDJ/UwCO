import os
import json
import logging
import boto3
from botocore.exceptions import ClientError

logger = logging.getLogger()
logger.setLevel(logging.INFO)

dynamodb = boto3.resource(
    "dynamodb",
    endpoint_url=os.environ.get("DYNAMODB_ENDPOINT_URL", None),
    region_name=os.environ.get("AWS_REGION", "us-east-1")
)
table_name = os.environ.get("TABLE_NAME", "Requests")
table = dynamodb.Table(table_name)

def lambda_handler(event, context):
    logger.info(f"Received event: {json.dumps(event)}")

    # Extract method and path (supporting HTTP API payload v2.0 and v1.0)
    request_context = event.get("requestContext", {})
    http_info = request_context.get("http", {})
    method = http_info.get("method") or event.get("httpMethod", "GET")
    path = event.get("rawPath") or event.get("path", "/")
    path_params = event.get("pathParameters") or {}

    # Legacy S3 support if query parameter 'imie' is present
    query_params = event.get("queryStringParameters") or {}
    if "imie" in query_params and method == "GET":
        return handle_legacy_s3(query_params)

    # Lab 4 endpoints: POST /requests and GET /requests/{id}
    if method == "POST" and ("/requests" in path):
        return handle_post_request(event)
    elif method == "GET" and ("/requests/" in path or path_params.get("id")):
        req_id = path_params.get("id")
        if not req_id:
            # Extract from path if pathParameters is missing
            parts = path.strip("/").split("/")
            if len(parts) >= 2 and parts[0] == "requests":
                req_id = parts[1]
        return handle_get_request(req_id)
    else:
        return {
            "statusCode": 404,
            "headers": {"Content-Type": "application/json; charset=utf-8"},
            "body": json.dumps({"error": "Not Found or Invalid Route", "path": path, "method": method})
        }

def handle_post_request(event):
    body_str = event.get("body")
    if not body_str:
        logger.warning("POST /requests: Missing request body")
        return {
            "statusCode": 400,
            "headers": {"Content-Type": "application/json; charset=utf-8"},
            "body": json.dumps({"error": "Missing request body"})
        }

    try:
        data = json.loads(body_str)
    except json.JSONDecodeError as e:
        logger.warning(f"POST /requests: Invalid JSON: {e}")
        return {
            "statusCode": 400,
            "headers": {"Content-Type": "application/json; charset=utf-8"},
            "body": json.dumps({"error": "Invalid JSON syntax", "details": str(e)})
        }

    # Validation of required fields according to contract
    required_fields = ["requestId", "caseId", "group", "scenario"]
    for field in required_fields:
        if field not in data or not str(data[field]).strip():
            logger.warning(f"POST /requests: Missing or empty required field: {field}")
            return {
                "statusCode": 400,
                "headers": {"Content-Type": "application/json; charset=utf-8"},
                "body": json.dumps({"error": f"Missing or empty required field: {field}"})
            }

    req_id = str(data["requestId"])
    item_payload = {
        "requestId": req_id,
        "caseId": str(data["caseId"]),
        "group": str(data["group"]),
        "scenario": str(data["scenario"]),
        "apiVersion": "1.0",
        "status": "DRAFT"
    }

    # Include variant fields if present (sku, quantity, amountMinor, currency)
    for opt in ["sku", "quantity", "amountMinor", "currency"]:
        if opt in data:
            item_payload[opt] = data[opt]

    try:
        # Conditional write: create only if requestId does not exist
        table.put_item(
            Item=item_payload,
            ConditionExpression="attribute_not_exists(requestId)"
        )
        logger.info(f"Successfully created draft request: {req_id}")
        return {
            "statusCode": 201,
            "headers": {"Content-Type": "application/json; charset=utf-8"},
            "body": json.dumps({"message": "Draft created successfully", "requestId": req_id, "status": "DRAFT", "apiVersion": "1.0"})
        }
    except ClientError as e:
        if e.response["Error"]["Code"] == "ConditionalCheckFailedException":
            # Item already exists. Check if data is identical (idempotent) or different (conflict)
            try:
                existing = table.get_item(Key={"requestId": req_id}, ConsistentRead=True)
                existing_item = existing.get("Item", {})

                # Compare relevant fields (excluding dynamic timestamps if any)
                match = True
                for k, v in item_payload.items():
                    if existing_item.get(k) != v:
                        match = False
                        break

                if match:
                    logger.info(f"Idempotent retry for request {req_id}: data matches existing record.")
                    return {
                        "statusCode": 200,
                        "headers": {"Content-Type": "application/json; charset=utf-8"},
                        "body": json.dumps({"message": "Request already exists with identical data", "requestId": req_id, "status": existing_item.get("status", "DRAFT"), "apiVersion": existing_item.get("apiVersion", "1.0")})
                    }
                else:
                    logger.warning(f"Conflict (409) for request {req_id}: data differs from existing record.")
                    return {
                        "statusCode": 409,
                        "headers": {"Content-Type": "application/json; charset=utf-8"},
                        "body": json.dumps({"error": "Conflict: Request ID already exists with different data", "requestId": req_id})
                    }
            except Exception as ex:
                logger.error(f"Error checking existing item for {req_id}: {ex}")
                return {
                    "statusCode": 500,
                    "headers": {"Content-Type": "application/json; charset=utf-8"},
                    "body": json.dumps({"error": "Internal server error during conflict resolution", "details": str(ex)})
                }
        else:
            logger.error(f"DynamoDB ClientError: {e}")
            return {
                "statusCode": 500,
                "headers": {"Content-Type": "application/json; charset=utf-8"},
                "body": json.dumps({"error": "Database error", "details": str(e)})
            }
    except Exception as e:
        logger.error(f"Unexpected error in POST /requests: {e}")
        return {
            "statusCode": 500,
            "headers": {"Content-Type": "application/json; charset=utf-8"},
            "body": json.dumps({"error": "Internal server error", "details": str(e)})
        }

def handle_get_request(req_id):
    if not req_id:
        return {
            "statusCode": 400,
            "headers": {"Content-Type": "application/json; charset=utf-8"},
            "body": json.dumps({"error": "Missing request ID in path"})
        }

    logger.info(f"GET /requests/{req_id}: Fetching record")
    try:
        response = table.get_item(
            Key={"requestId": req_id},
            ConsistentRead=True
        )
        item = response.get("Item")
        if not item:
            logger.warning(f"GET /requests/{req_id}: Request not found (404)")
            return {
                "statusCode": 404,
                "headers": {"Content-Type": "application/json; charset=utf-8"},
                "body": json.dumps({"error": "Request not found", "requestId": req_id})
            }

        logger.info(f"Successfully retrieved request {req_id}")
        return {
            "statusCode": 200,
            "headers": {"Content-Type": "application/json; charset=utf-8"},
            "body": json.dumps(item)
        }
    except Exception as e:
        logger.error(f"Error reading from DynamoDB for {req_id}: {e}")
        return {
            "statusCode": 500,
            "headers": {"Content-Type": "application/json; charset=utf-8"},
            "body": json.dumps({"error": "Database error", "details": str(e)})
        }

def handle_legacy_s3(query_params):
    import html
    s3 = boto3.client(
        "s3",
        endpoint_url=os.environ.get("S3_ENDPOINT_URL", "http://localstack:4566"),
        aws_access_key_id="test",
        aws_secret_access_key="test",
        region_name="us-east-1"
    )
    name = (query_params.get("imie") or "").strip()
    try:
        response = s3.get_object(
            Bucket=os.environ["TEMPLATE_BUCKET"],
            Key=os.environ.get("TEMPLATE_KEY", "template.html")
        )
        template = response["Body"].read().decode("utf-8")
        page = template.replace("{{IMIE}}", html.escape(name))
        return {
            "statusCode": 200,
            "headers": {"Content-Type": "text/html; charset=utf-8"},
            "body": page
        }
    except Exception as e:
        return {
            "statusCode": 500,
            "headers": {"Content-Type": "text/plain; charset=utf-8"},
            "body": f"S3 Error: {str(e)}"
        }
