"""
Opt-in helpers that log ``QuerySet.update()`` and ``bulk_update()``.

Django runs both as plain SQL without model signals, so Auditlog never sees them. These
helpers run the same operation and then write one ``UPDATE`` log entry per changed row, the
same entry a ``save()`` would have written.
"""

from django.conf import settings
from django.db import router, transaction

from auditlog import get_logentry_model
from auditlog.context import auditlog_disabled
from auditlog.receivers import _create_log_entry
from auditlog.registry import auditlog


def update_with_log(queryset, **kwargs):
    """
    Run ``queryset.update(**kwargs)`` and log one ``UPDATE`` entry for every row it changed.

    The rows are read before and after the update, inside one transaction, so expressions
    such as ``F("count") + 1`` are logged with their real values. Rows whose values did not
    change get no entry. Models not registered with auditlog are updated without logging.

    :param queryset: The rows to update.
    :param kwargs: The field values, exactly as passed to ``QuerySet.update()``.
    :return: The number of rows matched, as returned by ``QuerySet.update()``.
    """
    if not _should_log(queryset.model):
        return queryset.update(**kwargs)

    # Read from the database the update writes to, not a read replica.
    using = queryset._db or router.db_for_write(queryset.model)
    queryset = queryset.using(using)
    with transaction.atomic(using=using):
        old = {obj.pk: obj for obj in queryset}
        count = queryset.update(**kwargs)
        _log_changes(queryset.model, using, old, kwargs.keys())
    return count


def bulk_update_with_log(objs, fields, batch_size=None):
    """
    Run ``Model.objects.bulk_update(objs, fields)`` and log one ``UPDATE`` entry for every
    object it changed.

    :param objs: Model instances of one model, already saved, with the new values set.
    :param fields: The field names to update, exactly as passed to ``bulk_update()``.
    :param batch_size: Passed on to ``bulk_update()``.
    :return: The number of rows matched, as returned by ``bulk_update()``.
    """
    objs = list(objs)
    if not objs:
        return 0
    model = objs[0]._meta.model
    using = router.db_for_write(model, instance=objs[0])
    manager = model._default_manager.db_manager(using)
    if not _should_log(model):
        return manager.bulk_update(objs, fields, batch_size=batch_size)

    with transaction.atomic(using=using):
        old = model._base_manager.using(using).in_bulk([obj.pk for obj in objs])
        count = manager.bulk_update(objs, fields, batch_size=batch_size)
        _log_changes(model, using, old, fields)
    return count


def _should_log(model):
    return not auditlog_disabled.get() and auditlog.contains(model)


def _log_changes(model, using, old, fields):
    # Read the rows again so the log holds what the database stored. The base manager
    # still finds rows that the update moved out of the default manager's filter.
    new = model._base_manager.using(using).in_bulk(list(old))
    for pk, instance in new.items():
        _create_log_entry(
            action=get_logentry_model().Action.UPDATE,
            instance=instance,
            sender=model,
            diff_old=old[pk],
            diff_new=instance,
            fields_to_check=list(fields),
            use_json_for_changes=settings.AUDITLOG_STORE_JSON_CHANGES,
        )
