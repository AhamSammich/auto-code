# App Spec Templates

XML templates for different project types and detail levels.

---

## Standard Template (Default)

Use for most projects. Covers overview, tech stack, features, structure, and how to run.

```xml
<project_specification>
  <project_name>[Name from manifest or directory]</project_name>

  <overview>
    [2-3 sentences describing what the project does, its purpose, and primary use case.
    Be specific about the problem it solves and who it's for.]
  </overview>

  <technology_stack>
    <runtime>[Node.js 20, Python 3.11, Go 1.21, etc.]</runtime>
    <language>[TypeScript, JavaScript, Python, Go, Rust, etc.]</language>
    <framework>[React, Express, FastAPI, Gin, Actix, etc.]</framework>
    <database>[PostgreSQL, MongoDB, SQLite, Redis, etc. - if applicable]</database>
    <key_dependencies>
      <dependency>[package-name] - [what it's used for]</dependency>
      <dependency>[package-name] - [what it's used for]</dependency>
    </key_dependencies>
  </technology_stack>

  <core_features>
    <feature>
      <name>[Feature Name]</name>
      <description>[What this feature does in 1-2 sentences]</description>
      <location>[Key file(s) or directory where this is implemented]</location>
    </feature>
    <!-- Repeat for each major feature -->
  </core_features>

  <file_structure>
    <directory name="[dir]">
      <description>[Purpose of this directory]</description>
      <key_files>
        <file path="[relative/path/to/file]">[What this file does]</file>
      </key_files>
    </directory>
    <!-- Repeat for each important directory -->
  </file_structure>

  <configuration>
    <env_variables>
      <variable name="[VAR_NAME]">[What it configures, required/optional]</variable>
    </env_variables>
    <config_files>
      <file path="[config.json]">[What it configures]</file>
    </config_files>
  </configuration>

  <running_the_project>
    <prerequisites>
      [Any required setup: runtime versions, external services, etc.]
    </prerequisites>
    <command name="install">[Command to install dependencies]</command>
    <command name="dev">[Command to run in development mode]</command>
    <command name="build">[Command to build for production]</command>
    <command name="test">[Command to run tests]</command>
    <command name="start">[Command to start in production]</command>
  </running_the_project>
</project_specification>
```

---

## Quick Template

Minimal spec for fast documentation. Use when user requests `--depth quick`.

```xml
<project_specification>
  <project_name>[Name]</project_name>

  <overview>
    [Single sentence describing the project]
  </overview>

  <technology_stack>
    <runtime>[Runtime]</runtime>
    <language>[Language]</language>
    <framework>[Primary framework]</framework>
  </technology_stack>

  <core_features>
    <feature>[Feature 1 name]</feature>
    <feature>[Feature 2 name]</feature>
    <feature>[Feature 3 name]</feature>
  </core_features>

  <running_the_project>
    <command name="install">[install command]</command>
    <command name="start">[start command]</command>
  </running_the_project>
</project_specification>
```

---

## Comprehensive Template

Full documentation including database schema, API endpoints, UI layout, and implementation guidance. Use when user requests `--depth comprehensive` or for complex projects.

```xml
<project_specification>
  <project_name>[Name]</project_name>

  <overview>
    [Detailed description: what it does, who it's for, key differentiators,
    current state of development]
  </overview>

  <technology_stack>
    <frontend>
      <framework>[React, Vue, Angular, etc.]</framework>
      <styling>[Tailwind, CSS Modules, styled-components, etc.]</styling>
      <state_management>[Redux, Zustand, Context, etc.]</state_management>
      <routing>[React Router, Vue Router, etc.]</routing>
      <build_tool>[Vite, webpack, etc.]</build_tool>
      <port>[Development port]</port>
    </frontend>
    <backend>
      <runtime>[Node.js, Python, Go, etc.]</runtime>
      <framework>[Express, FastAPI, Gin, etc.]</framework>
      <database>[PostgreSQL, MongoDB, etc.]</database>
      <orm>[Prisma, SQLAlchemy, GORM, etc.]</orm>
      <auth>[JWT, OAuth, sessions, etc.]</auth>
      <port>[Server port]</port>
    </backend>
    <infrastructure>
      <hosting>[Vercel, AWS, GCP, etc.]</hosting>
      <ci_cd>[GitHub Actions, CircleCI, etc.]</ci_cd>
      <containerization>[Docker, Kubernetes, etc.]</containerization>
    </infrastructure>
  </technology_stack>

  <prerequisites>
    <environment_setup>
      [Required tools, versions, accounts, API keys, etc.]
    </environment_setup>
  </prerequisites>

  <core_features>
    <feature>
      <name>[Feature Name]</name>
      <description>[Detailed description]</description>
      <location>[Files/directories]</location>
      <dependencies>[What it depends on]</dependencies>
    </feature>
  </core_features>

  <database_schema>
    <tables>
      <table name="[table_name]">
        <columns>
          - [column]: [type], [constraints]
        </columns>
        <relationships>
          - [relationship description]
        </relationships>
      </table>
    </tables>
  </database_schema>

  <api_endpoints_summary>
    <group name="[Resource]">
      <endpoint method="GET" path="/api/[resource]">[Description]</endpoint>
      <endpoint method="POST" path="/api/[resource]">[Description]</endpoint>
      <endpoint method="PUT" path="/api/[resource]/:id">[Description]</endpoint>
      <endpoint method="DELETE" path="/api/[resource]/:id">[Description]</endpoint>
    </group>
  </api_endpoints_summary>

  <ui_layout>
    <main_structure>
      [Description of overall layout: navigation, main content, sidebars, etc.]
    </main_structure>
    <pages>
      <page path="/">[Purpose and key components]</page>
      <page path="/[route]">[Purpose and key components]</page>
    </pages>
    <key_components>
      <component name="[ComponentName]">[What it does]</component>
    </key_components>
  </ui_layout>

  <file_structure>
    <directory name="[dir]">
      <description>[Purpose]</description>
      <key_files>
        <file path="[path]">[Purpose]</file>
      </key_files>
      <subdirectories>
        <directory name="[subdir]">[Purpose]</directory>
      </subdirectories>
    </directory>
  </file_structure>

  <configuration>
    <env_variables>
      <variable name="[VAR]" required="[true/false]">[Purpose]</variable>
    </env_variables>
    <config_files>
      <file path="[path]">[What it configures]</file>
    </config_files>
  </configuration>

  <running_the_project>
    <prerequisites>[Setup requirements]</prerequisites>
    <command name="install">[Command]</command>
    <command name="dev">[Command]</command>
    <command name="build">[Command]</command>
    <command name="test">[Command]</command>
    <command name="lint">[Command]</command>
    <command name="deploy">[Command]</command>
  </running_the_project>

  <implementation_steps>
    <step number="1">
      <title>[Step Title]</title>
      <tasks>
        - [Task 1]
        - [Task 2]
      </tasks>
    </step>
  </implementation_steps>

  <success_criteria>
    <functionality>
      - [Criterion 1]
      - [Criterion 2]
    </functionality>
    <technical_quality>
      - [Criterion 1]
      - [Criterion 2]
    </technical_quality>
  </success_criteria>
</project_specification>
```

---

## Project-Type Variations

### CLI Tool

Add these sections for command-line applications:

```xml
<cli_interface>
  <commands>
    <command name="[cmd]" args="[args]">[Description]</command>
  </commands>
  <flags>
    <flag name="--[flag]" short="-[f]">[Description]</flag>
  </flags>
  <examples>
    <example>[Example command with explanation]</example>
  </examples>
</cli_interface>
```

### API / Backend Service

Add these sections for API-focused projects:

```xml
<authentication>
  <method>[JWT, OAuth2, API Keys, etc.]</method>
  <flow>[Description of auth flow]</flow>
</authentication>

<api_endpoints_summary>
  <!-- Detailed endpoint documentation -->
</api_endpoints_summary>

<error_handling>
  <format>[Error response format]</format>
  <codes>[Common error codes and meanings]</codes>
</error_handling>
```

### Web Application

Add these sections for frontend-heavy projects:

```xml
<ui_layout>
  <!-- Detailed UI structure -->
</ui_layout>

<design_system>
  <color_palette>[Colors used]</color_palette>
  <typography>[Font choices]</typography>
  <components>[Key UI components]</components>
</design_system>

<accessibility>
  [Accessibility considerations and implementations]
</accessibility>
```

### Monorepo / Multi-Package

Add these sections for monorepos:

```xml
<packages>
  <package name="[name]" path="[path]">
    <description>[What this package does]</description>
    <dependencies>[Internal dependencies]</dependencies>
  </package>
</packages>

<workspace_config>
  <tool>[npm workspaces, pnpm, turborepo, lerna, etc.]</tool>
  <shared>[Shared configurations]</shared>
</workspace_config>
```
