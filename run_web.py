"""Convenient development launcher for the FactoryFlow web app."""
import uvicorn

if __name__ == "__main__":
    # Reload is enabled for UI iteration; use a production ASGI server config
    # instead when deploying beyond the local demo environment.
    uvicorn.run("web.app:app", host="127.0.0.1", port=8000, reload=True)
