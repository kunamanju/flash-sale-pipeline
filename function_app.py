import json
import logging
import azure.functions as func

app = func.FunctionApp(http_auth_level=func.AuthLevel.ANONYMOUS)

# Simulated database (upgradeable to Azure Cosmos DB with _etag concurrency)
INVENTORY = {"iphone-16": 2}
PROCESSED_KEYS = set()
ORDER_STATUS = {}  # Tracks final status per idempotencyKey

# 1. INTAKE API (The Gatekeeper)
@app.route(route="buy", methods=["POST"])
@app.queue_output(arg_name="msg", queue_name="orders-queue", connection="AzureWebJobsStorage")
def buy_item(req: func.HttpRequest, msg: func.Out[str]) -> func.HttpResponse:
    try:
        data = req.get_json()
        user_id = data.get("userId")
        product_id = data.get("productId")
        idem_key = data.get("idempotencyKey")

        if not all([user_id, product_id, idem_key]):
            return func.HttpResponse("Missing userId, productId, or idempotencyKey", status_code=400)

        ORDER_STATUS.setdefault(idem_key, "QUEUED")
        msg.set(json.dumps(data))
        return func.HttpResponse(
            json.dumps({"status": "Accepted", "idempotencyKey": idem_key, "message": "Order queued!"}),
            status_code=202,
            mimetype="application/json"
        )
    except Exception as e:
        return func.HttpResponse(f"Invalid request: {str(e)}", status_code=400)

# 2. ORDER WORKER (The Processor)
@app.queue_trigger(arg_name="msg", queue_name="orders-queue", connection="AzureWebJobsStorage")
def process_order(msg: func.QueueMessage):
    order = json.loads(msg.get_body().decode("utf-8"))
    user_id = order["userId"]
    product_id = order["productId"]
    idem_key = order["idempotencyKey"]

    if idem_key in PROCESSED_KEYS:
        logging.warning(f"[DUPLICATE BLOCKED] Key {idem_key} for {user_id} already processed!")
        return

    if INVENTORY.get(product_id, 0) <= 0:
        logging.error(f"[OUT OF STOCK] Order failed for {user_id} ({product_id} sold out)")
        PROCESSED_KEYS.add(idem_key)
        ORDER_STATUS[idem_key] = "OUT_OF_STOCK"
        return

    INVENTORY[product_id] -= 1
    PROCESSED_KEYS.add(idem_key)
    ORDER_STATUS[idem_key] = "CONFIRMED"
    logging.info(f"[SUCCESS] Order confirmed for {user_id}! Remaining stock: {INVENTORY[product_id]}")

# 3. STATUS API (Check Order Result)
@app.route(route="status/{idem_key}", methods=["GET"])
def check_status(req: func.HttpRequest) -> func.HttpResponse:
    idem_key = req.route_params.get("idem_key")
    status = ORDER_STATUS.get(idem_key, "NOT_FOUND")
    return func.HttpResponse(
        json.dumps({"idempotencyKey": idem_key, "status": status}),
        status_code=200,
        mimetype="application/json"
    )
