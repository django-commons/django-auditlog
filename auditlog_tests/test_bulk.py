from django.contrib.auth import get_user_model
from django.db.models import F
from django.test import TestCase
from test_app.models import (
    RelatedModel,
    SimpleMaskedModel,
    SimpleModel,
    SwappedManagerModel,
)

from auditlog import get_logentry_model
from auditlog.bulk import bulk_update_with_log, update_with_log
from auditlog.context import disable_auditlog, set_actor
from auditlog.registry import auditlog

LogEntry = get_logentry_model()


def update_entries(model=SimpleModel):
    return LogEntry.objects.get_for_model(model).filter(action=LogEntry.Action.UPDATE)


class UpdateWithLogTest(TestCase):
    def setUp(self):
        self.a = SimpleModel.objects.create(text="a", integer=1)
        self.b = SimpleModel.objects.create(text="b", integer=2)
        self.c = SimpleModel.objects.create(text="c", integer=3)

    def test_plain_update_is_not_logged(self):
        SimpleModel.objects.filter(integer__lte=2).update(boolean=True)
        self.assertFalse(update_entries().exists())

    def test_logs_one_entry_per_changed_row(self):
        count = update_with_log(
            SimpleModel.objects.filter(integer__lte=2), boolean=True
        )

        self.assertEqual(count, 2)
        entries = update_entries()
        self.assertEqual(
            sorted(entries.values_list("object_id", flat=True)),
            sorted([self.a.pk, self.b.pk]),
        )
        for entry in entries:
            self.assertEqual(entry.changes_dict, {"boolean": ["False", "True"]})
            self.assertEqual(
                entry.object_repr, SimpleModel.objects.get(pk=entry.object_id).text
            )
        self.assertEqual(SimpleModel.objects.filter(boolean=True).count(), 2)

    def test_filter_on_changed_field(self):
        update_with_log(SimpleModel.objects.filter(text="a"), text="z")

        entry = update_entries().get()
        self.assertEqual(entry.object_id, self.a.pk)
        self.assertEqual(entry.changes_dict, {"text": ["a", "z"]})

    def test_expression_is_logged_with_stored_value(self):
        update_with_log(
            SimpleModel.objects.filter(pk=self.c.pk), integer=F("integer") + 10
        )

        self.assertEqual(update_entries().get().changes_dict, {"integer": ["3", "13"]})

    def test_unchanged_rows_get_no_entry(self):
        update_with_log(SimpleModel.objects.all(), text="b")

        self.assertEqual(
            sorted(update_entries().values_list("object_id", flat=True)),
            sorted([self.a.pk, self.c.pk]),
        )

    def test_actor_from_context(self):
        user = get_user_model().objects.create(
            username="bulk", email="bulk@example.com"
        )
        with set_actor(user):
            update_with_log(SimpleModel.objects.filter(pk=self.a.pk), boolean=True)

        entry = update_entries().get()
        self.assertEqual(entry.actor, user)
        self.assertEqual(entry.actor_email, user.email)

    def test_disabled(self):
        with disable_auditlog():
            count = update_with_log(SimpleModel.objects.all(), boolean=True)

        self.assertEqual(count, 3)
        self.assertFalse(update_entries().exists())

    def test_unregistered_model(self):
        auditlog.unregister(SimpleModel)
        try:
            count = update_with_log(SimpleModel.objects.all(), boolean=True)
        finally:
            auditlog.register(SimpleModel)

        self.assertEqual(count, 3)
        self.assertFalse(update_entries().exists())

    def test_masked_field(self):
        obj = SimpleMaskedModel.objects.create(address="Sensitive data", text="t")
        update_with_log(
            SimpleMaskedModel.objects.filter(pk=obj.pk), address="New sensitive"
        )

        entry = update_entries(SimpleMaskedModel).get()
        self.assertEqual(
            entry.changes_dict["address"], ["*******ve data", "******nsitive"]
        )

    def test_foreign_key(self):
        obj = RelatedModel.objects.create(related=self.a, one_to_one=self.a)
        update_with_log(RelatedModel.objects.filter(related=self.a), related=self.b)

        entry = update_entries(RelatedModel).get()
        self.assertEqual(entry.object_id, obj.pk)
        self.assertEqual(
            entry.changes_dict, {"related": [str(self.a.pk), str(self.b.pk)]}
        )

    def test_row_hidden_by_default_manager(self):
        obj = SwappedManagerModel.objects.create(name="visible")
        update_with_log(SwappedManagerModel.objects.filter(pk=obj.pk), is_secret=True)

        entry = update_entries(SwappedManagerModel).get()
        self.assertEqual(entry.changes_dict, {"is_secret": ["False", "True"]})

    def test_query_count(self):
        # Read, update, read again, then one insert per changed row.
        # The two extra queries are the savepoint inside the test transaction.
        LogEntry.objects.get_for_model(SimpleModel)  # warm the content type cache
        with self.assertNumQueries(5 + 3):
            update_with_log(SimpleModel.objects.all(), boolean=True)


class BulkUpdateWithLogTest(TestCase):
    def setUp(self):
        self.a = SimpleModel.objects.create(text="a", integer=1)
        self.b = SimpleModel.objects.create(text="b", integer=2)

    def test_plain_bulk_update_is_not_logged(self):
        self.a.text = "x"
        SimpleModel.objects.bulk_update([self.a], ["text"])
        self.assertFalse(update_entries().exists())

    def test_logs_one_entry_per_changed_object(self):
        self.a.text = "x"
        self.b.text = "y"
        self.b.integer = 20

        count = bulk_update_with_log([self.a, self.b], ["text"])

        self.assertEqual(count, 2)
        self.assertEqual(
            update_entries().get(object_id=self.a.pk).changes_dict, {"text": ["a", "x"]}
        )
        # Only the listed fields are written, so integer is not logged.
        self.assertEqual(
            update_entries().get(object_id=self.b.pk).changes_dict, {"text": ["b", "y"]}
        )

    def test_unchanged_object_gets_no_entry(self):
        self.a.text = "x"

        bulk_update_with_log([self.a, self.b], ["text"])

        self.assertEqual(
            list(update_entries().values_list("object_id", flat=True)), [self.a.pk]
        )

    def test_empty(self):
        self.assertEqual(bulk_update_with_log([], ["text"]), 0)

    def test_disabled(self):
        self.a.text = "x"
        with disable_auditlog():
            bulk_update_with_log([self.a], ["text"])

        self.assertEqual(SimpleModel.objects.get(pk=self.a.pk).text, "x")
        self.assertFalse(update_entries().exists())
