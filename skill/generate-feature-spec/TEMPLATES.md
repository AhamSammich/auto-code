# Feature Spec Templates

XML templates for different feature types and complexity levels.

---

## Standard Template

Use for most features. Includes all essential sections without excessive detail.

```xml
<feature id="[unique-id]">
  <title>[Human-readable title]</title>
  <type>[bug-fix | ui-enhancement | improvement | new-feature]</type>
  <priority>[low | normal | high | urgent]</priority>

  <description>
    [2-3 sentences describing what needs to be done, why it matters,
    and any important context.]
  </description>

  <affected_files>
    <file path="[relative/path/to/file.ext]">
      <issues>
        - [What needs to change in this file]
      </issues>
    </file>
  </affected_files>

  <implementation_steps>
    <step order="1">[First step]</step>
    <step order="2">[Second step]</step>
    <step order="3">[Third step]</step>
  </implementation_steps>

  <acceptance_criteria>
    <criterion>[What "done" looks like]</criterion>
  </acceptance_criteria>

  <testing>
    <test type="manual">[How to verify]</test>
  </testing>
</feature>
```

---

## Minimal Template

Use for simple, well-understood changes where extensive detail isn't needed.

```xml
<feature id="[unique-id]">
  <title>[Title]</title>
  <type>[type]</type>

  <description>
    [Brief description]
  </description>

  <acceptance_criteria>
    <criterion>[Done when...]</criterion>
  </acceptance_criteria>
</feature>
```

---

## Comprehensive Template

Use for complex features requiring detailed guidance, multiple files, or precise specifications.

```xml
<feature id="[unique-id]">
  <title>[Human-readable title]</title>
  <type>[bug-fix | ui-enhancement | improvement | new-feature]</type>
  <priority>[low | normal | high | urgent]</priority>
  <labels>[Optional: Agent-Ready, Bug, Enhancement, etc.]</labels>
  <linear_url>[Optional: https://linear.app/org/issue/PROJ-123]</linear_url>
  <branch>[Optional: feature/my-branch-name]</branch>
  <related_issues>[Optional: PROJ-100, PROJ-101]</related_issues>

  <description>
    [Detailed description including:
    - What the problem is
    - Why it needs to be fixed/built
    - Any relevant background context
    - Constraints or requirements]
  </description>

  <affected_files>
    <file path="[path/to/file1.tsx]">
      <issues>
        - Line XX-YY: [Specific issue or change needed]
        - Line ZZ: [Another specific change]
      </issues>
    </file>
    <file path="[path/to/file2.ts]">
      <issues>
        - [Changes needed in this file]
      </issues>
    </file>
  </affected_files>

  <database_tables>
    <table name="[table_name]" schema="[schema]">[Purpose and relevant columns]</table>
  </database_tables>

  <implementation_steps>
    <step order="1">[First step with specific instructions]</step>
    <step order="2">[Second step]</step>
    <step order="3">[Third step with sub-tasks:
      - Sub-task A
      - Sub-task B
      - Sub-task C
    ]</step>
    <step order="4">[Fourth step]</step>
    <step order="5">[Verification/cleanup step]</step>
  </implementation_steps>

  <acceptance_criteria>
    <criterion>[Specific, testable criterion 1]</criterion>
    <criterion>[Specific, testable criterion 2]</criterion>
    <criterion>[Specific, testable criterion 3]</criterion>
  </acceptance_criteria>

  <testing>
    <test type="build">[Build command and expected output]</test>
    <test type="lint">[Lint command and expected output]</test>
    <test type="unit">[Unit test description]</test>
    <test type="integration">[Integration test description]</test>
    <test type="manual">[Manual verification steps]</test>
  </testing>
</feature>
```

---

## Feature Type Templates

### Bug Fix

```xml
<feature id="BUG-001">
  <title>Fix [specific issue description]</title>
  <type>bug-fix</type>
  <priority>high</priority>
  <labels>Bug</labels>

  <description>
    [What is broken, when it happens, what the expected behavior should be.
    Include reproduction steps if known.]
  </description>

  <affected_files>
    <file path="[path/to/buggy/file.ts]">
      <issues>
        - Line XX: [Root cause or suspicious code]
        - [What the fix should do]
      </issues>
    </file>
  </affected_files>

  <implementation_steps>
    <step order="1">Reproduce the bug locally</step>
    <step order="2">Identify root cause</step>
    <step order="3">Implement fix</step>
    <step order="4">Verify fix doesn't break existing functionality</step>
    <step order="5">Add regression test if applicable</step>
  </implementation_steps>

  <acceptance_criteria>
    <criterion>Bug no longer reproduces</criterion>
    <criterion>Existing functionality still works</criterion>
    <criterion>No new warnings or errors introduced</criterion>
  </acceptance_criteria>

  <testing>
    <test type="manual">Reproduce original bug scenario - should now work</test>
    <test type="manual">Test related functionality for regressions</test>
  </testing>
</feature>
```

### UI Enhancement

```xml
<feature id="UI-001">
  <title>[UI improvement description]</title>
  <type>ui-enhancement</type>
  <priority>normal</priority>
  <labels>UI/UX</labels>

  <description>
    [What UI problem this solves, what the desired experience should be,
    any design specifications or mockups referenced.]
  </description>

  <ui_design>
    <component name="[ComponentName]">
      <layout>[Description of layout changes]</layout>
      <behavior>[Description of behavior changes]</behavior>
      <states>[Loading, error, empty states if applicable]</states>
    </component>
  </ui_design>

  <affected_files>
    <file path="[path/to/component.tsx]">
      <issues>- [Specific UI changes]</issues>
    </file>
    <file path="[path/to/styles.css]">
      <issues>- [Style changes if applicable]</issues>
    </file>
  </affected_files>

  <implementation_steps>
    <step order="1">Review existing component structure</step>
    <step order="2">Implement layout changes</step>
    <step order="3">Add/update styles</step>
    <step order="4">Test responsive behavior</step>
    <step order="5">Test accessibility</step>
  </implementation_steps>

  <acceptance_criteria>
    <criterion>[Visual criterion - what it should look like]</criterion>
    <criterion>[Behavior criterion - how it should behave]</criterion>
    <criterion>Works on mobile/tablet/desktop</criterion>
    <criterion>Meets accessibility standards</criterion>
  </acceptance_criteria>

  <testing>
    <test type="manual">Visual inspection at various screen sizes</test>
    <test type="manual">Keyboard navigation test</test>
    <test type="manual">Screen reader test</test>
  </testing>
</feature>
```

### API/Backend Feature

```xml
<feature id="API-001">
  <title>[API endpoint or backend feature]</title>
  <type>new-feature</type>
  <priority>normal</priority>

  <description>
    [What the API should do, who will use it, any security considerations.]
  </description>

  <api_specification>
    <endpoint method="POST" path="/api/[resource]">
      <description>[What this endpoint does]</description>
      <request>
        - body: [JSON schema or description]
        - headers: [Required headers]
      </request>
      <response>
        - 200: [Success response]
        - 400: [Validation error]
        - 401: [Auth error]
      </response>
    </endpoint>
  </api_specification>

  <database_tables>
    <table name="[table]" schema="[schema]">[What data is stored/accessed]</table>
  </database_tables>

  <affected_files>
    <file path="[path/to/api/route.ts]">
      <issues>- Create new endpoint handler</issues>
    </file>
    <file path="[path/to/service.ts]">
      <issues>- Add business logic</issues>
    </file>
    <file path="[path/to/types.ts]">
      <issues>- Add type definitions</issues>
    </file>
  </affected_files>

  <implementation_steps>
    <step order="1">Define types/interfaces</step>
    <step order="2">Implement service layer logic</step>
    <step order="3">Create API route handler</step>
    <step order="4">Add input validation</step>
    <step order="5">Add error handling</step>
    <step order="6">Add authentication/authorization if needed</step>
  </implementation_steps>

  <acceptance_criteria>
    <criterion>Endpoint responds correctly to valid requests</criterion>
    <criterion>Appropriate error responses for invalid input</criterion>
    <criterion>Authentication enforced</criterion>
    <criterion>Data persists correctly</criterion>
  </acceptance_criteria>

  <testing>
    <test type="unit">Test service layer functions</test>
    <test type="integration">Test API endpoint with mock data</test>
    <test type="manual">Test with real data in development</test>
  </testing>
</feature>
```

### Integration Feature

```xml
<feature id="INT-001">
  <title>[Integration with external service]</title>
  <type>new-feature</type>
  <priority>normal</priority>

  <description>
    [What service is being integrated, why, what capabilities it provides.]
  </description>

  <external_service>
    <name>[Service name]</name>
    <documentation>[Link to docs]</documentation>
    <authentication>[OAuth, API key, etc.]</authentication>
    <rate_limits>[If applicable]</rate_limits>
  </external_service>

  <affected_files>
    <file path="[path/to/integration/service.ts]">
      <issues>- Create integration client</issues>
    </file>
    <file path="[path/to/.env.example]">
      <issues>- Add required environment variables</issues>
    </file>
  </affected_files>

  <implementation_steps>
    <step order="1">Set up authentication with external service</step>
    <step order="2">Create integration client/wrapper</step>
    <step order="3">Implement required API calls</step>
    <step order="4">Add error handling and retry logic</step>
    <step order="5">Add connection status monitoring</step>
  </implementation_steps>

  <acceptance_criteria>
    <criterion>Successfully authenticates with external service</criterion>
    <criterion>Data flows correctly between systems</criterion>
    <criterion>Handles connection failures gracefully</criterion>
    <criterion>Respects rate limits</criterion>
  </acceptance_criteria>

  <testing>
    <test type="unit">Test with mocked external service</test>
    <test type="integration">Test with sandbox/staging environment</test>
    <test type="manual">End-to-end test with real service</test>
  </testing>
</feature>
```

---

## Full Document Template

Complete features_spec.txt structure:

```xml
<?xml version="1.0" encoding="UTF-8"?>
<features_spec version="1.0">
  <metadata>
    <project>[Project Name]</project>
    <generated_date>[YYYY-MM-DD]</generated_date>
    <source>[Manual | Linear | Jira | etc.]</source>
    <base_branch>[development | main]</base_branch>
  </metadata>

  <!-- High priority features first -->
  <feature id="...">
    <!-- ... -->
  </feature>

  <!-- Then normal priority -->
  <feature id="...">
    <!-- ... -->
  </feature>

  <!-- Then low priority / nice-to-have -->
  <feature id="...">
    <!-- ... -->
  </feature>

</features_spec>
```
