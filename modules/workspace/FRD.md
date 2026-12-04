# FRD — Workspace Provisioner
## Feature Overview
The Workspace module implements repository and workspace environment provisioning (`baa init`), establishing isolated XDG directories, linking local `.baa/` shortcuts, generating private `profile.csv` credential templates, and configuring `.gitignore`.
The module follows the **1 FR = 1 Capability** design, where each Functional Requirement declares what a specific capability can do:
┌────────────────────────────────────────────────────────┐

## Functional Requirements

### FR-WORKSPACE-001: Symlink and XDG Directory Provisioning

**Description:** This capability provides symlink and xdg directory provisioning for the workspace provisioner feature.

#### Business Logic
- The capability executes its core symlink and xdg directory provisioning logic.
- Inputs are validated before processing; invalid inputs raise the documented error type.
- All external dependencies (browser, filesystem, network) are accessed through the shared contracts.

#### Edge Cases
- When the underlying resource is unavailable, the capability raises the documented error and logs a warning.
- When an input exceeds its documented bound, the capability rejects it and raises `ConfigurationError` or the feature-specific error.
- When a dependency times out, the capability propagates the timeout error to the caller.

#### Technical Specification
| Aspect | Detail |
|--------|--------|
| **Input** | target_dir: Root workspace path to initialize |
| **Output** | dict[str, Any] with target_dir, dot_baa, symlinks |
| **Protocol** | IWorkspaceProvisionerProtocol.provision_symlinks |
| **Method** | provision_symlinks(target_dir: Path \ |
| **Event** | workspace.symlinks_provisioned |
| **Error** | ConfigurationError if target_dir is not a valid directory or permissions prevent creation |

#### Test
| Context | When Action | Then Observable Result |
|---------|-------------|------------------------|
| Capability is initialized | The caller invokes the primary method | The expected output type is returned and the domain event is logged |
| An error condition is triggered | The caller invokes the method with invalid input | The documented error type is raised |

#### Metric
| Target Metric | Value |
|---------------|-------|
| Success Rate | 99.9% |
| p95 Latency | < 2s |

### FR-WORKSPACE-002: Workspace Artifact Provisioning

**Description:** This capability provides workspace artifact provisioning for the workspace provisioner feature.

#### Business Logic
- The capability executes its core workspace artifact provisioning logic.
- Inputs are validated before processing; invalid inputs raise the documented error type.
- All external dependencies (browser, filesystem, network) are accessed through the shared contracts.

#### Edge Cases
- When the underlying resource is unavailable, the capability raises the documented error and logs a warning.
- When an input exceeds its documented bound, the capability rejects it and raises `ConfigurationError` or the feature-specific error.
- When a dependency times out, the capability propagates the timeout error to the caller.

#### Technical Specification
| Aspect | Detail |
|--------|--------|
| **Input** | target_dir: Root workspace path to initialize |
| **Output** | dict[str, Any] with profile_csv_created, gitignore_updated |
| **Protocol** | IWorkspaceProvisionerProtocol.provision_artifacts |
| **Method** | provision_artifacts(target_dir: Path \ |
| **Event** | workspace.artifacts_provisioned |
| **Error** | ConfigurationError if file writes fail due to permissions |

#### Test
| Context | When Action | Then Observable Result |
|---------|-------------|------------------------|
| Capability is initialized | The caller invokes the primary method | The expected output type is returned and the domain event is logged |
| An error condition is triggered | The caller invokes the method with invalid input | The documented error type is raised |

#### Metric
| Target Metric | Value |
|---------------|-------|
| Success Rate | 99.9% |
| p95 Latency | < 2s |

### FR-WORKSPACE-003: Composite Workspace Initialization

**Description:** This capability provides composite workspace initialization for the workspace provisioner feature.

#### Business Logic
- The capability executes its core composite workspace initialization logic.
- Inputs are validated before processing; invalid inputs raise the documented error type.
- All external dependencies (browser, filesystem, network) are accessed through the shared contracts.

#### Edge Cases
- When the underlying resource is unavailable, the capability raises the documented error and logs a warning.
- When an input exceeds its documented bound, the capability rejects it and raises `ConfigurationError` or the feature-specific error.
- When a dependency times out, the capability propagates the timeout error to the caller.

#### Technical Specification
| Aspect | Detail |
|--------|--------|
| **Input** | target_dir: Root workspace path to initialize (defaults to ".") |
| **Output** | dict[str, Any] combined summary of provisioned paths |
| **Protocol** | IWorkspaceProvisionerProtocol.initialize_workspace |
| **Method** | Input |
| **Event** | workspace.initialized |
| **Error** | ConfigurationError if any provisioning step fails |

#### Test
| Context | When Action | Then Observable Result |
|---------|-------------|------------------------|
| Capability is initialized | The caller invokes the primary method | The expected output type is returned and the domain event is logged |
| An error condition is triggered | The caller invokes the method with invalid input | The documented error type is raised |

#### Metric
| Target Metric | Value |
|---------------|-------|
| Success Rate | 99.9% |
| p95 Latency | < 2s |

## Public Interface

| Aspect | Detail |
|--------|--------|
| Agent | WorkspaceProvisionerOrchestrator |
| Aggregate | IWorkspaceProvisionerAggregate.execute |
| Method | execute |
| Request | WorkspaceProvisionerRequest |
| Response | WorkspaceProvisionerResponse |

## Reference

| Artifact | Purpose | Link |
|----------|---------|------|
| PRD | Business goals, user stories, and scope | [PRD.md](../../PRD.md) |
| Backlog | Task tracking for the workspace provisioner feature | [BACKLOG.md](BACKLOG.md) |
| Roadmap | Timeline, phasing, and dependencies | [ROADMAP.md](../../ROADMAP.md) |
| Architecture | System boundaries, tech stack, and infra | [ARCHITECTURE.md](../../ARCHITECTURE.md) |

## Status — current state

What is true now (as of 2026-12-04, at HEAD `75bc27f`), with evidence:

- All three FR-WORKSPACE capabilities are implemented in `modules/workspace/src`; `baa init` exercises the composite initialization path.
- Evidence: 3 passed test (2026-12-04).
