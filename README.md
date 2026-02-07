# Event Management Microservices Platform

A comprehensive full-stack application for managing events, tickets, and user profiles, built on a distributed microservices architecture. This project demonstrates the implementation of modern software design patterns, polyglot persistence, secure inter-service communication, and a dynamic frontend compliant with HATEOAS principles.

## Architecture Overview
The system is designed as a set of loosely coupled services, each running in its own Docker container. This architecture ensures separation of concerns, scalability, and maintainability. The services communicate through a mix of synchronous REST APIs (for external clients) and high-performance gRPC (for internal operations).

## System Components

### Identity Management Service (IDM)
* **Role:** Centralized authority for user authentication and authorization.
* **Communication:** Accessible only via gRPC by other internal services. It is not exposed directly to the public internet.
* **Database:** MariaDB (SQL) for storing user credentials and roles securely.
* **Key Functionality:** Validates credentials and issues signed JWTs.
* **Token Revocation**: Features a persistent *blacklisted_tokens* table to handle secure logouts, ensuring revoked tokens cannot be reused.

### API Gateway (Auth Proxy)
* **Purpose:** Acts as a "Translator" and entry point. Since browsers cannot communicate natively via gRPC, the Gateway receives REST (HTTP) requests and proxies them to the IDM service via high-performance gRPC calls.
* **Security:** It centralizes the login/register logic and manages the conversion of Protobuf messages to JSON for the frontend.

### Event Data Management API
* **Role:** Manages the core business logic regarding events, event packages, and ticket inventory.
* **Communication:** Exposes REST endpoints for the frontend and gRPC hooks for internal data consistency.
* **Database:** MariaDB (SQL) to maintain relational integrity between Events, Venues, and Tickets.

### Client Management API
* **Role:** Manages user profiles ("The Client") and their digital wallets (purchased tickets).
* **Communication:** REST API for frontend interaction.
* **Database:** MongoDB (NoSQL) allows for a flexible schema to store user profiles and embedded arrays of ticket data without complex joins.
* **Orchestrator:** Acts as a gateway/orchestrator during the ticket purchase process.

### Frontend Application
* **Role:** User interface for interacting with the system.
* **Technology:** ReactJS Single Page Application (SPA).

## Technology Stack

### Backend
* **Language:** Python 3.9+
* **Framework:** FastAPI - Chosen for its high performance (Asynchronous Server Gateway Interface), automatic OpenAPI documentation generation, and native integration with Pydantic.
* **Protocols:**
    * HTTP/1.1 (REST): For client-server communication.
    * HTTP/2 (gRPC): For low-latency inter-service communication using Protocol Buffers (.proto).

### Databases (Polyglot Persistence)
* **MariaDB:** Used for structured data requiring ACID properties (Atomic, Consistent, Isolated, Durable), such as inventory management and user accounts.
* **MongoDB:** Used for document-oriented data where high read throughput and schema flexibility are required, such as fetching a user's entire ticket history in a single query.

### Frontend
* **Library:** ReactJS
* **State Management:** React Hooks (useState, useEffect).
* **Routing:** React Router DOM.
* **HTTP Client:** Axios with interceptors for global error handling and token injection.

### Infrastructure & DevOps
* **Containerization:** Docker.
* **Orchestration:** Docker Compose (manages networking, volumes, and service dependencies).

## Key Implementation Details

### 1. Security & Identity Management (IDM)
Security is implemented using a Stateless Authentication model.

* **JWT (JSON Web Tokens):** Upon login, the IDM service issues a signed JWT containing the user's ID, email, and role (client, owner, or admin). The server does not store session state; instead, it validates the cryptographic signature of the token for every request.
* **Password Security:** Passwords are never stored in plain text. They are hashed using robust algorithms (e.g., bcrypt) before storage.
* **gRPC Integration:** Token validation is a high-frequency operation. Using gRPC for validation requests between the API gateways and the IDM service reduces network overhead and latency compared to traditional REST calls.

### 2. Data Validation & Schemas
To ensure data integrity, the application enforces strict validation layers using Pydantic V2.

* **Strict Typing:** All API inputs are strictly typed (Integers, Strings, EmailStr).
* **Business Constraints:** Custom validators enforce logic such as maximum string lengths (e.g., event names must be under 100 characters) and numerical limits (e.g., ticket price must be positive).
* **Error Handling:** Validation failures automatically trigger a 422 Unprocessable Entity HTTP response, providing detailed error messages to the client regarding which specific fields failed validation.

### 3. The "Service Robot" Pattern (Secure Transactions)
A critical challenge in microservices is managing transactions that span multiple services. We implemented a Service Account Pattern to handle ticket purchases securely:

1.  **Initiation:** A user requests to buy a ticket via the Client API.
2.  **Impersonation:** The Client API authenticates itself with the IDM using a special "Service Robot" account credentials.
3.  **Token Exchange:** The IDM issues a high-privilege service token.
4.  **Secure Call:** The Client API uses this service token to call the Event API's internal ticket generation endpoint.
5.  **Verification:** The Event API verifies the service token. It denies direct user access to this endpoint, allowing only the trusted Service Robot to generate tickets.
6.  **Completion:** If successful, the ticket ID is returned to the Client API, which then saves it into the user's MongoDB wallet.

This ensures that a ticket is never generated in the SQL database without being assigned to a valid user profile in the NoSQL database.

### 4. Frontend Architecture & HATEOAS
The frontend is built to be resilient and decoupled from backend URL structures using HATEOAS (Hypermedia as the Engine of Application State).

* **Dynamic Navigation:** The frontend does not hardcode logic for all available actions. Instead, it inspects the links array returned by the API response.
* **Adaptive UI:**
    * Buttons like *Refund*, *Edit*, or *Delete* are rendered conditionally. If the backend logic determines an action is not allowed (e.g., event has passed), it omits the link, and the frontend automatically hides the UI element.
    * Example: The "View Sales" button on the dashboard is not rendered based on hardcoded role checks. It is rendered only if the backend response includes a link with `rel: "tickets"`.
    * This allows the backend to centralize authorization logic. If a user loses permission to view sales, the backend simply omits the link, and the button automatically disappears from the UI.
