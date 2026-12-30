"""Run the real local API on the supplied Northwind sample and print a safe summary."""

import json
from pathlib import Path
import sys
from fastapi.testclient import TestClient

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from app.main import app
from app.services.storage import LocalStore


def main() -> int:
    contract = next((item for item in LocalStore().list_contracts().items if item.is_sample), None)
    if contract is None:
        print("Northwind sample contract was not found.")
        return 1

    response = TestClient(app).post(
        "/api/analyses",
        json={"contract_id": str(contract.id), "playbook_id": "zycus_standard"},
    )
    if response.status_code >= 400:
        print(json.dumps({"status_code": response.status_code, "detail": response.json().get("detail")}, indent=2))
        return 1

    analysis = response.json()
    summary = {
        "analysis_id": analysis["id"],
        "contract_name": analysis["contract_name"],
        "status": analysis["status"],
        "providers": [
            {"agent": agent["agent"], "available": agent["available"], "model": agent.get("model"), "finding_count": len(agent["findings"])}
            for agent in analysis["agents"]
        ],
        "findings": [
            {
                "rule_id": finding["rule_id"],
                "title": finding["title"],
                "severity": finding["severity"],
                "evidence": [item["text"] for item in finding["evidence"]],
                "explanation": finding["deviation"],
                "redline": finding["redline"],
                "consensus": finding["consensus"],
                "confidence": finding["confidence"],
                "flags": finding["flags"],
            }
            for finding in analysis["findings"]
        ],
        "warnings": analysis["warnings"],
    }
    print(json.dumps(summary, indent=2, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
