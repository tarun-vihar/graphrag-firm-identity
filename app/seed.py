from fastapi.testclient import TestClient

from .main import app


def main() -> None:
    client = TestClient(app)
    for text in [
        "Northwind Holdings owns Northwind Analytics. Northwind Analytics acquired Delta Systems.",
        "Northwind Analytics was formerly called Northwind Data. Northwind Holdings is registered in US-CA.",
    ]:
        response = client.post("/v1/ingestion/jobs", json={"document_id": text[:12], "source_uri": "synthetic://fixture", "text": text, "publisher": "synthetic"})
        response.raise_for_status()
    print(client.post("/v1/query", json={"question": "What is the ownership path for Northwind Analytics?"}).json())


if __name__ == "__main__":
    main()
