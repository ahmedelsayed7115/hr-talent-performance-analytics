-- ============================================================================
-- Enterprise HR Attrition & Flight-Risk Analytics | SQL Verification Query
-- Count employees who left the company (Attrition = 'Yes') grouped by
-- Department, sorted by attrition count in descending order.
-- ============================================================================

SELECT
    Department,
    COUNT(*) AS AttritionCount
FROM HR_Employee_Attrition
WHERE Attrition = 'Yes'
GROUP BY Department
ORDER BY AttritionCount DESC;
