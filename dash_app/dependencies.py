"""Shared dependency instances for the Dash application."""

from __future__ import annotations

from .data_access import DataGateway


# Single shared gateway instance reused by all pages/callbacks.
data_gateway = DataGateway(cache_ttl_seconds=900)
