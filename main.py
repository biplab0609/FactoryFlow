"""Native mobile/desktop entrypoint for the Kivy FactoryFlow app."""

from factoryflow.app import FactoryFlowApp

if __name__ == "__main__":
    # Keep startup tiny here; all application wiring lives in FactoryFlowApp.
    FactoryFlowApp().run()
