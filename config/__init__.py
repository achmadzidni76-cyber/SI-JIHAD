import os

# Load PyMySQL & MariaDB 10.4 compatibility patches only when DATABASE_URL is not used
# (i.e. local XAMPP MySQL or external MySQL without DATABASE_URL)
if not os.environ.get('DATABASE_URL'):
    try:
        import pymysql

        pymysql.version_info = (2, 2, 8, "final", 0)
        pymysql.install_as_MySQLdb()

        _db_host = os.environ.get('DB_HOST', '127.0.0.1')
        if _db_host in ('127.0.0.1', 'localhost') and not os.environ.get('VERCEL'):
            from django.db.backends.mysql.base import DatabaseWrapper
            from django.db.backends.mysql.features import DatabaseFeatures

            DatabaseWrapper.check_database_version_supported = lambda self: None
            DatabaseFeatures.can_return_columns_from_insert = property(lambda self: False)
            DatabaseFeatures.can_return_rows_from_bulk_insert = property(lambda self: False)
    except Exception:
        pass
