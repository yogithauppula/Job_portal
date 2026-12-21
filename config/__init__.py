"""
Project package initializer.

Configures PyMySQL to act as a drop-in replacement for MySQLdb so Django's
MySQL backend works cleanly on Windows and Python 3.14 without C build tools.
"""
import pymysql

# Satisfy Django's mysqlclient version check (>= 2.2.1)
pymysql.version_info = (2, 2, 7, "final", 0)
pymysql.install_as_MySQLdb()
