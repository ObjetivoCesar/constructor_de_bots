"""Transacciones PostgreSQL con alcance RLS fijado por configuración del servidor."""

from contextlib import contextmanager
from dataclasses import dataclass
from typing import Iterator
from uuid import UUID

import psycopg
from psycopg import Connection
from psycopg.rows import dict_row


class ScopeResolutionError(RuntimeError):
    """La empresa o el producto configurado no existe o no está activo."""


@dataclass(frozen=True)
class TrustedScope:
    company_id: UUID
    product_id: UUID
    input_connection_id: UUID


@contextmanager
def scoped_transaction(
    database_url: str,
    company_code: str,
    product_code: str,
    input_connection_id: UUID,
) -> Iterator[tuple[Connection, TrustedScope]]:
    """BEGIN + set_config(..., is_local=true) + resolución de producto + COMMIT.

    set_config(..., true) es el equivalente parametrizado y seguro de SET LOCAL.
    Si cualquier operación falla, la transacción completa revierte.
    """

    with psycopg.connect(
        database_url,
        connect_timeout=5,
        row_factory=dict_row,
    ) as connection:
        with connection.transaction():
            company = connection.execute(
                """
                SELECT id
                FROM company
                WHERE code = %s AND status = 'active' AND deleted_at IS NULL
                """,
                (company_code,),
            ).fetchone()
            if company is None:
                raise ScopeResolutionError(
                    f"Empresa local activa no encontrada: {company_code}"
                )

            connection.execute(
                "SELECT set_config('app.company_id', %s, true)",
                (str(company["id"]),),
            )

            product = connection.execute(
                """
                SELECT id
                FROM product_instance
                WHERE company_id = %s
                  AND code = %s
                  AND status = 'active'
                  AND deleted_at IS NULL
                """,
                (company["id"], product_code),
            ).fetchone()
            if product is None:
                raise ScopeResolutionError(
                    f"Producto local activo no encontrado: {product_code}"
                )

            connection.execute(
                "SELECT set_config('app.product_id', %s, true)",
                (str(product["id"]),),
            )

            yield connection, TrustedScope(
                company_id=company["id"],
                product_id=product["id"],
                input_connection_id=input_connection_id,
            )