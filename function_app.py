import json
import logging
import azure.functions as func

app = func.FunctionApp(http_auth_level=func.AuthLevel.ANONYMOUS)

# Simulated in-memory database (2 phones in stock!)
INVENTORY = {"iphone-16": 2}
PROCESSED_KEYS = set()
CONFIRMED_ORDERS = []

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

        msg.set(json.dumps(data))
        return func.HttpResponse(
            json.dumps({"status": "Accepted", "message": "Order queued for processing!"}),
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

    # Step A: Idempotency Check (Stops double-charging)
    if idem_key in PROCESSED_KEYS:
        logging.warning(f"[DUPLICATE BLOCKED] Key {idem_key} for {user_id} already processed!")
        return

    # Step B: Inventory Check (Stops overselling)
    if INVENTORY.get(product_id, 0) <= 0:
        logging.error(f"[OUT OF STOCK] Order failed for {user_id} ({product_id} sold out)")
        PROCESSED_KEYS.add(idem_key)
        return

    # Step C: Deduct stock & confirm order
    INVENTORY[product_id] -= 1
    PROCESSED_KEYS.add(idem_key)
    CONFIRMED_ORDERS.append(order)
    logging.info(f"[SUCCESS] Order confirmed for {user_id}! Remaining stock: {INVENTORY[product_id]}")
