<!-- Generated from db/ by `romyko diagram`. Do not edit. -->

# Architecture

Every part of the end state. Colour is status: proposed #a0aec0, open #4a5568, active #b7791f, blocked #c53030, closed #2f855a. What stands is the closed ones, and any other state is a query.

```mermaid
flowchart LR
  c_agent(["Agent<br/>agent"]):::closed
  c_founder(["Founder<br/>founder"]):::closed
  subgraph c_framework["Romyko<br/>framework"]
    c_agent_guide[["Agent guide<br/>agent-guide"]]:::closed
    c_agreement["Agreement<br/>agreement"]:::proposed
    c_checker["Checker<br/>checker"]:::closed
    c_claims["Claims<br/>claims"]:::proposed
    c_cli["romyko command<br/>cli"]:::closed
    c_commit_gate["Commit gate<br/>commit-gate"]:::closed
    c_diagram["Diagram<br/>diagram"]:::closed
    c_harness_adapter["Harness adapter<br/>harness-adapter"]:::proposed
    c_history["Status history<br/>history"]:::closed
    c_link_verb["Link<br/>link-verb"]:::closed
    c_loader["Loader<br/>loader"]:::closed
    c_measure["Measure<br/>measure"]:::closed
    c_own_db[("This repository's control tables<br/>own-db")]:::closed
    c_readme[["Readme<br/>readme"]]:::closed
    c_report["Status and brief<br/>report"]:::closed
    c_scaffold["Scaffold<br/>scaffold"]:::closed
  end
  c_harness[/"Harness<br/>harness"/]:::closed
  c_mdql[/"MDQL<br/>mdql"/]:::closed
  c_project_db[/"A project's control tables<br/>project-db"/]:::closed
  c_agent -.->|reads| c_agent_guide
  c_agent -->|calls| c_cli
  c_cli -->|calls| c_loader
  c_cli -->|calls| c_checker
  c_cli -->|calls| c_report
  c_cli -->|calls| c_diagram
  c_cli -->|calls| c_scaffold
  c_cli -->|calls| c_link_verb
  c_cli -->|calls| c_agreement
  c_cli -->|calls| c_claims
  c_cli -->|calls| c_history
  c_cli -->|calls| c_measure
  c_commit_gate -->|calls| c_cli
  c_founder -.->|reads| c_readme
  c_founder -->|calls| c_harness
  c_harness -.->|runs| c_agent
  c_harness -.->|runs| c_harness_adapter
  c_history -.->|reads| c_project_db
  c_link_verb -->|writes| c_project_db
  c_loader -.->|reads| c_project_db
  c_loader -.->|reads| c_own_db
  c_loader -->|calls| c_mdql
  c_mdql -.->|reads| c_project_db
  c_measure -.->|reads| c_history
  c_scaffold -->|writes| c_project_db
  classDef proposed fill:#a0aec0,stroke:#a0aec0,color:#fff
  classDef open fill:#4a5568,stroke:#4a5568,color:#fff
  classDef active fill:#b7791f,stroke:#b7791f,color:#fff
  classDef blocked fill:#c53030,stroke:#c53030,color:#fff
  classDef closed fill:#2f855a,stroke:#2f855a,color:#fff
```
