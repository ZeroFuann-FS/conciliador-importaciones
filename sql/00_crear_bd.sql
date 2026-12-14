IF DB_ID('conciliador') IS NULL
    CREATE DATABASE conciliador;
GO

USE conciliador;
GO

-- Confirma: muestra las bases que hay en el servidor
SELECT name, create_date
FROM sys.databases
ORDER BY create_date;
GO
