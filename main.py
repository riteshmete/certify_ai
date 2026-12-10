from fastapi import FastAPI

app = FastAPI()


@app.get("/")
def home():
    return {"message": "Certify is running"}


@app.get("/hello/{name}")
def hello(name: str, times: int = 1):
    return {"greeting": f"Hello {name}! " * times}