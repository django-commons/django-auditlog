Settings and commands
=====================

Models
------

.. confval:: AUDITLOG_INCLUDE_TRACKING_MODELS
   :type: ``list`` or ``tuple``
   :default: ``()``

   Registers models without calling ``register()``. Each item is a model name, an app label, or a
   dictionary with options:

   .. code-block:: python

       AUDITLOG_INCLUDE_TRACKING_MODELS = [
           # Only the Order model in the shop app
           "shop.Order",
           # Every model in the billing app
           "billing",
           # A model with options
           {
               "model": "auth.User",
               "exclude_fields": ["password", "last_login"],
               "m2m_fields": ["groups"],
           },
       ]

   A dictionary accepts any option of :py:meth:`~auditlog.registry.AuditlogModelRegistry.register`.

   .. versionadded:: 2.1.0

.. confval:: AUDITLOG_INCLUDE_ALL_MODELS
   :type: ``bool``
   :default: ``False``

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

.. confval:: AUDITLOG_EXCLUDE_TRACKING_MODELS
   :type: ``list`` or ``tuple``
   :default: ``()``

   Use this setting to exclude apps or models from automatic registration when
   ``AUDITLOG_INCLUDE_ALL_MODELS`` is ``True``.
   For example, exclude Django REST framework's ``authtoken`` app,
   whose ``Token`` model uses the API token as its primary key.
   Models registered explicitly, through ``AUDITLOG_INCLUDE_TRACKING_MODELS`` or
   ``auditlog.register()``, are still tracked.

   .. code-block:: python

       AUDITLOG_EXCLUDE_TRACKING_MODELS = (
           "<app_name>",
           "<app_name>.<model>"
       )

   .. versionadded:: 2.1.0

.. confval:: AUDITLOG_USE_BASE_MANAGER
   :type: ``bool``
   :default: ``False``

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

   In this example, when ``AUDITLOG_USE_BASE_MANAGER`` is set to ``True``, objects
   with the ``is_secret`` field set will be made visible to Auditlog. Otherwise you
   may see inaccurate data in log entries, recording changes to a seemingly
   "non-existent" object with empty fields.

   .. versionadded:: 3.4.0

.. confval:: AUDITLOG_DISABLE_ON_RAW_SAVE
   :type: ``bool``
   :default: ``False``

   Disables logging during raw save. (I.e. for instance using loaddata)

   .. note::

       Before Django 6.1, M2M operations will still be logged, since they're never considered ``raw``. To disable them
       you must remove their setting or use the ``disable_auditlog`` context manager.

   .. versionadded:: 2.2.0

Fields
------

.. confval:: AUDITLOG_EXCLUDE_TRACKING_FIELDS
   :type: ``list`` or ``tuple``
   :default: ``()``

   You can use this setting to exclude named fields from ALL models.
   This is useful when lots of models share similar fields like
   ``created`` and ``modified`` and you want those excluded from
   logging.
   It will be considered when ``AUDITLOG_INCLUDE_ALL_MODELS`` is ``True``.

   .. code-block:: python

       AUDITLOG_EXCLUDE_TRACKING_FIELDS = (
           "created",
           "modified"
       )

   .. versionadded:: 3.0.0

.. confval:: AUDITLOG_MASK_TRACKING_FIELDS
   :type: ``list`` or ``tuple``
   :default: ``()``

   You can use this setting to mask specific field values in all tracked models
   while still logging changes. This is useful when models contain sensitive fields
   like ``password``, ``api_key``, or ``secret_token`` that should not be logged
   in plain text but need to be auditable.

   When a masked field changes, the first half of its value will be replaced with
   asterisks (e.g., ``****5678``) in the audit log instead of storing the actual value.

   This setting will be applied only when ``AUDITLOG_INCLUDE_ALL_MODELS`` is ``True``.

   .. code-block:: python

       AUDITLOG_MASK_TRACKING_FIELDS = (
       "password",
       "api_key",
       "secret_token"
       )

   .. versionadded:: 3.1.0

.. confval:: AUDITLOG_MASK_CALLABLE
   :type: ``str`` or ``None``
   :default: ``None``

   The default masking function to use when a model-specific ``mask_callable`` is not provided.
   See :ref:`mask-callable`.

   .. versionadded:: 3.2.0

Request context
---------------

.. confval:: AUDITLOG_DISABLE_REMOTE_ADDR
   :type: ``bool``
   :default: ``False``

   When using "AuditlogMiddleware",
   the IP address is logged by default, you can use this setting
   to exclude the IP address from logging.
   It will be considered when ``AUDITLOG_DISABLE_REMOTE_ADDR`` is ``True``.

   .. code-block:: python

       AUDITLOG_DISABLE_REMOTE_ADDR = True

   .. versionadded:: 3.0.0

.. confval:: AUDITLOG_CID_HEADER
   :type: ``str`` or ``None``
   :default: ``"x-correlation-id"``

   The request header containing the Correlation ID value to use in all log entries created as a result of the request.
   The value can be in the format ``HTTP_MY_HEADER`` or ``my-header``.

   .. versionadded:: 3.0.0

.. confval:: AUDITLOG_CID_GETTER
   :type: ``str``, callable, or ``None``
   :default: ``None``

   The function to use to retrieve the Correlation ID. The value can be a callable or a string import path.

   If the value is ``None``, the default getter will be used.

   .. versionadded:: 3.0.0

Log entries
-----------

.. confval:: AUDITLOG_LOGENTRY_MODEL
   :type: ``str``
   :default: ``"auditlog.LogEntry"``

   A custom model to use instead of the default ``LogEntry`` model. See :ref:`logentry-model`.

   .. versionadded:: 3.4.0

.. confval:: AUDITLOG_STORE_JSON_CHANGES
   :type: ``bool``
   :default: ``False``

   This configuration variable defines whether to store changes as JSON.

   This means that primitives such as booleans, integers, etc. will be represented using their JSON equivalents.  For example, instead of storing
   ``None`` as a string, it will be stored as a JSON ``null`` in the ``changes`` field.  Same goes for other primitives.

   .. versionadded:: 3.2.0

.. confval:: AUDITLOG_USE_FK_STRING_REPRESENTATION
   :type: ``bool``
   :default: ``False``

   Determines how changes to foreign key fields are recorded in log entries.

   When ``True``, changes to foreign key fields are stored using the string representation of related objects.
   When ``False`` (default), the primary key of the related objects is stored instead.

   Before version 2.2.0, foreign key changes were stored using the string representation of the related objects.
   Starting from version 2.2.0, the default behavior was updated to store the primary key of the related objects instead.

   Before:

   .. code-block:: json

       { "foreign_key_field": ["foo", "bar"] }


   After:

   .. code-block:: json

       { "foreign_key_field": ["1", "2"] }

   You can use this option to enable the legacy behavior.

   .. warning::

       This reintroduces a known issue https://github.com/django-commons/django-auditlog/issues/421

       - Commission Error: Causes unnecessary LogEntries even though no update occurs because the string representation in memory changed
       - Omission Error: More common problem, a related object is updated to another object with the same string representation, no update is logged

       Beware of these problems when enabling this setting.

   .. versionadded:: 3.4.0

.. confval:: AUDITLOG_CHANGE_DISPLAY_TRUNCATE_LENGTH
   :type: ``int``
   :default: ``140``

   This configuration variable defines the truncation behavior for strings in ``changes_display_dict``, with a default value of ``140`` characters.

   - 0: The entire string is truncated, resulting in an empty output.
   - Positive values (e.g., 5): Truncates the string, keeping only the specified number of characters followed by an ellipsis (...) after the limit.
   - Negative values: No truncation occurs, and the full string is displayed.

   .. versionadded:: 3.1.0

Admin
-----

.. confval:: AUDITLOG_ADMIN_SEARCH_FIELDS
   :type: ``list``, ``tuple``, or ``None``
   :default: ``None``

   The fields searched by the log entry admin. With ``None``, the admin searches ``timestamp``, ``object_repr``,
   ``changes`` and the actor's first name, last name and username. These are ``LIKE '%...%'`` lookups that can't use
   an index, so on a large log entry table every search scans the whole table.

   Set this to a list of fields to search only those, or to an empty list to remove the search box:

   .. code-block:: python

       AUDITLOG_ADMIN_SEARCH_FIELDS = ["object_repr", "=object_pk"]

       # or disable search completely
       AUDITLOG_ADMIN_SEARCH_FIELDS = []

   The values use Django's ``search_fields`` syntax, so prefixes such as ``=`` (exact match) and ``^`` (starts with)
   work.

   .. versionadded:: 3.5.0

Upgrade from version 2
----------------------

.. confval:: AUDITLOG_TWO_STEP_MIGRATION
   :type: ``bool``
   :default: ``False``

   Skips the conversion of existing records during ``migrate``. See :doc:`upgrade`.

   .. versionadded:: 3.0.0

.. confval:: AUDITLOG_USE_TEXT_CHANGES_IF_JSON_IS_NOT_PRESENT
   :type: ``bool``
   :default: ``False``

   Reads the old text of records that aren't converted to JSON yet. See :doc:`upgrade`.

   .. versionadded:: 3.0.0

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
