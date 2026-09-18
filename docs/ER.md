```mermaid
erDiagram
    users ||--o{ tickets : "abre (requester)"
    users ||--o{ tickets : "atende (assignee)"
    users ||--o{ comments : "escreve"
    users ||--o{ ticket_events : "realiza"
    categories ||--o{ tickets : "classifica"
    tickets ||--o{ comments : "recebe"
    tickets ||--o{ ticket_events : "gera"

    users {
        int id PK
        string email
        string full_name
        string hashed_password
        string role
        bool is_active
        datetime created_at
    }

    categories {
        int id PK
        string name
        string description
    }

    tickets {
        int id PK
        string title
        string description
        string status
        string priority
        int category_id FK
        int requester_id FK
        int assignee_id FK
        datetime created_at
        datetime updated_at
        datetime resolved_at
    }

    comments {
        int id PK
        int ticket_id FK
        int author_id FK
        string body
        datetime created_at
    }

    ticket_events {
        int id PK
        int ticket_id FK
        int actor_id FK
        string event_type
        string from_value
        string to_value
        datetime created_at
    }
```
