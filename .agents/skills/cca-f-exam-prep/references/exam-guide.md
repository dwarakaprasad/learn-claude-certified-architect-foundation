# CCA-F Exam Guide: domains, task statements, scenarios

## Exam format

```text
Exam Details at a Glance
Credential                     Claude Certified Architect – Foundations
Number of questions            60
Time limit                     120 minutes
Response format                Multiple choice; one correct answer and three incorrect options
Exam structure                 4 scenarios drawn from a bank of 6
Content domains                5 (weightings in the Content Outline)
Delivery                       Online proctored or at a test center
Exam fee                       $125 USD
Scoring                        Scaled score of 100–1,000; minimum passing score 720
Validity period                12 months from the date the credential is awarded
Result reporting               Pass or fail
Target Candidate Description
The ideal candidate for this certification is a solution architect who designs and implements
production applications with Claude. This candidate has hands-on experience with:
• Building agentic applications using the Claude Agent SDK, including multi-agent orchestration,
  subagent delegation, tool integration, and lifecycle hooks
• Configuring and customizing Claude Code for team workflows using CLAUDE.md files, Agent Skills,
  MCP server integrations, and plan mode
• Designing Model Context Protocol (MCP) tool and resource interfaces for backend system
  integration
• Engineering prompts that produce reliable structured output, leveraging JSON schemas, few-shot
  examples, and extraction patterns
• Managing context windows effectively across long documents, multi-turn conversations, and multi-
  agent handoffs
• Integrating Claude into CI/CD pipelines for automated code review, test generation, and pull request
  feedback
• Making sound escalation and reliability decisions, including error handling, human-in-the-loop
  workflows, and self-evaluation patterns
The candidate typically has 6+ months of practical experience building with Claude APIs, Agent SDK,
Claude Code, and MCP, understanding both the capabilities and limitations of large language models in
production environments.
Exam Content
Response Types
All questions on the exam are multiple choice format. Each question has one correct response and
three incorrect responses.
Select the single response that best completes the statement or answers the question. The incorrect
options are designed to be plausible to a candidate with incomplete knowledge or experience.
The exam platform requires an answer to every question before you can advance, so no question is left
unanswered.
Exam Results
The exam has a pass or fail designation. The exam is scored against a minimum standard established by
subject matter experts.
Your results are reported as a scaled score of 100–1,000. The minimum passing score is 720. Scaled
scoring models help equate scores across multiple exam forms that might have slightly different
```

## Contents
Scenarios 1–6 first, then task statements:
- 1.1 Design and implement agentic loops for autonomous task execution
- 1.2 Orchestrate multi-agent systems with coordinator-subagent patterns
- 1.3 Configure subagent invocation, context passing, and spawning
- 1.4 Implement multi-step workflows with enforcement and handoff patterns
- 1.5 Apply Agent SDK hooks for tool call interception and data normalization
- 1.6 Design task decomposition strategies for complex workflows
- 1.7 Manage session state, resumption, and forking
- 2.1 Design effective tool interfaces with clear descriptions and boundaries
- 2.2 Implement structured error responses for MCP tools
- 2.3 Distribute tools appropriately across agents and configure tool choice
- 2.4 Integrate MCP servers into Claude Code and agent workflows
- 2.5 Select and apply built-in tools (Read, Write, Edit, Bash, Grep, Glob) effectively
- 3.1 Configure CLAUDE.md files with appropriate hierarchy, scoping, and modular organization
- 3.2 Create and configure custom slash commands and skills
- 3.3 Apply path-specific rules for conditional convention loading
- 3.4 Determine when to use plan mode vs direct execution
- 3.5 Apply iterative refinement techniques for progressive improvement
- 3.6 Integrate Claude Code into CI/CD pipelines
- 4.1 Design prompts with explicit criteria to improve precision and reduce false positives
- 4.2 Apply few-shot prompting to improve output consistency and quality
- 4.3 Enforce structured output using tool use and JSON schemas
- 4.4 Implement validation, retry, and feedback loops for extraction quality
- 4.5 Design efficient batch processing strategies
- 4.6 Design multi-instance and multi-pass review architectures
- 5.1 Manage conversation context to preserve critical information across long interactions
- 5.2 Design effective escalation and ambiguity resolution patterns
- 5.3 Implement error propagation strategies across multi-agent systems
- 5.4 Manage context effectively in large codebase exploration
- 5.5 Design human review workflows and confidence calibration
- 5.6 Preserve information provenance and handle uncertainty in multi-source synthesis

Extracted from CCA-F-exam-guide/Claude_Certified_Architect_-_Foundations_-_Exam_Guide.pdf. Bullets are numbered so they can be cited as `D1 › 1.3 › K2` (Knowledge of #2) or `D1 › 1.3 › S4` (Skills in #4). Each task statement lists **Knowledge of** (concepts) and **Skills in** (one example folder per bullet).



Content Outline
This exam guide includes weightings, content domains, and task statements for the exam. The exam
has the following content domains and weightings:
• Domain 1: Agentic Architecture & Orchestration (27% of scored content)
• Domain 2: Tool Design & MCP Integration (18% of scored content)
• Domain 3: Claude Code Configuration & Workflows (20% of scored content)
• Domain 4: Prompt Engineering & Structured Output (20% of scored content)

• Domain 5: Context Management & Reliability (15% of scored content)

Exam Scenarios
The exam uses scenario-based questions. Each scenario presents a realistic production context that
frames a set of questions. During the exam, 4 scenarios will be presented and picked at random from
the full set of the 6 scenarios below.

### Scenario 1: Customer Support Resolution Agent
You are building a customer support resolution agent using the Claude Agent SDK. The agent handles
high-ambiguity requests like returns, billing disputes, and account issues. It has access to your
backend systems through custom Model Context Protocol (MCP) tools (get_customer, lookup_order,
process_refund, escalate_to_human). Your target is 80%+ first-contact resolution while knowing when
to escalate.
Primary domains: Agentic Architecture & Orchestration, Tool Design & MCP Integration, Context Management
& Reliability

### Scenario 2: Code Generation with Claude Code
You are using Claude Code to accelerate software development. Your team uses it for code generation,
refactoring, debugging, and documentation. You need to integrate it into your development workflow
with custom slash commands, CLAUDE.md configurations, and understand when to use plan mode vs
direct execution.
Primary domains: Claude Code Configuration & Workflows, Context Management & Reliability

### Scenario 3: Multi-Agent Research System
You are building a multi-agent research system using the Claude Agent SDK. A coordinator agent
delegates to specialized subagents: one searches the web, one analyzes documents, one synthesizes
findings, and one generates reports. The system researches topics and produces comprehensive,
cited reports.
Primary domains: Agentic Architecture & Orchestration, Tool Design & MCP Integration, Context Management
& Reliability

### Scenario 4: Developer Productivity with Claude
You are building developer productivity tools using the Claude Agent SDK. The agent helps engineers
explore unfamiliar codebases, understand legacy systems, generate boilerplate code, and automate
repetitive tasks. It uses the built-in tools (Read, Write, Bash, Grep, Glob) and integrates with Model
Context Protocol (MCP) servers.
Primary domains: Tool Design & MCP Integration, Claude Code Configuration & Workflows, Agentic
Architecture & Orchestration

### Scenario 5: Claude Code for Continuous Integration
You are integrating Claude Code into your Continuous Integration/Continuous Deployment (CI/CD)
pipeline. The system runs automated code reviews, generates test cases, and provides feedback on
pull requests. You need to design prompts that provide actionable feedback and minimize false
positives.
Primary domains: Claude Code Configuration & Workflows, Prompt Engineering & Structured Output

### Scenario 6: Structured Data Extraction
You are building a structured data extraction system using Claude. The system extracts information
from unstructured documents, validates the output using JavaScript Object Notation (JSON)
schemas, and maintains high accuracy. It must handle edge cases gracefully and integrate with
downstream systems.
Primary domains: Prompt Engineering & Structured Output, Context Management & Reliability

## Domain 1: Agentic Architecture & Orchestration

### 1.1 Design and implement agentic loops for autonomous task execution
**Knowledge of:**
- **K1** The agentic loop lifecycle: sending requests to Claude, inspecting stop_reason ("tool_use" vs
  "end_turn"), executing requested tools, and returning results for the next iteration
- **K2** How tool results are appended to conversation history so the model can reason about the next
  action
- **K3** The distinction between model-driven decision-making (Claude reasons about which tool to call
  next based on context) and pre-configured decision trees or tool sequences

**Skills in:**
- **S1** Implementing agentic loop control flow that continues when stop_reason is "tool_use" and
  terminates when stop_reason is "end_turn"
- **S2** Adding tool results to conversation context between iterations so the model can incorporate new
  information into its reasoning
- **S3** Avoiding anti-patterns such as parsing natural language signals to determine loop termination,
  setting arbitrary iteration caps as the primary stopping mechanism, or checking for assistant text
  content as a completion indicator

### 1.2 Orchestrate multi-agent systems with coordinator-subagent patterns
**Knowledge of:**
- **K1** Hub-and-spoke architecture where a coordinator agent manages all inter-subagent communication,
  error handling, and information routing
- **K2** How subagents operate with isolated context—they do not inherit the coordinator's conversation
  history automatically
- **K3** The role of the coordinator in task decomposition, delegation, result aggregation, and deciding
  which subagents to invoke based on query complexity
- **K4** Risks of overly narrow task decomposition by the coordinator, leading to incomplete coverage of
  broad research topics

**Skills in:**
- **S1** Designing coordinator agents that analyze query requirements and dynamically select which
  subagents to invoke rather than always routing through the full pipeline
- **S2** Partitioning research scope across subagents to minimize duplication (e.g., assigning distinct
  subtopics or source types to each agent)
- **S3** Implementing iterative refinement loops where the coordinator evaluates synthesis output for gaps,
  re-delegates to search and analysis subagents with targeted queries, and re-invokes synthesis until
  coverage is sufficient
- **S4** Routing all subagent communication through the coordinator for observability, consistent error
  handling, and controlled information flow

### 1.3 Configure subagent invocation, context passing, and spawning
**Knowledge of:**
- **K1** The Task tool as the mechanism for spawning subagents, and the requirement that allowedTools
  must include "Task" for a coordinator to invoke subagents
- **K2** That subagent context must be explicitly provided in the prompt—subagents do not automatically
  inherit parent context or share memory between invocations
- **K3** The AgentDefinition configuration including descriptions, system prompts, and tool restrictions for
  each subagent type
- **K4** Fork-based session management for exploring divergent approaches from a shared analysis
  baseline

**Skills in:**
- **S1** Including complete findings from prior agents directly in the subagent's prompt (e.g., passing web
  search results and document analysis outputs to the synthesis subagent)
- **S2** Using structured data formats to separate content from metadata (source URLs, document names,
  page numbers) when passing context between agents to preserve attribution
- **S3** Spawning parallel subagents by emitting multiple Task tool calls in a single coordinator response
  rather than across separate turns
- **S4** Designing coordinator prompts that specify research goals and quality criteria rather than step-by-
  step procedural instructions, to enable subagent adaptability

### 1.4 Implement multi-step workflows with enforcement and handoff patterns
**Knowledge of:**
- **K1** The difference between programmatic enforcement (hooks, prerequisite gates) and prompt-based
  guidance for workflow ordering
- **K2** When deterministic compliance is required (e.g., identity verification before financial operations),
  prompt instructions alone have a non-zero failure rate
- **K3** Structured handoff protocols for mid-process escalation that include customer details, root cause
  analysis, and recommended actions

**Skills in:**
- **S1** Implementing programmatic prerequisites that block downstream tool calls until prerequisite steps
  have completed (e.g., blocking process_refund until get_customer has returned a verified customer
  ID)

- **S2** Decomposing multi-concern customer requests into distinct items, then investigating each in
  parallel using shared context before synthesizing a unified resolution
- **S3** Compiling structured handoff summaries (customer ID, root cause, refund amount, recommended
  action) when escalating to human agents who lack access to the conversation transcript

### 1.5 Apply Agent SDK hooks for tool call interception and data normalization
**Knowledge of:**
- **K1** Hook patterns (e.g., PostToolUse) that intercept tool results for transformation before the model
  processes them
- **K2** Hook patterns that intercept outgoing tool calls to enforce compliance rules (e.g., blocking refunds
  above a threshold)
- **K3** The distinction between using hooks for deterministic guarantees versus relying on prompt
  instructions for probabilistic compliance

**Skills in:**
- **S1** Implementing PostToolUse hooks to normalize heterogeneous data formats (Unix timestamps, ISO
  8601, numeric status codes) from different MCP tools before the agent processes them
- **S2** Implementing tool call interception hooks that block policy-violating actions (e.g., refunds exceeding
  $500) and redirect to alternative workflows (e.g., human escalation)
- **S3** Choosing hooks over prompt-based enforcement when business rules require guaranteed
  compliance

### 1.6 Design task decomposition strategies for complex workflows
**Knowledge of:**
- **K1** When to use fixed sequential pipelines (prompt chaining) versus dynamic adaptive decomposition
  based on intermediate findings
- **K2** Prompt chaining patterns that break reviews into sequential steps (e.g., analyze each file
  individually, then run a cross-file integration pass)
- **K3** The value of adaptive investigation plans that generate subtasks based on what is discovered at
  each step

**Skills in:**
- **S1** Selecting task decomposition patterns appropriate to the workflow: prompt chaining for
  predictable multi-aspect reviews, dynamic decomposition for open-ended investigation tasks

- **S2** Splitting large code reviews into per-file local analysis passes plus a separate cross-file integration
  pass to avoid attention dilution
- **S3** Decomposing open-ended tasks (e.g., "add comprehensive tests to a legacy codebase") by first
  mapping structure, identifying high-impact areas, then creating a prioritized plan that adapts as
  dependencies are discovered

### 1.7 Manage session state, resumption, and forking
**Knowledge of:**
- **K1** Named session resumption using --resume <session-name> to continue a specific prior
  conversation
- **K2** fork_session for creating independent branches from a shared analysis baseline to explore
  divergent approaches
- **K3** The importance of informing the agent about changes to previously analyzed files when resuming
  sessions after code modifications
- **K4** Why starting a new session with a structured summary is more reliable than resuming with stale
  tool results

**Skills in:**
- **S1** Using --resume with session names to continue named investigation sessions across work sessions
- **S2** Using fork_session to create parallel exploration branches (e.g., comparing two testing strategies or
  refactoring approaches from a shared codebase analysis)
- **S3** Choosing between session resumption (when prior context is mostly valid) and starting fresh with
  injected summaries (when prior tool results are stale)
- **S4** Informing a resumed session about specific file changes for targeted re-analysis rather than
  requiring full re-exploration

## Domain 2: Tool Design & MCP Integration

### 2.1 Design effective tool interfaces with clear descriptions and boundaries
**Knowledge of:**
- **K1** Tool descriptions as the primary mechanism LLMs use for tool selection; minimal descriptions lead
  to unreliable selection among similar tools

- **K2** The importance of including input formats, example queries, edge cases, and boundary explanations
  in tool descriptions
- **K3** How ambiguous or overlapping tool descriptions cause misrouting (e.g., analyze_content vs
  analyze_document with near-identical descriptions)
- **K4** The impact of system prompt wording on tool selection: keyword-sensitive instructions can create
  unintended tool associations

**Skills in:**
- **S1** Writing tool descriptions that clearly differentiate each tool's purpose, expected inputs, outputs,
  and when to use it versus similar alternatives
- **S2** Renaming tools and updating descriptions to eliminate functional overlap (e.g., renaming
  analyze_content to extract_web_results with a web-specific description)
- **S3** Splitting generic tools into purpose-specific tools with defined input/output contracts (e.g., splitting
  a generic analyze_document into extract_data_points,
summarize_content, and verify_claim_against_source)
- **S4** Reviewing system prompts for keyword-sensitive instructions that might override well-written tool
  descriptions

### 2.2 Implement structured error responses for MCP tools
**Knowledge of:**
- **K1** The MCP isError flag pattern for communicating tool failures back to the agent
- **K2** The distinction between transient errors (timeouts, service unavailability), validation errors (invalid
  input), business errors (policy violations), and permission errors
- **K3** Why uniform error responses (generic "Operation failed") prevent the agent from making
  appropriate recovery decisions
- **K4** The difference between retryable and non-retryable errors, and how returning structured metadata
  prevents wasted retry attempts

**Skills in:**
- **S1** Returning structured error metadata including errorCategory (transient/validation/permission),
  isRetryable boolean, and human-readable descriptions
- **S2** Including retriable: false flags and customer-friendly explanations for business rule violations so the
  agent can communicate appropriately
- **S3** Implementing local error recovery within subagents for transient failures, propagating to the
  coordinator only errors that cannot be resolved locally along with partial results and what was
  attempted

- **S4** Distinguishing between access failures (needing retry decisions) and valid empty results
  (representing successful queries with no matches)

### 2.3 Distribute tools appropriately across agents and configure tool choice
**Knowledge of:**
- **K1** The principle that giving an agent access to too many tools (e.g., 18 instead of 4-5) degrades tool
  selection reliability by increasing decision complexity
- **K2** Why agents with tools outside their specialization tend to misuse them (e.g., a synthesis agent
  attempting web searches)
- **K3** Scoped tool access: giving agents only the tools needed for their role, with limited cross-role tools
  for specific high-frequency needs
- **K4** tool_choice configuration options: "auto", "any", and forced tool selection ({"type": "tool", "name":
  "..."})

**Skills in:**
- **S1** Restricting each subagent's tool set to those relevant to its role, preventing cross-specialization
  misuse
- **S2** Replacing generic tools with constrained alternatives (e.g., replacing fetch_url with load_document
  that validates document URLs)
- **S3** Providing scoped cross-role tools for high-frequency needs (e.g., a verify_fact tool for the synthesis
  agent) while routing complex cases through the coordinator
- **S4** Using tool_choice forced selection to ensure a specific tool is called first (e.g., forcing
  extract_metadata before enrichment tools), then processing subsequent steps in follow-up turns
- **S5** Setting tool_choice: "any" to guarantee the model calls a tool rather than returning conversational
  text

### 2.4 Integrate MCP servers into Claude Code and agent workflows
**Knowledge of:**
- **K1** MCP server scoping: project-level (.mcp.json) for shared team tooling vs user-level (~/.claude.json)
  for personal/experimental servers
- **K2** Environment variable expansion in .mcp.json (e.g., ${GITHUB_TOKEN}) for credential management
  without committing secrets
- **K3** That tools from all configured MCP servers are discovered at connection time and available
  simultaneously to the agent

- **K4** MCP resources as a mechanism for exposing content catalogs (e.g., issue summaries,
  documentation hierarchies, database schemas) to reduce exploratory tool calls

**Skills in:**
- **S1** Configuring shared MCP servers in project-scoped .mcp.json with environment variable expansion
  for authentication tokens
- **S2** Configuring personal/experimental MCP servers in user-scoped ~/.claude.json
- **S3** Enhancing MCP tool descriptions to explain capabilities and outputs in detail, preventing the agent
  from preferring built-in tools (like Grep) over more capable MCP tools
- **S4** Choosing existing community MCP servers over custom implementations for standard integrations
  (e.g., Jira), reserving custom servers for team-specific workflows
- **S5** Exposing content catalogs as MCP resources to give agents visibility into available data without
  requiring exploratory tool calls

### 2.5 Select and apply built-in tools (Read, Write, Edit, Bash, Grep, Glob) effectively
**Knowledge of:**
- **K1** Grep for content search (searching file contents for patterns like function names, error messages,
  or import statements)
- **K2** Glob for file path pattern matching (finding files by name or extension patterns)
- **K3** Read/Write for full file operations; Edit for targeted modifications using unique text matching
- **K4** When Edit fails due to non-unique text matches, using Read + Write as a fallback for reliable file
  modifications

**Skills in:**
- **S1** Selecting Grep for searching code content across a codebase (e.g., finding all callers of a function,
  locating error messages)
- **S2** Selecting Glob for finding files matching naming patterns (e.g., **/*.test.tsx)
- **S3** Using Read to load full file contents followed by Write when Edit cannot find unique anchor text
- **S4** Building codebase understanding incrementally: starting with Grep to find entry points, then using
  Read to follow imports and trace flows, rather than reading all files upfront
- **S5** Tracing function usage across wrapper modules by first identifying all exported names, then
  searching for each name across the codebase

## Domain 3: Claude Code Configuration & Workflows

### 3.1 Configure CLAUDE.md files with appropriate hierarchy, scoping, and modular organization
**Knowledge of:**
- **K1** The CLAUDE.md configuration hierarchy: user-level (~/.claude/CLAUDE.md), project-level
  (.claude/CLAUDE.md or root CLAUDE.md), and directory-level (subdirectory CLAUDE.md files)
- **K2** That user-level settings apply only to that user—instructions in ~/.claude/CLAUDE.md are not
  shared with teammates via version control
- **K3** The @import syntax for referencing external files to keep CLAUDE.md modular (e.g., importing
  specific standards files relevant to each package)
- **K4** .claude/rules/ directory for organizing topic-specific rule files as an alternative to a monolithic
  CLAUDE.md

**Skills in:**
- **S1** Diagnosing configuration hierarchy issues (e.g., a new team member not receiving instructions
  because they're in user-level rather than project-level configuration)
- **S2** Using @import to selectively include relevant standards files in each package's CLAUDE.md based
  on maintainer domain knowledge
- **S3** Splitting large CLAUDE.md files into focused topic-specific files in .claude/rules/ (e.g., testing.md,
  api-conventions.md, deployment.md)
- **S4** Using the /memory command to verify which memory files are loaded and diagnose inconsistent
  behavior across sessions

### 3.2 Create and configure custom slash commands and skills
**Knowledge of:**
- **K1** Project-scoped commands in .claude/commands/ (shared via version control) vs user-scoped
  commands in ~/.claude/commands/ (personal)
- **K2** Skills in .claude/skills/ with SKILL.md files that support frontmatter configuration including context:
  fork, allowed-tools, and argument-hint
- **K3** The context: fork frontmatter option for running skills in an isolated sub-agent context, preventing
  skill outputs from polluting the main conversation
- **K4** Personal skill customization: creating personal variants in ~/.claude/skills/ with different names to
  avoid affecting teammates

**Skills in:**
- **S1** Creating project-scoped slash commands in .claude/commands/ for team-wide availability via
  version control
- **S2** Using context: fork to isolate skills that produce verbose output (e.g., codebase analysis) or
  exploratory context (e.g., brainstorming alternatives) from the main session
- **S3** Configuring allowed-tools in skill frontmatter to restrict tool access during skill execution (e.g.,
  limiting to file write operations to prevent destructive actions)
- **S4** Using argument-hint frontmatter to prompt developers for required parameters when they invoke
  the skill without arguments
- **S5** Choosing between skills (on-demand invocation for task-specific workflows) and CLAUDE.md
  (always-loaded universal standards)

### 3.3 Apply path-specific rules for conditional convention loading
**Knowledge of:**
- **K1** .claude/rules/ files with YAML frontmatter paths fields containing glob patterns for conditional rule
  activation
- **K2** How path-scoped rules load only when editing matching files, reducing irrelevant context and token
  usage
- **K3** The advantage of glob-pattern rules over directory-level CLAUDE.md files for conventions that span
  multiple directories (e.g., test files spread throughout a codebase)

**Skills in:**
- **S1** Creating .claude/rules/ files with YAML frontmatter path scoping (e.g., paths: ["terraform/**/*"]) so
  rules load only when editing matching files
- **S2** Using glob patterns in path-specific rules to apply conventions to files by type regardless of
  directory location (e.g., **/*.test.tsx for all test files)
- **S3** Choosing path-specific rules over subdirectory CLAUDE.md files when conventions must apply to
  files spread across the codebase

### 3.4 Determine when to use plan mode vs direct execution
**Knowledge of:**
- **K1** Plan mode is designed for complex tasks involving large-scale changes, multiple valid approaches,
  architectural decisions, and multi-file modifications
- **K2** Direct execution is appropriate for simple, well-scoped changes (e.g., adding a single validation
  check to one function)

- **K3** Plan mode enables safe codebase exploration and design before committing to changes, preventing
  costly rework
- **K4** The Explore subagent for isolating verbose discovery output and returning summaries to preserve
  main conversation context

**Skills in:**
- **S1** Selecting plan mode for tasks with architectural implications (e.g., microservice restructuring,
  library migrations affecting 45+ files, choosing between integration approaches with different
  infrastructure requirements)
- **S2** Selecting direct execution for well-understood changes with clear scope (e.g., a single-file bug fix
  with a clear stack trace, adding a date validation conditional)
- **S3** Using the Explore subagent for verbose discovery phases to prevent context window exhaustion
  during multi-phase tasks
- **S4** Combining plan mode for investigation with direct execution for implementation (e.g., planning a
  library migration, then executing the planned approach)

### 3.5 Apply iterative refinement techniques for progressive improvement
**Knowledge of:**
- **K1** Concrete input/output examples as the most effective way to communicate expected
  transformations when prose descriptions are interpreted inconsistently
- **K2** Test-driven iteration: writing test suites first, then iterating by sharing test failures to guide
  progressive improvement
- **K3** The interview pattern: having Claude ask questions to surface considerations the developer may not
  have anticipated before implementing
- **K4** When to provide all issues in a single message (interacting problems) versus fixing them
  sequentially (independent problems)

**Skills in:**
- **S1** Providing 2-3 concrete input/output examples to clarify transformation requirements when natural
  language descriptions produce inconsistent results
- **S2** Writing test suites covering expected behavior, edge cases, and performance requirements before
  implementation, then iterating by sharing test failures
- **S3** Using the interview pattern to surface design considerations (e.g., cache invalidation strategies,
  failure modes) before implementing solutions in unfamiliar domains

- **S4** Providing specific test cases with example input and expected output to fix edge case handling
  (e.g., null values in migration scripts)
- **S5** Addressing multiple interacting issues in a single detailed message when fixes interact, versus
  sequential iteration for independent issues

### 3.6 Integrate Claude Code into CI/CD pipelines
**Knowledge of:**
- **K1** The -p (or --print) flag for running Claude Code in non-interactive mode in automated pipelines
- **K2** --output-format json and --json-schema CLI flags for enforcing structured output in CI contexts
- **K3** CLAUDE.md as the mechanism for providing project context (testing standards, fixture
  conventions, review criteria) to CI-invoked Claude Code
- **K4** Session context isolation: why the same Claude session that generated code is less effective at
  reviewing its own changes compared to an independent review instance

**Skills in:**
- **S1** Running Claude Code in CI with the -p flag to prevent interactive input hangs
- **S2** Using --output-format json with --json-schema to produce machine-parseable structured findings
  for automated posting as inline PR comments
- **S3** Including prior review findings in context when re-running reviews after new commits, instructing
  Claude to report only new or still-unaddressed issues to avoid duplicate comments
- **S4** Providing existing test files in context so test generation avoids suggesting duplicate scenarios
  already covered by the test suite
- **S5** Documenting testing standards, valuable test criteria, and available fixtures in CLAUDE.md to
  improve test generation quality and reduce low-value test output

## Domain 4: Prompt Engineering & Structured Output

### 4.1 Design prompts with explicit criteria to improve precision and reduce false positives
**Knowledge of:**
- **K1** The importance of explicit criteria over vague instructions (e.g., "flag comments only when claimed
  behavior contradicts actual code behavior" vs "check that comments are accurate")

- **K2** How general instructions like "be conservative" or "only report high-confidence findings" fail to
  improve precision compared to specific categorical criteria
- **K3** The impact of false positive rates on developer trust: high false positive categories undermine
  confidence in accurate categories

**Skills in:**
- **S1** Writing specific review criteria that define which issues to report (bugs, security) versus skip
  (minor style, local patterns) rather than relying on confidence-based filtering
- **S2** Temporarily disabling high false-positive categories to restore developer trust while improving
  prompts for those categories
- **S3** Defining explicit severity criteria with concrete code examples for each severity level to achieve
  consistent classification

### 4.2 Apply few-shot prompting to improve output consistency and quality
**Knowledge of:**
- **K1** Few-shot examples as the most effective technique for achieving consistently formatted,
  actionable output when detailed instructions alone produce inconsistent results
- **K2** The role of few-shot examples in demonstrating ambiguous-case handling (e.g., tool selection for
  ambiguous requests, branch-level test coverage gaps)
- **K3** How few-shot examples enable the model to generalize judgment to novel patterns rather than
  matching only pre-specified cases
- **K4** The effectiveness of few-shot examples for reducing hallucination in extraction tasks (e.g., handling
  informal measurements, varied document structures)

**Skills in:**
- **S1** Creating 2-4 targeted few-shot examples for ambiguous scenarios that show reasoning for why one
  action was chosen over plausible alternatives
- **S2** Including few-shot examples that demonstrate specific desired output format (location, issue,
  severity, suggested fix) to achieve consistency
- **S3** Providing few-shot examples distinguishing acceptable code patterns from genuine issues to
  reduce false positives while enabling generalization
- **S4** Using few-shot examples to demonstrate correct handling of varied document structures (inline
  citations vs bibliographies, methodology sections vs embedded details)
- **S5** Adding few-shot examples showing correct extraction from documents with varied formats to
  address empty/null extraction of required fields

### 4.3 Enforce structured output using tool use and JSON schemas
**Knowledge of:**
- **K1** Tool use (tool_use) with JSON schemas as the most reliable approach for guaranteed schema-
  compliant structured output, eliminating JSON syntax errors
- **K2** The distinction between tool_choice: "auto" (model may return text instead of calling a tool), "any"
  (model must call a tool but can choose which), and forced tool selection (model must call a specific
  named tool)
- **K3** That strict JSON schemas via tool use eliminate syntax errors but do not prevent semantic errors
  (e.g., line items that don't sum to total, values in wrong fields)
- **K4** Schema design considerations: required vs optional fields, enum fields with "other" + detail string
  patterns for extensible categories

**Skills in:**
- **S1** Defining extraction tools with JSON schemas as input parameters and extracting structured data
  from the tool_use response
- **S2** Setting tool_choice: "any" to guarantee structured output when multiple extraction schemas exist
  and the document type is unknown
- **S3** Forcing a specific tool with tool_choice: {"type": "tool", "name": "extract_metadata"} to ensure a
  particular extraction runs before enrichment steps
- **S4** Designing schema fields as optional (nullable) when source documents may not contain the
  information, preventing the model from fabricating values to satisfy required fields
- **S5** Adding enum values like "unclear" for ambiguous cases and "other" + detail fields for extensible
  categorization
- **S6** Including format normalization rules in prompts alongside strict output schemas to handle
  inconsistent source formatting

### 4.4 Implement validation, retry, and feedback loops for extraction quality
**Knowledge of:**
- **K1** Retry-with-error-feedback: appending specific validation errors to the prompt on retry to guide the
  model toward correction
- **K2** The limits of retry: retries are ineffective when the required information is simply absent from the
  source document (vs format or structural errors)
- **K3** Feedback loop design: tracking which code constructs trigger findings (detected_pattern field) to
  enable systematic analysis of dismissal patterns

- **K4** The difference between semantic validation errors (values don't sum, wrong field placement) and
  schema syntax errors (eliminated by tool use)

**Skills in:**
- **S1** Implementing follow-up requests that include the original document, the failed extraction, and
  specific validation errors for model self-correction
- **S2** Identifying when retries will be ineffective (e.g., information exists only in an external document not
  provided) versus when they will succeed (format mismatches, structural output errors)
- **S3** Adding detected_pattern fields to structured findings to enable analysis of false positive patterns
  when developers dismiss findings
- **S4** Designing self-correction validation flows: extracting "calculated_total" alongside "stated_total" to
  flag discrepancies, adding "conflict_detected" booleans for inconsistent source data

### 4.5 Design efficient batch processing strategies
**Knowledge of:**
- **K1** The Message Batches API: 50% cost savings, up to 24-hour processing window, no guaranteed
  latency SLA
- **K2** Batch processing is appropriate for non-blocking, latency-tolerant workloads (overnight reports,
  weekly audits, nightly test generation) and inappropriate for blocking workflows (pre-merge
  checks)
- **K3** The batch API does not support multi-turn tool calling within a single request (cannot execute tools
  mid-request and return results)
- **K4** custom_id fields for correlating batch request/response pairs

**Skills in:**
- **S1** Matching API approach to workflow latency requirements: synchronous API for blocking pre-merge
  checks, batch API for overnight/weekly analysis
- **S2** Calculating batch submission frequency based on SLA constraints (e.g., 4-hour windows to
  guarantee 30-hour SLA with 24-hour batch processing)
- **S3** Handling batch failures: resubmitting only failed documents (identified by custom_id) with
  appropriate modifications (e.g., chunking documents that exceeded context limits)
- **S4** Using prompt refinement on a sample set before batch-processing large volumes to maximize first-
  pass success rates and reduce iterative resubmission costs

### 4.6 Design multi-instance and multi-pass review architectures
**Knowledge of:**
- **K1** Self-review limitations: a model retains reasoning context from generation, making it less likely to
  question its own decisions in the same session
- **K2** Independent review instances (without prior reasoning context) are more effective at catching
  subtle issues than self-review instructions or extended thinking
- **K3** Multi-pass review: splitting large reviews into per-file local analysis passes plus cross-file
  integration passes to avoid attention dilution and contradictory findings

**Skills in:**
- **S1** Using a second independent Claude instance to review generated code without the generator's
  reasoning context
- **S2** Splitting large multi-file reviews into focused per-file passes for local issues plus separate
  integration passes for cross-file data flow analysis
- **S3** Running verification passes where the model self-reports confidence alongside each finding to
  enable calibrated review routing

## Domain 5: Context Management & Reliability

### 5.1 Manage conversation context to preserve critical information across long interactions
**Knowledge of:**
- **K1** Progressive summarization risks: condensing numerical values, percentages, dates, and customer-
  stated expectations into vague summaries
- **K2** The "lost in the middle" effect: models reliably process information at the beginning and end of long
  inputs but may omit findings from middle sections
- **K3** How tool results accumulate in context and consume tokens disproportionately to their relevance
  (e.g., 40+ fields per order lookup when only 5 are relevant)
- **K4** The importance of passing complete conversation history in subsequent API requests to maintain
  conversational coherence

**Skills in:**
- **S1** Extracting transactional facts (amounts, dates, order numbers, statuses) into a persistent "case
  facts" block included in each prompt, outside summarized history

- **S2** Extracting and persisting structured issue data (order IDs, amounts, statuses) into a separate
  context layer for multi-issue sessions
- **S3** Trimming verbose tool outputs to only relevant fields before they accumulate in context (e.g.,
  keeping only return-relevant fields from order lookups)
- **S4** Placing key findings summaries at the beginning of aggregated inputs and organizing detailed
  results with explicit section headers to mitigate position effects
- **S5** Requiring subagents to include metadata (dates, source locations, methodological context) in
  structured outputs to support accurate downstream synthesis
- **S6** Modifying upstream agents to return structured data (key facts, citations, relevance scores)
  instead of verbose content and reasoning chains when downstream agents have limited context
  budgets

### 5.2 Design effective escalation and ambiguity resolution patterns
**Knowledge of:**
- **K1** Appropriate escalation triggers: customer requests for a human, policy exceptions/gaps (not just
  complex cases), and inability to make meaningful progress
- **K2** The distinction between escalating immediately when a customer explicitly demands it versus
  offering to resolve when the issue is straightforward
- **K3** Why sentiment-based escalation and self-reported confidence scores are unreliable proxies for
  actual case complexity
- **K4** How multiple customer matches require clarification (requesting additional identifiers) rather than
  heuristic selection

**Skills in:**
- **S1** Adding explicit escalation criteria with few-shot examples to the system prompt demonstrating
  when to escalate versus resolve autonomously
- **S2** Honoring explicit customer requests for human agents immediately without first attempting
  investigation
- **S3** Acknowledging frustration while offering resolution when the issue is within the agent's capability,
  escalating only if the customer reiterates their preference
- **S4** Escalating when policy is ambiguous or silent on the customer's specific request (e.g., competitor
  price matching when policy only addresses own-site adjustments)
- **S5** Instructing the agent to ask for additional identifiers when tool results return multiple matches,
  rather than selecting based on heuristics

### 5.3 Implement error propagation strategies across multi-agent systems
**Knowledge of:**
- **K1** Structured error context (failure type, attempted query, partial results, alternative approaches) as
  enabling intelligent coordinator recovery decisions
- **K2** The distinction between access failures (timeouts needing retry decisions) and valid empty results
  (successful queries with no matches)
- **K3** Why generic error statuses ("search unavailable") hide valuable context from the coordinator
- **K4** Why silently suppressing errors (returning empty results as success) or terminating entire
  workflows on single failures are both anti-patterns

**Skills in:**
- **S1** Returning structured error context including failure type, what was attempted, partial results, and
  potential alternatives to enable coordinator recovery
- **S2** Distinguishing access failures from valid empty results in error reporting so the coordinator can
  make appropriate decisions
- **S3** Having subagents implement local recovery for transient failures and only propagate errors they
  cannot resolve, including what was attempted and partial results
- **S4** Structuring synthesis output with coverage annotations indicating which findings are well-
  supported versus which topic areas have gaps due to unavailable sources

### 5.4 Manage context effectively in large codebase exploration
**Knowledge of:**
- **K1** Context degradation in extended sessions: models start giving inconsistent answers and
  referencing "typical patterns" rather than specific classes discovered earlier
- **K2** The role of scratchpad files for persisting key findings across context boundaries
- **K3** Subagent delegation for isolating verbose exploration output while the main agent coordinates high-
  level understanding
- **K4** Structured state persistence for crash recovery: each agent exports state to a known location, and
  the coordinator loads a manifest on resume

**Skills in:**
- **S1** Spawning subagents to investigate specific questions (e.g., "find all test files," "trace refund flow
  dependencies") while the main agent preserves high-level coordination
- **S2** Having agents maintain scratchpad files recording key findings, referencing them for subsequent
  questions to counteract context degradation

- **S3** Summarizing key findings from one exploration phase before spawning sub-agents for the next
  phase, injecting summaries into initial context
- **S4** Designing crash recovery using structured agent state exports (manifests) that the coordinator
  loads on resume and injects into agent prompts
- **S5** Using /compact to reduce context usage during extended exploration sessions when context fills
  with verbose discovery output

### 5.5 Design human review workflows and confidence calibration
**Knowledge of:**
- **K1** The risk that aggregate accuracy metrics (e.g., 97% overall) may mask poor performance on specific
  document types or fields
- **K2** Stratified random sampling for measuring error rates in high-confidence extractions and detecting
  novel error patterns
- **K3** Field-level confidence scores calibrated using labeled validation sets for routing review attention
- **K4** The importance of validating accuracy by document type and field segment before automating high-
  confidence extractions

**Skills in:**
- **S1** Implementing stratified random sampling of high-confidence extractions for ongoing error rate
  measurement and novel pattern detection
- **S2** Analyzing accuracy by document type and field to verify consistent performance across all
  segments before reducing human review
- **S3** Having models output field-level confidence scores, then calibrating review thresholds using
  labeled validation sets
- **S4** Routing extractions with low model confidence or ambiguous/contradictory source documents to
  human review, prioritizing limited reviewer capacity

### 5.6 Preserve information provenance and handle uncertainty in multi-source synthesis
**Knowledge of:**
- **K1** How source attribution is lost during summarization steps when findings are compressed without
  preserving claim-source mappings
- **K2** The importance of structured claim-source mappings that the synthesis agent must preserve and
  merge when combining findings
