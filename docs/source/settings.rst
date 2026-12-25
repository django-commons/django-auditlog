Settings and commands
=====================

Models
------

AUDITLOG_INCLUDE_ALL_MODELS
***************************

You can use this setting to register all your models:

.. code-block:: python

    AUDITLOG_INCLUDE_ALL_MODELS=True

Django's ``sessions.Session`` is excluded by default because its primary key is the session key.
Including it explicitly in ``AUDITLOG_INCLUDE_TRACKING_MODELS`` logs session keys in plain text.

.. warning::

    This setting also registers models from third-party apps.
    ``AUDITLOG_MASK_TRACKING_FIELDS`` doesn't mask the primary key stored in
    ``object_pk`` or the string representation stored in ``object_repr``.
    If either contains credentials, exclude the model using ``AUDITLOG_EXCLUDE_TRACKING_MODELS``.

.. versionadded:: 2.1.0

.. versionchanged:: 3.4.3
    ``sessions.Session`` is now excluded from automatic registration.

AUDITLOG_INCLUDE_TRACKING_MODELS
********************************

You can use this setting to configure your models registration and other behaviours.
It must be a list or tuple. Each item in this setting can be a:

* ``str``: To register a model.
* ``dict``: To register a model and define its logging behaviour. e.g. include_fields, exclude_fields.

.. code-block:: python

    AUDITLOG_INCLUDE_TRACKING_MODELS = (
        "<appname>.<model1>",
        {
            "model": "<appname>.<model2>",
            "include_fields": ["field1", "field2"],
            "exclude_fields": ["field3", "field4"],
            "mapping_fields": {
                "field1": "FIELD",
            },
            "mask_fields": ["field5", "field6"],
            "m2m_fields": ["field7", "field8"],
            "serialize_data": True,
            "serialize_auditlog_fields_only": False,
            "serialize_kwargs": {"fields": ["foo", "bar", "biz", "baz"]},
        },
        "<appname>.<model3>",
    )

.. versionadded:: 2.1.0

AUDITLOG_EXCLUDE_TRACKING_MODELS
********************************

Use this setting to exclude apps or models from automatic registration when
``AUDITLOG_INCLUDE_ALL_MODELS`` is ``True``.
For example, exclude Django REST framework's ``authtoken.Token``
model, which uses the API token as its primary key.
Models registered explicitly, through ``AUDITLOG_INCLUDE_TRACKING_MODELS`` or
``auditlog.register()``, are still tracked.

.. code-block:: python

    AUDITLOG_EXCLUDE_TRACKING_MODELS = (
        "<app_name>",
        "<app_name>.<model>"
    )

.. versionadded:: 2.1.0

AUDITLOG_USE_BASE_MANAGER
*************************

This configuration variable determines whether to use `base managers
<https://docs.djangoproject.com/en/dev/topics/db/managers/#base-managers>`_ for
tracked models instead of their default managers.

This setting can be useful for applications where the default manager behaviour
hides some objects from the majority of ORM queries:

.. code-block:: python

    class SecretManager(models.Manager):
        def get_queryset(self):
            return super().get_queryset().filter(is_secret=False)


    @auditlog.register()
    class SwappedManagerModel(models.Model):
        is_secret = models.BooleanField(default=False)
        name = models.CharField(max_length=255)

        objects = SecretManager()

In this example, when ``AUDITLOG_USE_BASE_MANAGER`` is set to `True`, objects
with the `is_secret` field set will be made visible to Auditlog. Otherwise you
may see inaccurate data in log entries, recording changes to a seemingly
"non-existent" object with empty fields.

.. versionadded:: 3.4.0

AUDITLOG_DISABLE_ON_RAW_SAVE
****************************

Disables logging during raw save. (I.e. for instance using loaddata)

.. note::

    M2M operations will still be logged, since they're never considered `raw`. To disable them
    you must remove their setting or use the `disable_auditlog` context manager.

.. versionadded:: 2.2.0

Fields
------

AUDITLOG_EXCLUDE_TRACKING_FIELDS
********************************

You can use this setting to exclude named fields from ALL models.
This is useful when lots of models share similar fields like
```created``` and ```modified``` and you want those excluded from
logging.
It will be considered when ``AUDITLOG_INCLUDE_ALL_MODELS`` is `True`.

.. code-block:: python

    AUDITLOG_EXCLUDE_TRACKING_FIELDS = (
        "created",
        "modified"
    )

.. versionadded:: 3.0.0

AUDITLOG_MASK_TRACKING_FIELDS
*****************************

You can use this setting to mask specific field values in all tracked models
while still logging changes. This is useful when models contain sensitive fields
like `password`, `api_key`, or `secret_token` that should not be logged
in plain text but need to be auditable.

When a masked field changes, its value will be replaced with a masked
representation (e.g., `****`) in the audit log instead of storing the actual value.

This setting will be applied only when ``AUDITLOG_INCLUDE_ALL_MODELS`` is `True`.

.. code-block:: python

    AUDITLOG_MASK_TRACKING_FIELDS = (
    "password",
    "api_key",
    "secret_token"
    )

.. versionadded:: 3.1.0

Request context
---------------

AUDITLOG_DISABLE_REMOTE_ADDR
****************************

When using "AuditlogMiddleware",
the IP address is logged by default, you can use this setting
to exclude the IP address from logging.
It will be considered when ``AUDITLOG_DISABLE_REMOTE_ADDR`` is `True`.

.. code-block:: python

    AUDITLOG_DISABLE_REMOTE_ADDR = True

.. versionadded:: 3.0.0

AUDITLOG_CID_HEADER
*******************

The request header containing the Correlation ID value to use in all log entries created as a result of the request.
The value can of in the format `HTTP_MY_HEADER` or `my-header`.

.. versionadded:: 3.0.0

AUDITLOG_CID_GETTER
*******************

The function to use to retrieve the Correlation ID. The value can be a callable or a string import path.

If the value is `None`, the default getter will be used.

.. versionadded:: 3.0.0

Storage and display
-------------------

AUDITLOG_STORE_JSON_CHANGES
***************************

This configuration variable defines whether to store changes as JSON.

This means that primitives such as booleans, integers, etc. will be represented using their JSON equivalents.  For example, instead of storing
`None` as a string, it will be stored as a JSON `null` in the `changes` field.  Same goes for other primitives.

.. versionadded:: 3.2.0

AUDITLOG_USE_FK_STRING_REPRESENTATION
*************************************

Determines how changes to foreign key fields are recorded in log entries.

When `True`, changes to foreign key fields are stored using the string representation of related objects.
When `False` (default), the primary key of the related objects is stored instead.

Before version 2.2.0, foreign key changes were stored using the string representation of the related objects.
Starting from version 2.2.0, the default behavior was updated to store the primary key of the related objects instead.

Before:

.. code-block:: json

    { "foreign_key_field": ["foo", "bar"] }


After:

.. code-block:: json

    { "foreign_key_field": [1, 2] }

You can use this option to enable the legacy behavior.

.. warning::

    This reintroduces a known issue https://github.com/django-commons/django-auditlog/issues/421
    Commission Error: Causes unnecessary LogEntries even though no update occurrs because the string representation in memory changed
    Omission Error: More common problem, a related object is updated to another object with the same string representation, no update is logged

    Beware of these problem when enabling this setting.

.. versionadded:: 3.4.0

AUDITLOG_CHANGE_DISPLAY_TRUNCATE_LENGTH
***************************************

This configuration variable defines the truncation behavior for strings in `changes_display_dict`, with a default value of `140` characters.

0: The entire string is truncated, resulting in an empty output.
Positive values (e.g., 5): Truncates the string, keeping only the specified number of characters followed by an ellipsis (...) after the limit.
Negative values: No truncation occurs, and the full string is displayed.

.. versionadded:: 3.1.0

Management commands
-------------------

.. versionadded:: 0.4.0

Auditlog provides the ``auditlogflush`` management command to clear all log entries from the database.

By default, the command asks for confirmation. It is possible to run the command with the ``-y`` or ``--yes`` flag to skip
confirmation and immediately delete all entries.

You may also specify a date using the ``-b`` or ``--before-date`` option in ISO 8601 format (YYYY-mm-dd) to delete all
log entries prior to a given date. This may be used to implement time based retention windows.

.. versionadded:: 2.1.0

.. warning::

    Using the ``auditlogflush`` command deletes log entries permanently and irreversibly from the database.
