Think About It: What's the practical difference between ASGI and WSGI, and why does that matter for how many requests FastAPI can serve at once?

**WSGI (Web Server Gateway Interface)** is an interface/standard that defines how a web server communicates with a Python web application. It is primarily designed for synchronous Python web applications, where requests are generally handled using a traditional request-response model.

**ASGI (Asynchronous Server Gateway Interface)** is a newer interface/standard that defines how a web server communicates with Python applications and supports both synchronous and asynchronous applications. It also supports long-lived connections such as WebSockets. In practical terms, ASGI is especially useful for I/O-heavy applications because asynchronous code can release control while waiting for network or database operations, allowing the server to handle other requests.

**FastAPI uses ASGI**, because FastAPI is an ASGI-compatible web framework. This allows FastAPI applications to support asynchronous endpoints, WebSockets, streaming, and other modern async use cases.

**Uvicorn** is an **ASGI server**. Its job is to run and serve an ASGI application and handle communication between clients and the FastAPI application.

The overall flow in a FastAPI application is:

**Client → Uvicorn (ASGI Server) → FastAPI (ASGI Application) → Response**

In short:

* **WSGI** → Interface for traditional Python web applications.
* **ASGI** → Interface for synchronous + asynchronous Python web applications.
* **FastAPI** → ASGI-based web framework.
* **Uvicorn** → ASGI server commonly used to run FastAPI applications.

A single async worker can theoretically handle thousands of idle or waiting connections, up to the available memory limits. However, the actual throughput (the number of requests successfully processed per second) depends on how quickly downstream services, such as databases and external APIs, respond, as well as how many CPU cores and workers are available.

Think About It: If you remove the : int type hint from item_id, what changes in how FastAPI treats a request to /items/abc?

Answer: When we remove type hints, we can pass any type of value as a parameter, such as a string, special character, or abc, and Python will accept it.FastAPI will no longer validate or convert item_id as an integer.

Think About It: What happens if a client sends an extra field your Pydantic model doesn't define — is it kept, dropped, or rejected? Test it and note what you observed.
By default, Pydantic drops (ignores) extra fields that are not defined in your model.
While testing the create doctor request body, I included the extra fields degree and license_no. I observed that the endpoint currently drops these values by default. After researching a solution, I found that we can use extra='forbid' in model_config to reject unwanted extra fields, or extra='allow' if we want to capture and store them.

Think About It: Why would you ever want response_model to be a DIFFERENT model than the one used for the request
body?
for our 'Get All Doctors' endpoint, we created a separate response Pydantic model (DoctorOut). We do this to prevent exposing sensitive information—such as internal departments, personal phone numbers, and email addresses—to the public.

Using a separate response model is essential because our database entities (like user creation models) store sensitive fields such as passwords. Separating request and response models ensures this sensitive data is safely filtered out before returning responses to the client.

Think About It: Why do large FastAPI apps avoid keeping every route in one main.py? What specifically goes wrong as the app grows?
We avoid keeping all routes in a single main.py file because it severely harms code readability and maintainability. It makes code navigation difficult, increases Git merge conflicts for teams, complicates testing, and mixes different business concerns together. Instead, we use APIRouter to modularize the application by domain (like users, products, payments).

Think About It: What's the difference between PUT and PATCH in practice — if you only update one field, which should you use, and why?
PUT and PATCH are both HTTP methods used for updates, but they behave differently. PUT is used to replace an entire resource, meaning any missing fields in your request might be cleared or set to default values. PATCH, on the other hand, is used to update only specific fields of a resource.

If I need to update just a single field (like changing a user's email address), I should use PATCH because it is more efficient, targets only the modified data, and avoids unintentionally overwriting the rest of the resource.

Think About It: Why is get_db usually written as a dependency with yield instead of just returning a session directly? What would break if you used return instead?

We use yield in FastAPI's get_db() dependency because it allows us to provide a SQLAlchemy session to the endpoint and perform cleanup afterward. With return, the function ends immediately and does not automatically close the session. If sessions are not closed properly, database connections can remain occupied and eventually exhaust the connection pool. Using yield with a try/finally block ensures that the session is closed even when an exception occurs.

Think About It: What actually goes wrong in production if two requests share the same DB session at the same time?

SQLAlchemy sessions are not thread-safe, and a single session should not be shared across concurrent requests. Sharing a session can cause transaction-state conflicts, unexpected commits or rollbacks, and unpredictable errors. In FastAPI, I use a yield dependency to provide a separate session for each request and close it during cleanup. This ensures proper session lifecycle management and helps prevent connection-resource leaks

Think About It: Why do most real FastAPI projects keep separate schemas.py (Pydantic) and models.py (ORM), instead of reusing one class for both?
Decoupled Contracts: Database schema changes shouldn't break your public API, and vice versa.

Different Data Shapes: One table requires multiple payload variations (e.g., UserCreate needs a password, UserRead hides it, UserUpdate makes fields optional).

Security & Filtering: Schemas act as a strict output filter to prevent leaking sensitive database columns like password hashes.

Separation of Concerns: SQLAlchemy models manage database sessions and relationships, while Pydantic schemas focus purely on data validation and parsing.


Think About It: What's a realistic bug that happens if your PATCH endpoint doesn't handle 'field not provided' correctly?
Failing to handle omitted fields correctly in a PATCH request causes accidental data erasure by overwriting existing database values with nulls when clients send partial updates. This bug happens because missing payload fields default to None or empty values, which are then blindly saved to the database. To prevent this, you must use model_dump(exclude_unset=True) so that only fields explicitly provided by the client are updated, leaving untouched database values safe.

Think About It: Why should a password never be stored as plain text? What does hashing guarantee that encryption
does not (and vice versa)?
Storing passwords in plain text is dangerous because a database breach exposes every user account, which is why irreversible hashing combined with salting is used instead. Unlike encryption, which is two-way and can be reversed back into plain text using a secret key, hashing is a one-way mathematical process that cannot be reversed. This ensures that even if hackers compromise the database, they cannot recover the original passwords.

Think About It: If someone steals a valid access token, what can they do with it — and how does having a short expiry plus a separate refresh token limit that damage?
If a valid access token is stolen, an attacker can impersonate the user and access all protected resources because JWTs only prove identity rather than verifying who is holding them. To limit this risk, systems use short-lived access tokens that expire quickly—such as in fifteen minutes—so the window of unauthorized access remains narrow. At the same time, separate refresh tokens with longer lifespans are stored securely to silently issue new access tokens, and these refresh tokens can be instantly revoked if any suspicious activity is detected.

Think About It: Why can't a JWT simply be 'deleted' server-side the way a session cookie can? What does that force you
to do if you want a real logout?
We cannot simply delete a JWT server-side because JWTs are stateless—the server does not maintain a session record for every token and only verifies its cryptographic signature. To manage this, we keep access token lifespans short so they naturally expire quickly. If a real logout is required, the server must accept both the access and refresh tokens from the client, delete the corresponding refresh token from Redis, and extract the access token's unique identifier (jti). We then calculate the remaining time until the access token expires and store that jti in Redis as a blocklisted token with that exact time-to-live. Finally, on every incoming request, the server checks whether the token's jti exists in this Redis blocklist and rejects the request if it does.

Think About It: What's the benefit of writing a dependency as a class instead of a function? When would you actually
choose one over the other?
FastAPI dependency as a class provides powerful benefits centered around state management, configuration reusability, and encapsulation. When you implement a dependency as a class using the __call__ method, you can pass initialization parameters directly into the constructor when declaring the dependency in your route, allowing you to customize its behavior per endpoint without rewriting code. This makes class-based dependencies ideal for building reusable components like pagination handlers, advanced query filters, or role-based access checkers that require specific configuration arguments.

Think About It: What real production problem does a shared pagination dependency prevent, compared to each
developer implementing their own skip/limit logic?
Database performance crashes: Prevents expensive, high-CPU table scans caused by unoptimized deep OFFSET queries.

Data inconsistency: Stops missing records or duplicates caused by items shifting during concurrent inserts/deletes.

API fragmentation: Ensures uniform request/response contracts (limit, cursor, metadata) instead of mismatched parameters across endpoints.

Resource exhaustion (OOM/DoS): Blocks unbounded data requests and memory overload by centrally enforcing strict maximum page limits.

Think About It: If your endpoint does a slow, blocking operation, does making it async def automatically make it non-blocking? Why or why not?
async def only gives you the ability to use await. If the code inside performs a synchronous, blocking operation (like traditional file I/O, time.sleep(), or blocking database queries), it will still execute on the main thread and block the event loop, freezing other requests.

To make it truly non-blocking, you must use asynchronous libraries or offload the blocking code to a separate thread pool (e.g., using run_in_executor).

Think About It: What's a realistic case where BackgroundTasks is the wrong tool and a real task queue (Celery) is needed instead?
Heavy, long-running workloads or mission-critical tasks that must survive server crashes and restarts.

FastAPI's BackgroundTasks runs in-memory on the same server instance. If the server restarts, scales, or crashes, the task is permanently lost. Celery uses a persistent message broker to queue tasks, handle retries, and distribute loads across multiple separate worker servers.

Think About It: Why is it risky to run your tests against the same database your app uses in development?
Tests frequently wipe, truncate, or insert custom mock data. Running them against your dev database means test teardown scripts can accidentally delete or corrupt your active development data, leading to lost work, broken states, and unreliable test outcomes.

Think About It: What's the difference between a test that checks 'the endpoint returns 200' and a good test — what else
should a good test actually verify?
Risk of false confidence and missing core business logic.

An endpoint can easily return a 200 OK while containing an empty list, null, or completely incorrect data. A good test verifies:

Response payload & schema: Exact field values, data types, and structure.

Database state changes: Ensuring data was correctly created, updated, or deleted.

Business logic & edge cases: Validating calculations, filtering, pagination, and error handling.

Side effects: Checking if expected downstream actions (like emails, logs, or events) were triggered.

Think About It: When would you reach for Celery instead of FastAPI's built-in BackgroundTasks?
I would use FastAPI BackgroundTasks for lightweight tasks, such as simple logging or small operations that run after the response.

I would use Celery for heavy or time-consuming tasks, such as sending emails, processing files, or generating reports, because it supports separate workers, retries, and distributed task execution.

Think About It: What's the actual risk of caching a response and getting invalidation wrong — describe a realistic bug
this could cause for a user.
If cache invalidation is wrong, users may see stale or outdated data. For example, if an admin deactivates a doctor but the cache isn't cleared, patients might still see that doctor as available and book an appointment, causing incorrect bookings and a poor user experience.

Think About It: Why do production FastAPI deployments usually run Gunicorn managing multiple Uvicorn workers
instead of just Uvicorn alone?
Production FastAPI deployments use Gunicorn to manage multiple Uvicorn workers for better concurrency, reliability, and scalability. Gunicorn manages worker processes and restarts failed workers, while Uvicorn handles asynchronous requests.

Note: Uvicorn can also run multiple workers directly, but Gunicorn provides additional process-management capabilities.


Think About It: What would happen to your app right now if the Postgres container started a few seconds slower than
the app container? How would you guard against that?
If PostgreSQL starts slower than the FastAPI container, the app may fail to connect to the database, causing startup failure or database errors.

Solution: Use Docker Compose depends_on with condition: service_healthy, a PostgreSQL health check, and database connection retries to ensure the app can handle delayed database availability.

Think About It: Why is a JSON log line more useful in production than a nicely formatted print() statement, even
though it's harder for a human to read directly?
JSON logs are more useful in production because they provide structured, machine-readable data that logging tools can easily search, filter, and analyze. They make debugging, monitoring, and tracking errors across multiple services faster and more efficient than regular print() statements.

Think About It: What's a realistic incident where /health would report healthy but the app is still effectively broken for
users? What does that tell you about relying on /health alone?
If PostgreSQL goes down, /health may still return 200 OK because the FastAPI application is running, but users cannot access or save data. This shows that /health alone is insufficient; we also need /ready to verify critical dependencies like the database and Redis.

Think About It: Why is URL-based versioning (/api/v1/) usually preferred over putting the version in a request header?
URL-based versioning is preferred because it simplifies testing (usable directly in browsers), streamlines caching (no complex Vary header configurations needed), and improves visibility (instantly identifiable in server logs and API gateways).

Think About It: Give a concrete example of a request that MUST be idempotent in a real application (hint: think about
payments or account creation) and explain what goes wrong without it.
The Scenario: In a hospital billing counter, a receptionist enters payment details (Cash or Online) and marks the status as success or pending.

What Goes Wrong Without Idempotency: If a network timeout happens right after the receptionist submits the entry, they might retry the action. Without idempotency, the system records the entry twice, leading to duplicate payment logs, incorrect accounting, and an erroneous decrease in the bill amount.

The Solution: Using an Idempotency Key (Unique Request ID) ensures that even if the request is sent multiple times due to a network glitch, the backend processes it only once, keeping the patient's bill and financial records accurate.

Think About It: What's the difference between authentication being broken and authorization being broken (BOLA)?
Give a one-sentence example of each from your own project.
Authentication verifies identity ("Are you valid user X?"), whereas BOLA occurs when an authenticated user accesses or manipulates data objects belonging to another user due to missing object-level ownership checks ("User X is valid, but are they allowed to access Object Y?").

Think About It: If allow_origins=["*"] is convenient, why is it specifically dangerous once your API uses cookies or
Authorization headers?