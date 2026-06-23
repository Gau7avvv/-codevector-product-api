from fastapi import FastAPI

app = FastAPI(title="CodeVector Product API")


@app.get("/health")
def health():
    return {"status": "ok"}