#!/usr/bin/env bash
set -e

echo "========================================"
echo "  CMPE273 Week 7 — Service Discovery Demo"
echo "========================================"

echo ""
echo "▶ Building and starting all services..."
docker compose up --build -d

echo ""
echo "▶ Waiting for client to finish discovery + calls (15s)..."
sleep 15

echo ""
echo "========================================"
echo "  Registry Contents"
echo "========================================"
curl -s http://localhost:8000/services | python3 -m json.tool

echo ""
echo "========================================"
echo "  Client Output (discovery + random calls)"
echo "========================================"
docker compose logs client

echo ""
echo "========================================"
echo "  TRY THIS: Kill one instance and re-run"
echo "========================================"
echo "  docker compose stop product-svc-2"
echo "  sleep 35   # wait for TTL expiry"
echo "  docker compose run --rm client"
echo ""
echo "  All traffic will route to product-svc-1 only."
echo ""
echo "▶ To stop everything:  docker compose down"
