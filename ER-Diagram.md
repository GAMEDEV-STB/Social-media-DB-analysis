# SocialSphere ER Diagram

The diagram reflects the tables and foreign keys in [`SocialMediaProject.sql`](SocialMediaProject.sql). `interactions.user_id` and `interactions.post_id` are nullable in the SQL schema, so an interaction may be linked to zero or one user and zero or one post.

```mermaid
erDiagram
    USERS o|--o{ INTERACTIONS : performs
    POSTS o|--o{ INTERACTIONS : receives

    USERS {
        int user_id PK
        varchar full_name
        varchar username
        timestamp created_at
        int followers
    }

    POSTS {
        int post_id PK
        varchar content
        timestamp created_at
        int likes
        int comments
        int shares
    }

    INTERACTIONS {
        int interaction_id PK
        int user_id FK "nullable"
        int post_id FK "nullable"
        char type "L, C, or S"
        timestamp created_at
    }
```
