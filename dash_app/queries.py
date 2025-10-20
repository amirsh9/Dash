"""Central repository for AdventureWorks analytical SQL queries."""

OVERVIEW_METRICS = """
WITH bounds AS (
    SELECT DATEFROMPARTS(YEAR(MAX(OrderDate)), MONTH(MAX(OrderDate)), 1) AS MaxMonth
    FROM Sales.SalesOrderHeader
),
monthly AS (
    SELECT
        DATEFROMPARTS(YEAR(soh.OrderDate), MONTH(soh.OrderDate), 1) AS OrderMonth,
        SUM(soh.TotalDue) AS Revenue,
        SUM(soh.SubTotal) AS Subtotal,
        SUM(soh.Freight) AS Freight,
        COUNT(DISTINCT soh.SalesOrderID) AS Orders
    FROM Sales.SalesOrderHeader AS soh
    WHERE soh.OnlineOrderFlag IN (0, 1)
    GROUP BY DATEFROMPARTS(YEAR(soh.OrderDate), MONTH(soh.OrderDate), 1)
)
SELECT
    OrderMonth,
    Revenue,
    Subtotal,
    Freight,
    Orders
FROM monthly
CROSS JOIN bounds
WHERE OrderMonth >= DATEADD(MONTH, -36, bounds.MaxMonth)
ORDER BY OrderMonth;
"""

TERRITORY_REVENUE = """
WITH bounds AS (
    SELECT DATEFROMPARTS(YEAR(MAX(OrderDate)), MONTH(MAX(OrderDate)), 1) AS MaxMonth
    FROM Sales.SalesOrderHeader
)
SELECT
    st.Name AS Territory,
    DATEFROMPARTS(YEAR(soh.OrderDate), MONTH(soh.OrderDate), 1) AS OrderMonth,
    SUM(soh.TotalDue) AS Revenue
FROM Sales.SalesOrderHeader AS soh
JOIN Sales.SalesTerritory AS st
    ON soh.TerritoryID = st.TerritoryID
CROSS JOIN bounds
WHERE soh.OrderDate >= DATEADD(YEAR, -3, bounds.MaxMonth)
GROUP BY st.Name, DATEFROMPARTS(YEAR(soh.OrderDate), MONTH(soh.OrderDate), 1)
ORDER BY OrderMonth ASC, Revenue DESC;
"""

TOP_PRODUCTS = """
WITH bounds AS (
    SELECT DATEFROMPARTS(YEAR(MAX(OrderDate)), MONTH(MAX(OrderDate)), 1) AS MaxMonth
    FROM Sales.SalesOrderHeader
)
SELECT
    DATEFROMPARTS(YEAR(soh.OrderDate), MONTH(soh.OrderDate), 1) AS OrderMonth,
    p.ProductID,
    p.Name AS ProductName,
    SUM(sod.LineTotal) AS Revenue,
    SUM(sod.OrderQty) AS Quantity
FROM Sales.SalesOrderDetail AS sod
JOIN Production.Product AS p
    ON sod.ProductID = p.ProductID
JOIN Sales.SalesOrderHeader AS soh
    ON sod.SalesOrderID = soh.SalesOrderID
CROSS JOIN bounds
WHERE soh.OrderDate >= DATEADD(YEAR, -3, bounds.MaxMonth)
GROUP BY DATEFROMPARTS(YEAR(soh.OrderDate), MONTH(soh.OrderDate), 1), p.ProductID, p.Name
ORDER BY OrderMonth ASC, Revenue DESC;
"""

SALES_BY_CATEGORY = """
WITH bounds AS (
    SELECT DATEFROMPARTS(YEAR(MAX(OrderDate)), MONTH(MAX(OrderDate)), 1) AS MaxMonth
    FROM Sales.SalesOrderHeader
)
SELECT
    DATEFROMPARTS(YEAR(soh.OrderDate), MONTH(soh.OrderDate), 1) AS OrderMonth,
    pc.Name AS Category,
    SUM(sod.LineTotal) AS Revenue
FROM Sales.SalesOrderHeader AS soh
JOIN Sales.SalesOrderDetail AS sod
    ON soh.SalesOrderID = sod.SalesOrderID
JOIN Production.Product AS p
    ON sod.ProductID = p.ProductID
JOIN Production.ProductSubcategory AS psc
    ON p.ProductSubcategoryID = psc.ProductSubcategoryID
JOIN Production.ProductCategory AS pc
    ON psc.ProductCategoryID = pc.ProductCategoryID
CROSS JOIN bounds
WHERE soh.OrderDate >= DATEADD(MONTH, -24, bounds.MaxMonth)
GROUP BY
    DATEFROMPARTS(YEAR(soh.OrderDate), MONTH(soh.OrderDate), 1),
    pc.Name
ORDER BY OrderMonth ASC, Revenue DESC;
"""

SALESPERSON_PERFORMANCE = """
WITH bounds AS (
    SELECT DATEFROMPARTS(YEAR(MAX(OrderDate)), MONTH(MAX(OrderDate)), 1) AS MaxMonth
    FROM Sales.SalesOrderHeader
)
SELECT
    DATEFROMPARTS(YEAR(soh.OrderDate), MONTH(soh.OrderDate), 1) AS OrderMonth,
    p.FirstName + ' ' + p.LastName AS SalesPerson,
    SUM(soh.TotalDue) AS Revenue,
    SUM(soh.SubTotal) AS Subtotal,
    SUM(soh.Freight) AS Freight,
    COUNT(DISTINCT soh.SalesOrderID) AS Orders
FROM Sales.SalesOrderHeader AS soh
JOIN Sales.SalesPerson AS sp
    ON soh.SalesPersonID = sp.BusinessEntityID
JOIN Person.Person AS p
    ON sp.BusinessEntityID = p.BusinessEntityID
CROSS JOIN bounds
WHERE soh.OrderDate >= DATEADD(YEAR, -2, bounds.MaxMonth)
GROUP BY DATEFROMPARTS(YEAR(soh.OrderDate), MONTH(soh.OrderDate), 1), p.FirstName, p.LastName
HAVING SUM(soh.TotalDue) > 0
ORDER BY OrderMonth ASC, Revenue DESC;
"""

CUSTOMER_COHORTS = """
WITH bounds AS (
    SELECT DATEFROMPARTS(YEAR(MAX(OrderDate)), MONTH(MAX(OrderDate)), 1) AS MaxMonth
    FROM Sales.SalesOrderHeader
),
customer_orders AS (
    SELECT
        soh.CustomerID,
        soh.SalesOrderID,
        soh.TotalDue,
        DATEFROMPARTS(YEAR(soh.OrderDate), MONTH(soh.OrderDate), 1) AS OrderMonth,
        DATEFROMPARTS(
            YEAR(MIN(soh.OrderDate) OVER (PARTITION BY soh.CustomerID)),
            MONTH(MIN(soh.OrderDate) OVER (PARTITION BY soh.CustomerID)),
            1
        ) AS FirstOrderMonth
    FROM Sales.SalesOrderHeader AS soh
)
SELECT
    OrderMonth,
    SUM(CASE WHEN FirstOrderMonth = OrderMonth THEN 1 ELSE 0 END) AS NewCustomers,
    SUM(CASE WHEN FirstOrderMonth < OrderMonth THEN 1 ELSE 0 END) AS ReturningCustomers,
    SUM(TotalDue) AS Revenue
FROM customer_orders
CROSS JOIN bounds
WHERE OrderMonth >= DATEADD(MONTH, -36, bounds.MaxMonth)
GROUP BY OrderMonth
ORDER BY OrderMonth;
"""

TOP_CUSTOMERS = """
WITH bounds AS (
    SELECT DATEFROMPARTS(YEAR(MAX(OrderDate)), MONTH(MAX(OrderDate)), 1) AS MaxMonth
    FROM Sales.SalesOrderHeader
)
SELECT
    DATEFROMPARTS(YEAR(soh.OrderDate), MONTH(soh.OrderDate), 1) AS OrderMonth,
    c.CustomerID,
    COALESCE(p.FirstName + ' ' + p.LastName, 'N/A') AS CustomerName,
    SUM(soh.TotalDue) AS Revenue,
    COUNT(DISTINCT soh.SalesOrderID) AS Orders,
    MAX(soh.OrderDate) AS LastOrderDate
FROM Sales.SalesOrderHeader AS soh
JOIN Sales.Customer AS c
    ON soh.CustomerID = c.CustomerID
LEFT JOIN Person.Person AS p
    ON c.PersonID = p.BusinessEntityID
CROSS JOIN bounds
WHERE soh.OrderDate >= DATEADD(YEAR, -3, bounds.MaxMonth)
GROUP BY DATEFROMPARTS(YEAR(soh.OrderDate), MONTH(soh.OrderDate), 1), c.CustomerID, p.FirstName, p.LastName
ORDER BY OrderMonth ASC, Revenue DESC;
"""

INVENTORY_STATUS = """
SELECT
    pc.Name AS Category,
    pl.Name AS Location,
    SUM(pi.Quantity) AS QuantityOnHand,
    SUM(CASE WHEN pi.Quantity < p.SafetyStockLevel THEN 1 ELSE 0 END) AS BelowSafetyCount
FROM Production.ProductInventory AS pi
JOIN Production.Product AS p
    ON pi.ProductID = p.ProductID
LEFT JOIN Production.ProductSubcategory AS psc
    ON p.ProductSubcategoryID = psc.ProductSubcategoryID
LEFT JOIN Production.ProductCategory AS pc
    ON psc.ProductCategoryID = pc.ProductCategoryID
JOIN Production.Location AS pl
    ON pi.LocationID = pl.LocationID
GROUP BY pc.Name, pl.Name
ORDER BY Category, Location;
"""

SAFETY_STOCK_ALERTS = """
SELECT
    p.ProductID,
    p.Name AS ProductName,
    pc.Name AS Category,
    pi.Shelf,
    pi.Bin,
    pi.Quantity,
    p.SafetyStockLevel,
    p.ReorderPoint
FROM Production.ProductInventory AS pi
JOIN Production.Product AS p
    ON pi.ProductID = p.ProductID
LEFT JOIN Production.ProductSubcategory AS psc
    ON p.ProductSubcategoryID = psc.ProductSubcategoryID
LEFT JOIN Production.ProductCategory AS pc
    ON psc.ProductCategoryID = pc.ProductCategoryID
WHERE pi.Quantity < p.SafetyStockLevel
ORDER BY p.SafetyStockLevel - pi.Quantity DESC;
"""

PURCHASE_ORDER_LEAD_TIME = """
WITH bounds AS (
    SELECT DATEFROMPARTS(YEAR(MAX(OrderDate)), MONTH(MAX(OrderDate)), 1) AS MaxMonth
    FROM Purchasing.PurchaseOrderHeader
)
SELECT
    DATEFROMPARTS(YEAR(poh.OrderDate), MONTH(poh.OrderDate), 1) AS OrderMonth,
    v.Name AS VendorName,
    AVG(DATEDIFF(DAY, poh.OrderDate, poh.ShipDate)) AS AvgLeadTimeDays,
    COUNT(*) AS OrdersCount,
    SUM(poh.TotalDue) AS TotalSpend
FROM Purchasing.PurchaseOrderHeader AS poh
JOIN Purchasing.Vendor AS v
    ON poh.VendorID = v.BusinessEntityID
CROSS JOIN bounds
WHERE poh.ShipDate IS NOT NULL
    AND poh.OrderDate >= DATEADD(YEAR, -2, bounds.MaxMonth)
    AND poh.OrderDate <= bounds.MaxMonth
GROUP BY DATEFROMPARTS(YEAR(poh.OrderDate), MONTH(poh.OrderDate), 1), v.Name
HAVING COUNT(*) >= 5
ORDER BY OrderMonth ASC, AvgLeadTimeDays ASC, TotalSpend DESC;
"""
