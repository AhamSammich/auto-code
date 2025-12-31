# Example App Specifications

Complete examples for reference when generating specs.

---

## Example 1: Node.js CLI Tool (Claude Agent SDK)

```xml
<project_specification>
  <project_name>Resume Agent</project_name>

  <overview>
    An AI-powered CLI agent for maintaining and updating resumes using GitHub activity.
    Supports interactive chat-based editing and automated batch sync modes. Built with
    the Claude Agent SDK for TypeScript, it helps developers keep their resumes current
    by automatically incorporating their GitHub contributions.
  </overview>

  <technology_stack>
    <runtime>Node.js 20+ with TypeScript (ES Modules)</runtime>
    <language>TypeScript 5.7</language>
    <framework>Claude Agent SDK (@anthropic-ai/claude-agent-sdk)</framework>
    <key_dependencies>
      <dependency>zod - Runtime schema validation for resume data</dependency>
      <dependency>tsx - TypeScript execution without compilation</dependency>
    </key_dependencies>
  </technology_stack>

  <core_features>
    <feature>
      <name>Interactive Mode</name>
      <description>Chat-based resume editing with AI assistance. Users can ask questions, request updates, and iteratively refine their resume through natural conversation.</description>
      <location>src/modes/interactive.ts</location>
    </feature>
    <feature>
      <name>Batch Mode</name>
      <description>Automated GitHub sync designed for CI/cron usage. Fetches recent activity and updates the resume without user interaction.</description>
      <location>src/modes/batch.ts</location>
    </feature>
    <feature>
      <name>GitHub Integration</name>
      <description>Fetches commits, pull requests, and repository data via the GitHub CLI. Extracts skills from repository languages and contributions.</description>
      <location>src/github/commands.ts</location>
    </feature>
    <feature>
      <name>JSON Resume Format</name>
      <description>Uses the JSON Resume standard with custom GitHub metadata extensions for tracking synced content.</description>
      <location>src/schemas/resume.ts</location>
    </feature>
  </core_features>

  <file_structure>
    <directory name="src">
      <description>Core agent source code</description>
      <key_files>
        <file path="src/modes/interactive.ts">Interactive chat mode implementation</file>
        <file path="src/modes/batch.ts">Automated batch sync mode</file>
        <file path="src/schemas/resume.ts">Zod schemas for JSON Resume validation</file>
        <file path="src/config/prompts.ts">System prompts for agent behavior</file>
        <file path="src/github/commands.ts">GitHub CLI command builders</file>
        <file path="src/github/types.ts">TypeScript types for GitHub data</file>
      </key_files>
    </directory>
    <directory name="data">
      <description>User data storage</description>
      <key_files>
        <file path="data/resume.json">User's resume in JSON Resume format</file>
        <file path="data/sync-report.md">Generated batch sync report</file>
      </key_files>
    </directory>
  </file_structure>

  <configuration>
    <env_variables>
      <variable name="ANTHROPIC_API_KEY">Required. API key for Claude access.</variable>
    </env_variables>
    <config_files>
      <file path="src/config/index.ts">File paths, GitHub settings, resume constraints</file>
    </config_files>
  </configuration>

  <running_the_project>
    <prerequisites>
      - Node.js 20+
      - GitHub CLI installed and authenticated (gh auth login)
      - Anthropic API key
    </prerequisites>
    <command name="install">npm install</command>
    <command name="interactive">npm start</command>
    <command name="batch">npm run batch</command>
    <command name="help">npx tsx agent.ts --help</command>
  </running_the_project>
</project_specification>
```

---

## Example 2: React + Express Full-Stack App

```xml
<project_specification>
  <project_name>TaskFlow</project_name>

  <overview>
    A modern task management application with real-time collaboration features.
    Built with React for the frontend and Express for the backend, it supports
    team workspaces, kanban boards, and integrations with popular tools like
    Slack and GitHub.
  </overview>

  <technology_stack>
    <runtime>Node.js 20</runtime>
    <language>TypeScript 5.3</language>
    <framework>React 18 (frontend), Express 4 (backend)</framework>
    <database>PostgreSQL 15 with Prisma ORM</database>
    <key_dependencies>
      <dependency>@tanstack/react-query - Server state management</dependency>
      <dependency>socket.io - Real-time WebSocket communication</dependency>
      <dependency>tailwindcss - Utility-first CSS framework</dependency>
      <dependency>prisma - Type-safe database ORM</dependency>
      <dependency>passport - Authentication middleware</dependency>
    </key_dependencies>
  </technology_stack>

  <core_features>
    <feature>
      <name>Kanban Boards</name>
      <description>Drag-and-drop task management with customizable columns and swimlanes.</description>
      <location>web/src/components/board/</location>
    </feature>
    <feature>
      <name>Real-time Collaboration</name>
      <description>Live updates when team members modify tasks, with presence indicators.</description>
      <location>server/src/services/realtime.ts</location>
    </feature>
    <feature>
      <name>Team Workspaces</name>
      <description>Multi-tenant workspace support with role-based access control.</description>
      <location>server/src/routes/workspaces.ts</location>
    </feature>
    <feature>
      <name>OAuth Authentication</name>
      <description>Sign in with Google, GitHub, or email/password.</description>
      <location>server/src/auth/</location>
    </feature>
  </core_features>

  <file_structure>
    <directory name="web">
      <description>React frontend application</description>
      <key_files>
        <file path="web/src/App.tsx">Root component with routing</file>
        <file path="web/src/pages/">Page components for each route</file>
        <file path="web/src/components/">Reusable UI components</file>
        <file path="web/src/hooks/">Custom React hooks</file>
        <file path="web/src/api/">API client functions</file>
      </key_files>
    </directory>
    <directory name="server">
      <description>Express backend API</description>
      <key_files>
        <file path="server/src/index.ts">Server entry point</file>
        <file path="server/src/routes/">API route handlers</file>
        <file path="server/src/services/">Business logic</file>
        <file path="server/src/middleware/">Express middleware</file>
        <file path="server/prisma/schema.prisma">Database schema</file>
      </key_files>
    </directory>
  </file_structure>

  <configuration>
    <env_variables>
      <variable name="DATABASE_URL">PostgreSQL connection string</variable>
      <variable name="JWT_SECRET">Secret for JWT token signing</variable>
      <variable name="GOOGLE_CLIENT_ID">Google OAuth client ID</variable>
      <variable name="GOOGLE_CLIENT_SECRET">Google OAuth client secret</variable>
    </env_variables>
    <config_files>
      <file path=".env.example">Environment variable template</file>
      <file path="web/vite.config.ts">Vite build configuration</file>
      <file path="server/prisma/schema.prisma">Database schema</file>
    </config_files>
  </configuration>

  <running_the_project>
    <prerequisites>
      - Node.js 20+
      - PostgreSQL 15+
      - pnpm (workspace manager)
    </prerequisites>
    <command name="install">pnpm install</command>
    <command name="dev">pnpm dev (runs both frontend and backend)</command>
    <command name="build">pnpm build</command>
    <command name="test">pnpm test</command>
    <command name="db:migrate">pnpm prisma migrate dev</command>
  </running_the_project>
</project_specification>
```

---

## Example 3: Python FastAPI Backend

```xml
<project_specification>
  <project_name>DataPipeline API</project_name>

  <overview>
    A high-performance REST API for managing data transformation pipelines.
    Built with FastAPI and SQLAlchemy, it provides endpoints for creating,
    scheduling, and monitoring ETL jobs with support for multiple data sources
    including S3, PostgreSQL, and BigQuery.
  </overview>

  <technology_stack>
    <runtime>Python 3.11</runtime>
    <language>Python</language>
    <framework>FastAPI 0.104</framework>
    <database>PostgreSQL 15 with SQLAlchemy 2.0</database>
    <key_dependencies>
      <dependency>pydantic - Data validation and settings management</dependency>
      <dependency>sqlalchemy - SQL toolkit and ORM</dependency>
      <dependency>celery - Distributed task queue</dependency>
      <dependency>redis - Caching and message broker</dependency>
      <dependency>boto3 - AWS SDK for S3 integration</dependency>
    </key_dependencies>
  </technology_stack>

  <core_features>
    <feature>
      <name>Pipeline Management</name>
      <description>CRUD operations for data pipelines with versioning and rollback support.</description>
      <location>app/routers/pipelines.py</location>
    </feature>
    <feature>
      <name>Job Scheduling</name>
      <description>Cron-based job scheduling with Celery workers for distributed execution.</description>
      <location>app/workers/</location>
    </feature>
    <feature>
      <name>Data Connectors</name>
      <description>Pluggable connectors for S3, PostgreSQL, BigQuery, and custom sources.</description>
      <location>app/connectors/</location>
    </feature>
    <feature>
      <name>Monitoring Dashboard</name>
      <description>Real-time job status, logs, and metrics via WebSocket endpoints.</description>
      <location>app/routers/monitoring.py</location>
    </feature>
  </core_features>

  <file_structure>
    <directory name="app">
      <description>Main application package</description>
      <key_files>
        <file path="app/main.py">FastAPI application entry point</file>
        <file path="app/routers/">API route handlers</file>
        <file path="app/models/">SQLAlchemy database models</file>
        <file path="app/schemas/">Pydantic request/response schemas</file>
        <file path="app/services/">Business logic layer</file>
        <file path="app/connectors/">Data source connectors</file>
        <file path="app/workers/">Celery task definitions</file>
      </key_files>
    </directory>
    <directory name="tests">
      <description>Test suite</description>
      <key_files>
        <file path="tests/conftest.py">Pytest fixtures</file>
        <file path="tests/test_pipelines.py">Pipeline endpoint tests</file>
      </key_files>
    </directory>
    <directory name="alembic">
      <description>Database migrations</description>
      <key_files>
        <file path="alembic/versions/">Migration scripts</file>
      </key_files>
    </directory>
  </file_structure>

  <configuration>
    <env_variables>
      <variable name="DATABASE_URL">PostgreSQL connection string</variable>
      <variable name="REDIS_URL">Redis connection for Celery broker</variable>
      <variable name="AWS_ACCESS_KEY_ID">AWS credentials for S3</variable>
      <variable name="AWS_SECRET_ACCESS_KEY">AWS credentials for S3</variable>
    </env_variables>
    <config_files>
      <file path="pyproject.toml">Project metadata and dependencies</file>
      <file path="alembic.ini">Database migration configuration</file>
      <file path=".env.example">Environment variable template</file>
    </config_files>
  </configuration>

  <running_the_project>
    <prerequisites>
      - Python 3.11+
      - PostgreSQL 15+
      - Redis 7+
      - Poetry or pip
    </prerequisites>
    <command name="install">poetry install</command>
    <command name="dev">uvicorn app.main:app --reload</command>
    <command name="test">pytest</command>
    <command name="migrate">alembic upgrade head</command>
    <command name="worker">celery -A app.workers worker --loglevel=info</command>
  </running_the_project>
</project_specification>
```

---

## Example 4: Go Microservice

```xml
<project_specification>
  <project_name>AuthService</project_name>

  <overview>
    A lightweight authentication microservice built with Go and the Gin framework.
    Handles user registration, login, JWT token management, and OAuth2 integration.
    Designed for high throughput with minimal resource usage.
  </overview>

  <technology_stack>
    <runtime>Go 1.21</runtime>
    <language>Go</language>
    <framework>Gin 1.9</framework>
    <database>PostgreSQL 15 with pgx driver</database>
    <key_dependencies>
      <dependency>gin-gonic/gin - HTTP web framework</dependency>
      <dependency>golang-jwt/jwt - JWT token handling</dependency>
      <dependency>jackc/pgx - PostgreSQL driver</dependency>
      <dependency>golang.org/x/crypto - Password hashing</dependency>
      <dependency>spf13/viper - Configuration management</dependency>
    </key_dependencies>
  </technology_stack>

  <core_features>
    <feature>
      <name>User Authentication</name>
      <description>Registration, login, and password reset with secure bcrypt hashing.</description>
      <location>internal/handlers/auth.go</location>
    </feature>
    <feature>
      <name>JWT Management</name>
      <description>Access and refresh token generation with configurable expiry and rotation.</description>
      <location>internal/services/token.go</location>
    </feature>
    <feature>
      <name>OAuth2 Providers</name>
      <description>Google and GitHub OAuth2 login support.</description>
      <location>internal/handlers/oauth.go</location>
    </feature>
    <feature>
      <name>Rate Limiting</name>
      <description>Per-IP and per-user rate limiting to prevent abuse.</description>
      <location>internal/middleware/ratelimit.go</location>
    </feature>
  </core_features>

  <file_structure>
    <directory name="cmd">
      <description>Application entry points</description>
      <key_files>
        <file path="cmd/server/main.go">HTTP server entry point</file>
      </key_files>
    </directory>
    <directory name="internal">
      <description>Private application code</description>
      <key_files>
        <file path="internal/handlers/">HTTP request handlers</file>
        <file path="internal/services/">Business logic</file>
        <file path="internal/repository/">Database access layer</file>
        <file path="internal/middleware/">Gin middleware</file>
        <file path="internal/models/">Data structures</file>
      </key_files>
    </directory>
    <directory name="migrations">
      <description>SQL migration files</description>
      <key_files>
        <file path="migrations/*.sql">Database schema migrations</file>
      </key_files>
    </directory>
  </file_structure>

  <configuration>
    <env_variables>
      <variable name="DATABASE_URL">PostgreSQL connection string</variable>
      <variable name="JWT_SECRET">Secret key for JWT signing</variable>
      <variable name="GOOGLE_CLIENT_ID">Google OAuth client ID</variable>
      <variable name="GITHUB_CLIENT_ID">GitHub OAuth client ID</variable>
    </env_variables>
    <config_files>
      <file path="config.yaml">Application configuration</file>
      <file path=".env.example">Environment variable template</file>
    </config_files>
  </configuration>

  <running_the_project>
    <prerequisites>
      - Go 1.21+
      - PostgreSQL 15+
      - golang-migrate CLI (for migrations)
    </prerequisites>
    <command name="build">go build -o bin/server ./cmd/server</command>
    <command name="dev">go run ./cmd/server</command>
    <command name="test">go test ./...</command>
    <command name="migrate">migrate -path migrations -database $DATABASE_URL up</command>
  </running_the_project>
</project_specification>
```

---

## Tips for Good Specs

1. **Be specific about versions** - Include actual version numbers
2. **Document the why** - Explain why certain tools/patterns were chosen
3. **Include file paths** - Make it easy to find things
4. **List prerequisites clearly** - What needs to be installed/configured first
5. **Provide working commands** - Commands should work copy-paste
6. **Keep it current** - Update the spec when major changes happen
