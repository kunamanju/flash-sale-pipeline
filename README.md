Serverless E-Commerce Flash-Sale Pipeline

A fault-tolerant, event-driven checkout backend built with Python, Microsoft Azure Functions, and Azure Queue Storage. Designed to handle high-concurrency flash-sale traffic bursts without database crashes, duplicate charges, or inventory overselling.

System Architecture

Show Code
Download diagram SVG

Key Engineering Highlights

• Queue-Based Load Leveling: Decouples incoming HTTP checkout requests (POST /api/buy) from order processing using Azure Queue Storage, immediately returning 202 Accepted so traffic spikes never overwhelm backend storage.
• Idempotency Protection: Tracks unique idempotencyKey values per checkout attempt to block duplicate retries caused by network lag—preventing double-charging.
• Zero Overselling: Enforces strict inventory checks inside the asynchronous queue worker so limited-edition stock is never oversold under concurrent load.
• End-to-End Status Tracking: Exposes GET /api/status/{idempotencyKey} allowing clients to poll asynchronous order outcomes (QUEUED, CONFIRMED, or OUT_OF_STOCK).

Load Testing Benchmarks (Locust)

Tested locally against Azurite Queue Emulator simulating 100 concurrent buyers (including duplicate retry storms):

Metric	Result
Concurrent Users
	100 (Spawn rate: 20 users/sec)
Total Requests Processed
	620+ requests
Throughput
	~29.1 RPS
Failure Rate
	0.00% (0 dropped orders)
Duplicate & Oversell Leaks
	0

Load Testing Benchmarks (Locust)Export to Sheets

Tech Stack

• Language: Python 3.11+
• Serverless Compute: Azure Functions (Python V2 Programming Model)
• Message Broker: Azure Queue Storage / Azurite Local Emulator
• Load Testing: Locust

Local Setup & Quickstart


1. Prerequisites

• Python 3.10+ & Azure Functions Core Tools v4
• VS Code with Azure Functions and Azurite extensions

2. Install Dependencies

bash
pip install azure-functions azure-storage-queue locust
Use code with caution.

3. Start Local Emulator & Function Host

1. Start Azurite in VS Code (Ctrl + Shift + P → Azurite: Start).
2. Start the Azure Functions runtime:bash
func start
Use code with caution.

4. Test Endpoints

Place an Order (POST /api/buy):
bash
curl -X POST http://localhost:7071/api/buy \
  -H "Content-Type: application/json" \
  -d '{"userId":"user_1","productId":"iphone-16","idempotencyKey":"key_101"}'
Use code with caution.
Check Order Status (GET /api/status/{idempotencyKey}):
bash
curl http://localhost:7071/api/status/key_101
Use code with caution.

5. Run Load Test

bash
py -m locust -f locustfile.py --host=http://localhost:7071
Use code with caution.
Open http://localhost:8089 to launch simulated traffic spikes.