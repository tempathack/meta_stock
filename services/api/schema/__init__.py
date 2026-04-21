"""GraphQL schema package.

Exports the top-level :data:`schema` — an ``strawberry.Schema`` with Query +
Subscription roots. No mutations: the API is read-only by design.
"""

from __future__ import annotations

import strawberry

from services.api.schema.query import Query
from services.api.schema.subscription import Subscription

schema = strawberry.Schema(query=Query, subscription=Subscription)
