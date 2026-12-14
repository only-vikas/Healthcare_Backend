"""Custom Django test runner handling Neon PgBouncer pooled connection teardown."""

from django.conf import settings
from django.db import OperationalError
from django.test.runner import DiscoverRunner


class NeonTestRunner(DiscoverRunner):
    """Ensure PostgreSQL test databases behind PgBouncer (-pooler) tear down cleanly."""

    def teardown_databases(self, old_config, **kwargs):
        targets = [
            (conn, old_name, conn.settings_dict["NAME"])
            for conn, old_name, destroy in old_config
            if destroy and conn.vendor == "postgresql"
        ]
        try:
            super().teardown_databases(old_config, **kwargs)
        except OperationalError as exc:
            if "is being accessed by other users" not in str(exc):
                raise
            for conn, old_name, test_db_name in targets:
                conn.close()
                conn.close_pool()
                with conn.creation._nodb_cursor() as cursor:
                    cursor.execute(
                        f"DROP DATABASE IF EXISTS {conn.ops.quote_name(test_db_name)} WITH (FORCE)"
                    )
                if old_name is not None:
                    settings.DATABASES[conn.alias]["NAME"] = old_name
                    conn.settings_dict["NAME"] = old_name
