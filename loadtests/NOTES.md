## Before Report
[2026-11-08 22:17:48,661] deq/INFO/locust.main: Shutting down (exit code 1)
Type     Name                   # reqs      # fails |    Avg     Min     Max    Med |   req/s  failures/s
--------|---------------------|-------|-------------|-------|-------|-------|-------|--------|-----------
GET      GET /doctor               152     0(0.00%) |    571      17    4087    210 |    1.75        0.00
GET      GET /doctor/{id}/slots      89   11(12.36%) |    467      10    3541    230 |    1.03        0.13
POST     POST /appointment          35   22(62.86%) |    570      17    2717     95 |    0.40        0.25
POST     POST /appointment/{id}/payment      13     0(0.00%) |     26      17      39     26 |    0.15        0.00
POST     POST /auth/login           10     0(0.00%) |    430     391     468    420 |    0.12        0.00
POST     POST /patient              33     0(0.00%) |   2862    1266    6370   2600 |    0.38        0.00
--------|---------------------|-------|-------------|-------|-------|-------|-------|--------|-----------
         Aggregated                332    33(9.94%) |    745      10    6370    320 |    3.83        0.38

Response time percentiles (approximated)
Type     Name                           50%    66%    75%    80%    90%    95%    98%    99%  99.9% 99.99%   100% # reqs
--------|-------------------------|--------|------|------|------|------|------|------|------|------|------|------|------
GET      GET /doctor                    230    740    930   1100   1600   2100   2500   2900   4100   4100   4100    152
GET      GET /doctor/{id}/slots         230    430    660    760   1300   1700   3100   3500   3500   3500   3500     89
POST     POST /appointment               95    590   1100   1300   1900   2100   2700   2700   2700   2700   2700     35
POST     POST /appointment/{id}/payment       26     29     33     34     34     39     39     39     39     39     39     13
POST     POST /auth/login               430    450    450    470    470    470    470    470    470    470    470     10
POST     POST /patient                 2600   2900   3300   3900   5900   6200   6400   6400   6400   6400   6400     33
--------|-------------------------|--------|------|------|------|------|------|------|------|------|------|------|------
         Aggregated                     320    740   1100   1400   2000   2700   4100   5900   6400   6400   6400    332

## After Report
2026-11-09T07:14:16Z
[2026-11-09 12:44:16,207] deq/INFO/locust.main: Shutting down (exit code 1)
Type     Name                 # reqs      # fails |    Avg     Min     Max    Med |   req/s  failures/s
--------|-------------------|-------|-------------|-------|-------|-------|-------|--------|-----------
GET      GET /doctor             124     0(0.00%) |     86      10     551     28 |    1.18        0.00
GET      GET /doctor/{id}/slots      77   12(15.58%) |     73       5     507     17 |    0.73        0.11
POST     POST /appointment        26   21(80.77%) |    151      16     840     33 |    0.25        0.20
POST     POST /appointment/{id}/payment       5     0(0.00%) |     52      12     108     21 |    0.05        0.00
POST     POST /auth/login          5     0(0.00%) |    256     241     267    250 |    0.05        0.00
POST     POST /patient            19     0(0.00%) |   1251    1052    1364   1300 |    0.18        0.00
--------|-------------------|-------|-------------|-------|-------|-------|-------|--------|-----------
         Aggregated              256   33(12.89%) |    178       5    1364     28 |    2.44        0.31

Response time percentiles (approximated)
Type     Name                         50%    66%    75%    80%    90%    95%    98%    99%  99.9% 99.99%   100% # reqs
--------|-----------------------|--------|------|------|------|------|------|------|------|------|------|------|------
GET      GET /doctor                   28     30     33     44    360    470    500    540    550    550    550    124
GET      GET /doctor/{id}/slots        17     18     27     35    340    350    370    510    510    510    510     77
POST     POST /appointment             34     37     39     43    700    720    840    840    840    840    840     26
POST     POST /appointment/{id}/payment       21    100    100    110    110    110    110    110    110    110    110      5
POST     POST /auth/login             250    270    270    270    270    270    270    270    270    270    270      5
POST     POST /patient               1300   1300   1300   1300   1400   1400   1400   1400   1400   1400   1400     19
--------|-----------------------|--------|------|------|------|------|------|------|------|------|------|------|------
         Aggregated                    28     33    130    270    510   1200   1300   1300   1400   1400   1400    256




### Performance Optimization Create Patient API

During Locust load testing, I identified slow response times in the `POST /patient` endpoint of my Hospital Management System.

After analyzing PostgreSQL query execution plans, I observed sequential scans during duplicate patient validation and address queries involving `country_id`.

To optimize database access, I added indexes to the relevant patient lookup column and the address table's `country_id` column.

After optimization, the average response time decreased from **2,862 ms to 1,251 ms**, representing a **56.3% reduction**. The P95 response time also improved from **6,200 ms to 1,400 ms**, a **77.4% reduction**.

The endpoint maintained a **0% failure rate** in both tests.

These results indicate a significant observed performance improvement. Further testing under identical load conditions is recommended to validate the improvement consistently.

# Performance Optimization Notes — Create Appointment API

### 1. Performance Issue

During load testing, I observed performance issues in the Create Appointment API.

I analyzed the database queries using PostgreSQL `EXPLAIN ANALYZE` and identified opportunities to optimize the doctor availability and appointment slot validation queries.

**Issues identified:**
- The API checks doctor availability before creating an appointment.
- Doctor availability queries filter records using `doctor_id` and `day`.
- Appointment slot validation checks existing appointments using `doctor_id`, `appointment_date`, `appointment_time`, and `status`.
- Appointment date filtering also required optimization.

### 2. Optimization Applied

To improve database query performance, I implemented the following indexes:

- **Composite Index on Doctor Availability:** Added a composite index on (`doctor_id`, `day`) to optimize doctor availability lookups.
- **Unique Composite Index on Appointments:** Added a unique composite index involving (`doctor_id`, `appointment_date`, `appointment_time`, `status`) to support appointment slot validation and enforce uniqueness for the indexed column combination.
- **Index on Appointment Date:** Added a separate index on `appointment_date` to improve date-based appointment queries.

### 3. Before vs. After Performance Results

| Metric | Before | After |
|---|---|---|
| Average response time | 570 ms | 151 ms |
| Median response time | 95 ms | 33 ms |
| P95 response time | 2,100 ms | 720 ms |
| Maximum response time | 2,717 ms | 840 ms |
| Total requests | 35 | 26 |

### 4. Measured Improvement

- **Average response time reduced by 73.5%**, from 570 ms to 151 ms.
- **Median response time reduced by 65.3%**, from 95 ms to 33 ms.
- **P95 response time reduced by 65.7%**, from 2,100 ms to 720 ms.
- **Maximum response time reduced by 69.1%**, from 2,717 ms to 840 ms.

### 5. Conclusion

After implementing composite and date-based indexes, the Create Appointment API showed lower response times during Locust testing.

The average response time decreased from **570 ms to 151 ms**, representing a **73.5% reduction**.

The indexing changes were intended to optimize doctor availability checks, appointment slot lookups, and appointment date filtering.