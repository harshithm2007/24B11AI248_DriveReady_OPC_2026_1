```mermaid
graph TD
    START --> supervisor
    supervisor -->|information| information
    supervisor -->|emi| emi
    supervisor -->|apply / collect_application| apply
    supervisor -->|status| status
    supervisor -->|human| human
    supervisor -->|other| other
    information --> respond
    emi --> respond
    apply --> respond
    status --> respond
    human --> respond
    other --> respond
    respond --> END
```
