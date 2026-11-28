from django.db.migrations.loader import MigrationLoader
from django.test import SimpleTestCase, override_settings


class MigrationDependencyTest(SimpleTestCase):
    @override_settings(
        MIGRATION_MODULES={
            "contenttypes": None,
            # These also reference specific contenttypes migrations,
            # so they must be disabled to isolate auditlog's migrations.
            "auth": None,
            "custom_logentry_app": None,
        }
    )
    def test_graph_builds_with_contenttypes_migrations_disabled(self):
        """Regression test for #519."""
        loader = MigrationLoader(None, ignore_no_migrations=True)
        self.assertIn(("auditlog", "0001_initial"), loader.graph.nodes)
