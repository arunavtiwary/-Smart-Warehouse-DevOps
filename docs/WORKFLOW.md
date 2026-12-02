# Application workflow

```mermaid
flowchart TD
    A([Start]) --> B[User Login]
    B --> C[Dashboard]
    C --> D{Select operation}
    D -->|Add product| E[Save product details]
    D -->|Stock IN| F[Validate quantity]
    D -->|Stock OUT| G[Check available quantity]
    F --> H[Update inventory]
    G --> I{Enough stock?}
    I -->|No| J[Show insufficient stock]
    I -->|Yes| H
    E --> K[(MySQL Database)]
    H --> K
    K --> L{Quantity at or below minimum?}
    L -->|Yes| M[Show low-stock alert]
    L -->|No| N[Refresh dashboard]
    M --> N
    J --> C
    N --> C
```
