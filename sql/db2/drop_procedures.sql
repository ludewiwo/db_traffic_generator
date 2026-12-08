-- DB2 Drop Procedures and Functions Script
-- Run this script to remove all stored procedures and functions before recreating them

-- Drop procedures
DROP PROCEDURE update_salary_by_percent;
DROP PROCEDURE update_department_batch;
DROP PROCEDURE get_employee_stats;
DROP PROCEDURE archive_inactive_employees;

-- Drop functions
DROP FUNCTION calculate_bonus;
DROP FUNCTION get_dept_count;
DROP FUNCTION get_avg_salary_by_status;
DROP FUNCTION is_eligible_for_promotion;
DROP FUNCTION get_salary_rank;
DROP FUNCTION calculate_total_compensation;

-- Made with Bob
