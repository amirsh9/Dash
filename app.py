"""Entry point for the AdventureWorks executive dashboard."""

from __future__ import annotations

from dash_app import create_app


app = create_app()


if __name__ == "__main__":
    app.run_server(host="0.0.0.0", port=8050, debug=True)
