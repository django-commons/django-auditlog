Settings and commands
=====================

Add these settings to your Django settings file. They're all optional.

Models
------

.. confval:: AUDITLOG_INCLUDE_TRACKING_MODELS
   :type: ``list`` or ``tuple``
   :default: ``()``

   Registers models without calling ``register()``. Each item is a model name, an app label, or a
   dictionary with options:

   .. code-block:: python

       AUDITLOG_INCLUDE_TRACKING_MODELS = [
           "shop.Order",
           "billing",
           {
               "model": "auth.User",
               "exclude_fields": ["password", "last_login"],
               "m2m_fields": ["groups"],
           },
       ]

   An app label, such as ``billing``, registers every model in that app. A dictionary needs a ``model``
   key and accepts any option of :py:meth:`~auditlog.registry.AuditlogModelRegistry.register`.

   If you misspell a model in a dictionary, Django fails to start. If you misspell a string, Auditlog
   ignores it.

.. confval:: AUDITLOG_INCLUDE_ALL_MODELS
   :type: ``bool``
   :default: ``False``

   Registers every model in the project, along with its many-to-many fields.

   .. warning::

       This includes models from Django and third-party packages, such as ``auth.User``. Exclude
       sensitive fields, such as ``password``, with :confval:`AUDITLOG_EXCLUDE_TRACKING_FIELDS`.

       Auditlog stores the primary key and ``str()`` of each object as they are, even if you mask or
       exclude fields. If either one is a secret, exclude the model with
       :confval:`AUDITLOG_EXCLUDE_TRACKING_MODELS`. Django REST framework's ``authtoken`` app is one
       example: its primary keys are the API tokens.

   This setting skips unmanaged models, Auditlog's own log entries, ``admin.LogEntry``, and
   ``sessions.Session``. You can still add a session model by naming it in
   :confval:`AUDITLOG_INCLUDE_TRACKING_MODELS`, but its session keys are then stored in plain text.

   Set the options for a single model in :confval:`AUDITLOG_INCLUDE_TRACKING_MODELS`.

   .. versionchanged:: 3.4.3
      ``sessions.Session`` is no longer included. If you used this setting with an older version, session
      keys can still be in your log. The `security advisory
      <https://github.com/django-commons/django-auditlog/security/advisories/GHSA-g57g-p93w-qp9f>`_ shows
      how to delete them.

.. confval:: AUDITLOG_EXCLUDE_TRACKING_MODELS
   :type: ``list`` or ``tuple``
   :default: ``()``

   App labels or model names to leave out when :confval:`AUDITLOG_INCLUDE_ALL_MODELS` is ``True``:

   .. code-block:: python

       AUDITLOG_INCLUDE_ALL_MODELS = True
       AUDITLOG_EXCLUDE_TRACKING_MODELS = ["contenttypes", "authtoken"]

   Names that don't match a model are ignored. If you use this setting without
   ``AUDITLOG_INCLUDE_ALL_MODELS``, Django fails to start with a ``ValueError``.

   Models you list in :confval:`AUDITLOG_INCLUDE_TRACKING_MODELS` or register in code are still
   logged.

.. confval:: AUDITLOG_USE_BASE_MANAGER
   :type: ``bool``
   :default: ``False``

   Set to ``True`` if the default manager of a registered model hides some objects, as with soft
   deletion. Otherwise, when you save a hidden object, Auditlog can't find its old values and logs every
   field as new.

   With ``True``, Auditlog reads the old values through the model's `base manager
   <https://docs.djangoproject.com/en/stable/topics/db/managers/#base-managers>`_, which normally
   returns every object.

   .. versionadded:: 3.4.0

.. confval:: AUDITLOG_DISABLE_ON_RAW_SAVE
   :type: ``bool``
   :default: ``False``

   Set to ``True`` to stop logging while ``loaddata`` imports fixtures.

   Whether many-to-many changes in a fixture are skipped too depends on your Django version. To skip
   everything, run the import inside :ref:`disable_auditlog <pause-logging>`.

Fields
------

Ignore or mask a field in every model at once. To choose fields for one model, see
:ref:`choose-fields`.

.. confval:: AUDITLOG_EXCLUDE_TRACKING_FIELDS
   :type: ``list`` or ``tuple``
   :default: ``()``

   Field names to ignore in every model:

   .. code-block:: python

       AUDITLOG_INCLUDE_ALL_MODELS = True
       AUDITLOG_EXCLUDE_TRACKING_FIELDS = ["password", "last_login"]

   This setting requires :confval:`AUDITLOG_INCLUDE_ALL_MODELS`. Without it, Django fails to start with a
   ``ValueError``.

   .. versionadded:: 3.0.0

.. confval:: AUDITLOG_MASK_TRACKING_FIELDS
   :type: ``list`` or ``tuple``
   :default: ``()``

   Field names to mask in every model:

   .. code-block:: python

       AUDITLOG_INCLUDE_ALL_MODELS = True
       AUDITLOG_MASK_TRACKING_FIELDS = ["phone_number", "tax_id"]

   Masking hides only the first half of a value. For passwords, keys, and tokens, use
   :confval:`AUDITLOG_EXCLUDE_TRACKING_FIELDS` instead. See :ref:`sensitive-values`.

   This setting requires :confval:`AUDITLOG_INCLUDE_ALL_MODELS`. Without it, Django fails to start with a
   ``ValueError``.

   .. versionadded:: 3.1.0

.. confval:: AUDITLOG_MASK_CALLABLE
   :type: ``str`` or ``None``
   :default: ``None``

   The import path of a function that masks values, such as ``"shop.masking.last_four"``. It takes a
   string and returns the masked string. A model's own ``mask_callable`` takes priority. With
   ``None``, Auditlog replaces the first half of the value with asterisks.

   If the path is wrong, you don't get an error until Auditlog first masks a value. See
   :ref:`mask-callable` for an example.

   .. versionadded:: 3.2.0

Request context
---------------

.. confval:: AUDITLOG_DISABLE_REMOTE_ADDR
   :type: ``bool``
   :default: ``False``

   Set to ``True`` to stop the middleware from storing IP addresses. ``remote_addr`` is then ``None``.
   See :ref:`remote-address`.

   .. versionadded:: 3.0.0

.. confval:: AUDITLOG_CID_HEADER
   :type: ``str`` or ``None``
   :default: ``"x-correlation-id"``

   The request header to read the correlation ID from. You can write it as ``x-request-id`` or as
   ``HTTP_X_REQUEST_ID``. With ``None``, no header is read. See :ref:`correlation-id`.

   .. versionadded:: 3.0.0

.. confval:: AUDITLOG_CID_GETTER
   :type: ``str``, callable, or ``None``
   :default: ``None``

   A function that returns the correlation ID, or its import path. It takes no arguments. If you set
   it, Auditlog ignores :confval:`AUDITLOG_CID_HEADER`.

   If the path is wrong, you don't get an error until Auditlog writes the first entry.

   .. versionadded:: 3.0.0

Log entries
-----------

.. confval:: AUDITLOG_LOGENTRY_MODEL
   :type: ``str``
   :default: ``"auditlog.LogEntry"``

   The model that stores log entries, as ``"app_label.ModelName"``. It must extend ``AbstractLogEntry``.
   Existing entries aren't moved when you change this, so read :ref:`logentry-model` first.

   .. versionadded:: 3.4.0

.. confval:: AUDITLOG_STORE_JSON_CHANGES
   :type: ``bool``
   :default: ``False``

   Stores numbers, booleans, and ``None`` as JSON values instead of strings. For example, this is how
   the ID of a new order is stored:

   .. list-table::
      :header-rows: 1

      * - ``False``
        - ``True``
      * - ``{'id': ['None', '3']}``
        - ``{'id': [None, 3]}``

   Dates and ``Decimal`` values are stored as strings either way. Existing entries don't change.

   With ``True``, ``changes_str`` raises ``TypeError`` or ``ValueError`` for values that aren't strings, such
   as the ``None`` in a create. Use :ref:`changes_display_dict <display-values>` instead.

   .. versionadded:: 3.2.0

.. confval:: AUDITLOG_USE_FK_STRING_REPRESENTATION
   :type: ``bool``
   :default: ``False``

   Stores the ``str()`` of a related object instead of its primary key: ``['Ada', 'Grace']`` instead
   of ``['1', '2']``. Existing entries don't change.

   .. warning::

       With this setting, Auditlog compares the text, not the key. If you switch an order between two
       customers who are both named "Ada", nothing is logged. If a customer's name changes in memory,
       the order may be logged even though it didn't change.

       To show names without this risk, leave the setting off and read
       :ref:`changes_display_dict <display-values>`.

   .. versionadded:: 3.4.0

.. confval:: AUDITLOG_CHANGE_DISPLAY_TRUNCATE_LENGTH
   :type: ``int``
   :default: ``140``

   The number of characters after which :ref:`changes_display_dict <display-values>` cuts off a value
   and adds ``...``. Use ``-1`` for no limit, or ``0`` to hide the text. Labels of choices are never cut
   off. The stored value doesn't change.

   .. versionadded:: 3.1.0

Upgrade from version 2
----------------------

Use these two settings while you convert entries in a :doc:`two-step upgrade <upgrade>`. Remove them
afterwards.

.. confval:: AUDITLOG_TWO_STEP_MIGRATION
   :type: ``bool``
   :default: ``False``

   Set to ``True`` to make ``migrate`` skip the conversion of existing entries, so you can convert
   them later with :ref:`auditlogmigratejson <auditlogmigratejson>`.

   .. versionadded:: 3.0.0

.. confval:: AUDITLOG_USE_TEXT_CHANGES_IF_JSON_IS_NOT_PRESENT
   :type: ``bool``
   :default: ``False``

   Set to ``True`` to make ``changes_dict`` read the old text of entries you haven't converted yet.
   Without it, ``changes_dict`` is empty for those entries.

   .. versionadded:: 3.0.0

Management commands
-------------------

Run these commands with ``manage.py``. ``auditlogflush`` deletes old entries, and ``auditlogmigratejson``
converts entries from version 2.

.. _auditlogflush:

auditlogflush: delete entries
*****************************

.. warning::

    This command permanently deletes log entries. Without ``--before-date``, it deletes all of them.

Delete old entries with ``--before-date``. This removes everything logged before January 1, 2026:

.. code-block:: console

    $ python manage.py auditlogflush --before-date 2026-01-01
    This action will clear all log entries before 2026-01-01 from the database.
    Are you sure you want to continue? [y/N]: y
    Deleted 1204 objects.

Entries from January 1 itself are kept. The day starts at midnight in your project's ``TIME_ZONE``. On
MySQL, load the `time zone tables
<https://docs.djangoproject.com/en/stable/ref/databases/#time-zone-definitions>`_ first. Without them, the
command can finish without deleting anything.

To always keep the last year of history, run the command on a schedule and calculate the date each time.
``--yes`` skips the question. For example, on Linux:

.. code-block:: console

    python manage.py auditlogflush --yes --before-date "$(date -d '1 year ago' +%F)"

In a crontab, write ``\%F`` instead of ``%F``.

.. list-table::
   :header-rows: 1
   :widths: 35 65

   * - Option
     - Effect
   * - ``-b``, ``--before-date DATE``
     - Only delete entries from before this date, written as ``YYYY-MM-DD``.
   * - ``-y``, ``--yes``
     - Don't ask for confirmation.
   * - ``-t``, ``--truncate``
     - Empty the whole table with ``TRUNCATE``, which is faster for large tables. It doesn't work on
       SQLite or together with ``--before-date``. *Added in version 3.1.0.*

.. _auditlogmigratejson:

auditlogmigratejson: convert entries
************************************

Convert entries from version 2 to the JSON format of version 3. You only need this command in a
:doc:`two-step upgrade <upgrade>`. It skips entries that are already converted, so you can run it more
than once.

.. list-table::
   :header-rows: 1
   :widths: 35 65

   * - Option
     - Effect
   * - ``--check``
     - Show how many entries are left, without converting them.
   * - ``-b``, ``--batch-size NUMBER``
     - Entries to convert at a time. The default is ``500``. Use ``0`` to convert all of them in one
       batch.
   * - ``-d``, ``--database ENGINE``
     - Convert with a single SQL statement instead of batches. Only ``postgres`` works, and only if every
       entry contains valid JSON. The command also accepts ``mysql`` and ``oracle``, but stops with an
       error. On those databases, leave this option out.

.. versionadded:: 3.0.0
